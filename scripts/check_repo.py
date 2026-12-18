#!/usr/bin/env python3
"""Repository hygiene checks for Fluent-ICP-Learning-Lab.

Run from anywhere:
    python scripts/check_repo.py

Checks
  1. Required files exist (README, LICENSE, tutorials, troubleshooting cards, examples, references).
  2. No binary/large/session artifacts in the working tree (case/data/msh/dll/libudf/trn/server-info...).
  3. No absolute local paths or obvious personal/secret strings in tracked-style text files.
  4. Relative Markdown links resolve to existing files and anchors.
  5. Card IDs (ENV/GEO/BND/UDF/CONV/AUTO-NN) referenced in docs exist as anchors, and every card
     is present in docs/troubleshooting/INDEX-故障手册总索引.md.

Exit code 0 = all pass, 1 = at least one error.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "libudf", ".pytest_cache"}
TEXT_EXTS = {".md", ".c", ".h", ".py", ".txt", ".csv", ".svg", ".jou", ".cff", ".yml", ".yaml"}
FORBIDDEN_SUFFIXES = {".h5", ".hdf5", ".msh", ".dll", ".lib", ".exp", ".obj", ".pdb",
                      ".cas", ".dat", ".trn", ".lic", ".key", ".png", ".jpg", ".jpeg", ".pdf"}
FORBIDDEN_NAMES = {"server-info", "serverinfo.txt", "server_info.txt"}
REQUIRED = [
    "README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "CONTRIBUTING.md", "CHANGELOG.md",
    "CITATION.cff", ".gitignore",
    "docs/tutorials/从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md",
    "docs/mistakes/00-我犯过的错-完整总结-ALL-MISTAKES.md",
    "docs/mistakes/01-30kW功率没进温度-Power-vs-Temperature.md",
    "docs/mistakes/02-电流一直降与多稳态-Current-Drift-and-Multistability.md",
    "docs/mistakes/03-周期性熄火与全场缩放补丁-Periodic-Flameout-and-Field-Scaling.md",
    "docs/mistakes/04-单位物性2π-Units-Properties-2pi.md",
    "docs/mistakes/05-UDF编译成功却没生效-Compiled-but-not-active.md",
    "docs/mistakes/06-Chamber15物性红灯与文献误读-Property-Red-Flags.md",
    "docs/mistakes/07-自动化环境与文件管理-Automation-and-File-Hygiene.md",
    "docs/udf/01-宏与钩子-UDF-macros.md", "docs/udf/02-项目UDF逐函数讲解-project-walkthrough.md",
    "docs/udf/03-Windows编译与加载-compile-load.md", "docs/udf/04-单位与轴对称-units-axisymmetric.md",
    "docs/troubleshooting/INDEX-故障手册总索引.md",
    "docs/troubleshooting/ENV-环境与编译-environment-compile.md",
    "docs/troubleshooting/GEO-几何与网格-geometry-mesh.md",
    "docs/troubleshooting/BND-边界与单位-boundary-units.md",
    "docs/troubleshooting/UDF-编译与钩子-udf.md",
    "docs/troubleshooting/CONV-收敛与物理-convergence-physics.md",
    "docs/troubleshooting/AUTO-自动化与Git-mcp-git.md",
    "docs/automation/01-MCP与PyFluent怎么选-mcp-vs-pyfluent.md",
    "docs/automation/02-配置FluentMCP-fluent-mcp-setup.md",
    "docs/automation/03-PyFluent操作手册-pyfluent-playbook.md",
    "docs/automation/04-用MCP核验会话-verify-with-mcp.md",
    "docs/案例证据表-case-evidence.md", "docs/参考资料-references.md",
    "examples/minimal-axisymmetric/README.md",
    "examples/minimal-axisymmetric/udf/lesson_source.c",
    "examples/minimal-axisymmetric/udf/lesson_power_monitor.c",
    "examples/minimal-axisymmetric/journal/run_500.jou",
    "examples/minimal-axisymmetric/expected/expected_values.csv",
    "examples/icp-reference/README.md",
    "scripts/check_repo.py", "scripts/units_energy.py", "scripts/energy_balance.py",
    "scripts/check_udf.py", "scripts/pyfluent_readback_template.py", "scripts/make_figures.py",
    "docs/assets/minimal_geometry.svg", "docs/assets/udf_dataflow.svg",
]

ABS_PATH_PATTERNS = [
    re.compile(r"[A-Za-z]:\\Users\\(?!<)"),
    re.compile(r"[A-Za-z]:\\Research\\"),
    re.compile(r"[A-Za-z]:\\Program Files"),
    re.compile(r"AppData\\Local"),
    re.compile(r"/Users/[A-Za-z0-9_.-]+/"),
    re.compile(r"/home/[A-Za-z0-9_.-]+/"),
]
SECRET_PATTERNS = [
    re.compile(r"(?i)api[_-]?key\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}"),
    re.compile(r"(?i)password\s*[:=]\s*['\"][^'\"]{4,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
]
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CARD_ID_RE = re.compile(r"\b(ENV|GEO|BND|UDF|CONV|AUTO)-\d{2}\b")


def iter_files() -> list[Path]:
    out = []
    for p in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file():
            out.append(p)
    return sorted(out)


def check_links(md: Path, text: str, errors: list[str], warnings: list[str]) -> None:
    for m in LINK_RE.finditer(text):
        target = m.group(1)
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        path_part, _, anchor = target.partition("#")
        if not path_part:
            continue
        target_path = (md.parent / path_part).resolve()
        try:
            target_path.relative_to(ROOT.resolve())
        except ValueError:
            errors.append(f"{md.relative_to(ROOT)}: link escapes repo: {target}")
            continue
        if not target_path.exists():
            errors.append(f"{md.relative_to(ROOT)}: broken link -> {target}")
            continue
        if anchor and target_path.suffix.lower() == ".md":
            ttext = target_path.read_text(encoding="utf-8", errors="replace")
            if f'id="{anchor}"' not in ttext and f"# {anchor}" not in ttext.lower():
                # GitHub heading anchor fallback
                heading_found = False
                for line in ttext.splitlines():
                    if line.startswith("#"):
                        title = line.lstrip("#").strip().lower()
                        gh = re.sub(r"[^\w\u4e00-\u9fff\- ]", "", title).replace(" ", "-")
                        if gh == anchor.lower() or title.startswith(anchor.lower()):
                            heading_found = True
                            break
                if not heading_found:
                    errors.append(f"{md.relative_to(ROOT)}: anchor not found -> {target}")
    # bare relative md paths in backticks are not checked (descriptive text)


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    for rel in REQUIRED:
        if not (ROOT / rel).exists():
            errors.append(f"missing required file: {rel}")

    files = iter_files()
    for p in files:
        rel = p.relative_to(ROOT)
        if p.suffix.lower() in FORBIDDEN_SUFFIXES:
            errors.append(f"forbidden artifact in repo: {rel}")
        if p.name.lower() in FORBIDDEN_NAMES:
            errors.append(f"forbidden session file in repo: {rel}")
        if any(part == "libudf" for part in rel.parts):
            errors.append(f"libudf directory present: {rel}")

    text_files = [p for p in files if p.suffix.lower() in TEXT_EXTS or p.name in {".gitignore", "LICENSE"}]
    all_text = {}
    for p in text_files:
        try:
            txt = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"not valid UTF-8: {p.relative_to(ROOT)}")
            continue
        all_text[p] = txt
        for i, line in enumerate(txt.splitlines(), 1):
            for pat in ABS_PATH_PATTERNS:
                if pat.search(line):
                    errors.append(f"{p.relative_to(ROOT)}:{i}: absolute/local path pattern: {line.strip()[:90]}")
            for pat in SECRET_PATTERNS:
                if pat.search(line):
                    errors.append(f"{p.relative_to(ROOT)}:{i}: possible secret pattern")
        if p.suffix.lower() == ".md":
            check_links(p, txt, errors, warnings)

    # anchors / card ids
    ts_dir = ROOT / "docs" / "troubleshooting"
    index_name = "INDEX-故障手册总索引.md"
    defined: dict[str, Path] = {}
    for f in sorted(ts_dir.glob("*.md")):
        if f.name == index_name:
            continue
        txt = f.read_text(encoding="utf-8")
        for m in re.finditer(r'<a id="((?:ENV|GEO|BND|UDF|CONV|AUTO)-\d{2})"></a>', txt, flags=re.IGNORECASE):
            cid = m.group(1).upper()
            if cid in defined:
                errors.append(f"duplicate card id {cid}: {defined[cid].name} and {f.name}")
            defined[cid] = f
    index_txt = (ts_dir / index_name).read_text(encoding="utf-8")
    for cid in sorted(defined):
        if f"]({defined[cid].name}#{cid.lower()})" not in index_txt:
            errors.append(f"card {cid} not linked from INDEX.md")
    for md, txt in all_text.items():
        if md.suffix.lower() != ".md":
            continue
        for m in CARD_ID_RE.finditer(txt):
            cid = m.group(0)
            if cid not in defined:
                # allow numeric mentions like "v0.15" etc. only flag if looks like card ref
                line_start = txt.rfind("\n", 0, m.start()) + 1
                line_end = txt.find("\n", m.end())
                line = txt[line_start: line_end if line_end != -1 else None]
                if any(w in line for w in ("异常", "报错", "错误 C", "C4819")):
                    warnings.append(f"{md.relative_to(ROOT)}: mentions undefined card-like id {cid}")
                else:
                    errors.append(f"{md.relative_to(ROOT)}: reference to undefined card {cid}")
    for md, txt in all_text.items():
        if md.parent.name == "troubleshooting" and md.name != index_name:
            for m in CARD_ID_RE.finditer(txt):
                cid = m.group(0)
                if cid not in index_txt:
                    errors.append(f"card {cid} in {md.name} missing from INDEX.md")

    n_cards = len(defined)
    print(f"repo root: {ROOT}")
    print(f"files scanned: {len(files)}  text files: {len(text_files)}  cards: {n_cards}")
    if warnings:
        print(f"warnings: {len(warnings)}")
        for w in warnings[:30]:
            print("  WARN:", w)
    if errors:
        print(f"ERRORS: {len(errors)}")
        for e in errors[:80]:
            print("  ERROR:", e)
        if len(errors) > 80:
            print(f"  ... and {len(errors) - 80} more")
        return 1
    print("check_repo: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())