#!/usr/bin/env python3
"""Static sanity checks for Fluent UDF C sources (read-only).

Usage:
    python scripts/check_udf.py examples/minimal-axisymmetric/udf/lesson_source.c
    python scripts/check_udf.py <file1.c> <file2.c> [--strict-ascii]

Checks:
  * UTF-8 decode / BOM / non-ASCII locations (MSVC CP936 trap)
  * brace balance (outside comments/strings)
  * presence of #include "udf.h"
  * DEFINE_* hooks listed
  * DEFINE_SOURCE functions: dS assignment present somewhere in file
  * begin_c_loop( without _int (parallel ghost-cell risk) -> warning
  * absolute Windows paths in string literals -> error
  * local PI defines with too few digits -> warning

Exit code 0 if no errors, 1 otherwise. Warnings do not fail by default.
This is NOT a C compiler; build in Fluent and read the .trn file.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def strip_comments_strings(src: str) -> str:
    """Replace comments and string/char literals with spaces, keep newlines."""
    out = []
    i, n = 0, len(src)
    state = "code"
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if state == "code":
            if ch == "/" and nxt == "*":
                state = "block"
                out.append("  ")
                i += 2
                continue
            if ch == "/" and nxt == "/":
                state = "line"
                out.append("  ")
                i += 2
                continue
            if ch == '"':
                state = "str"
                out.append(" ")
                i += 1
                continue
            if ch == "'":
                state = "chr"
                out.append(" ")
                i += 1
                continue
            out.append(ch)
            i += 1
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                out.append("  ")
                i += 2
            else:
                out.append("\n" if ch == "\n" else " ")
                i += 1
        elif state == "line":
            if ch == "\n":
                state = "code"
                out.append("\n")
            else:
                out.append(" ")
            i += 1
        elif state in ("str", "chr"):
            quote = '"' if state == "str" else "'"
            if ch == "\\" and i + 1 < n:
                out.append("  ")
                i += 2
                continue
            if ch == quote:
                state = "code"
                out.append(" ")
            else:
                out.append("\n" if ch == "\n" else " ")
            i += 1
    return "".join(out)


def check_file(path: Path, strict_ascii: bool = False) -> tuple[list[str], list[str], dict]:
    raw = path.read_bytes()
    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {}

    bom = raw.startswith(b"\xef\xbb\xbf")
    info["bom"] = bom
    body = raw[3:] if bom else raw
    try:
        src = body.decode("utf-8")
    except UnicodeDecodeError:
        try:
            src = body.decode("gbk")
            warnings.append("file is not valid UTF-8; decoded as GBK. MSVC may accept GBK, but mixing encodings is risky.")
        except UnicodeDecodeError:
            src = body.decode("utf-8", errors="replace")
            errors.append("cannot decode as UTF-8 or GBK; binary or corrupted file?")

    non_ascii = [(i + 1, line) for i, line in enumerate(src.splitlines())
                 if any(ord(c) > 127 for c in line)]
    info["non_ascii_lines"] = len(non_ascii)
    if non_ascii:
        sample = ", ".join(str(ln) for ln, _ in non_ascii[:5])
        msg = (f"non-ASCII characters on {len(non_ascii)} line(s) (first: {sample}). "
               f"MSVC CP936 needs UTF-8 with BOM or GBK; plain UTF-8 without BOM often fails C4819/C2001.")
        if bom:
            warnings.append(msg + " File has BOM, so likely OK.")
        elif strict_ascii:
            errors.append(msg)
        else:
            warnings.append(msg)

    code = strip_comments_strings(src)

    # brace balance
    depth = 0
    for ch in code:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errors.append("unbalanced closing brace '}'")
                break
    if depth > 0:
        errors.append(f"unbalanced braces: {depth} unclosed '{{'")
    info["brace_depth_end"] = depth

    if '#include "udf.h"' not in src and "#include <udf.h>" not in src:
        errors.append('missing #include "udf.h"')

    defines = re.findall(r"\bDEFINE_([A-Z_]+)\s*\(\s*([A-Za-z_]\w*)", code)
    info["defines"] = [f"DEFINE_{k}({name})" for k, name in defines]

    source_funcs = [name for k, name in defines if k == "SOURCE"]
    info["source_count"] = len(source_funcs)
    ds_assign = re.findall(r"dS\s*\[\s*eqn\s*\]\s*=", code)
    info["ds_assign_count"] = len(ds_assign)
    if source_funcs and not ds_assign:
        warnings.append(f"{len(source_funcs)} DEFINE_SOURCE hook(s) found but no 'dS[eqn] =' assignment anywhere; "
                        "uninitialized dS can destabilize the solver.")
    elif source_funcs and len(ds_assign) < len(source_funcs):
        # wrappers may delegate dS to a helper (e.g. frozen90)
        warnings.append(f"{len(source_funcs)} DEFINE_SOURCE hook(s) but only {len(ds_assign)} 'dS[eqn] =' assignment(s); "
                        "verify wrappers set dS via a helper.")

    bad_loops = re.findall(r"\bbegin_c_loop\s*\(", code)
    int_loops = re.findall(r"\bbegin_c_loop_int\s*\(", code)
    info["begin_c_loop"] = len(bad_loops)
    info["begin_c_loop_int"] = len(int_loops)
    if bad_loops:
        warnings.append(f"begin_c_loop( used {len(bad_loops)} time(s): counts ghost cells in parallel; "
                        "use begin_c_loop_int for integrals/statistics.")

    rp_host = "#if !RP_HOST" in src or "#if !defined(RP_HOST)" in src or "RP_HOST" in src
    info["mentions_rp_host"] = rp_host
    if not rp_host and (int_loops or bad_loops):
        warnings.append("cell loops without any RP_HOST guard; host process has no cells in parallel runs.")

    # absolute Windows paths inside string literals (scan original src)
    abs_paths = re.findall(r'"[A-Za-z]:\\[^"\n]*"|\'[A-Za-z]:\\[^\'\n]*\'', src)
    if abs_paths:
        errors.append(f"absolute Windows path literal(s) found: {abs_paths[:3]}")

    # local PI define precision
    for m in re.finditer(r"#\s*define\s+(\w*PI\w*)\s+([0-9.]+)", src):
        name, val = m.group(1), m.group(2)
        digits = len(re.sub(r"\D", "", val))
        if digits <= 8 and name.upper() not in ("TWO_PI",):
            warnings.append(f"#define {name} {val} has few digits; use a full double precision constant.")
    info["fopen"] = len(re.findall(r"\bfopen\s*\(", code))
    info["fclose"] = len(re.findall(r"\bfclose\s*\(", code))
    if info["fopen"] != info["fclose"]:
        warnings.append(f"fopen ({info['fopen']}) and fclose ({info['fclose']}) counts differ; check for leaked file handles.")
    if info["fopen"] and "fflush" not in code and src.count("fclose") == 0:
        warnings.append("file opened without fclose/fflush; logs may lag.")

    return errors, warnings, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--strict-ascii", action="store_true", help="treat non-ASCII without BOM as error")
    args = ap.parse_args(argv)
    failed = False
    for f in args.files:
        p = Path(f)
        print(f"== {p} ==")
        if not p.exists():
            print("  ERROR: file not found")
            failed = True
            continue
        errors, warnings, info = check_file(p, args.strict_ascii)
        print(f"  BOM={info['bom']} non_ascii_lines={info['non_ascii_lines']} "
              f"DEFINE_SOURCE={info['source_count']} dS_assign={info['ds_assign_count']} "
              f"begin_c_loop={info['begin_c_loop']} begin_c_loop_int={info['begin_c_loop_int']}")
        for d in info["defines"]:
            print(f"  hook: {d}")
        for w in warnings:
            print(f"  WARN: {w}")
        for e in errors:
            print(f"  ERROR: {e}")
        if not errors and not warnings:
            print("  OK: no static issues found")
        failed = failed or bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())