#!/usr/bin/env python3
"""Read-only PyFluent readback template for an ALREADY RUNNING Fluent session.

This file is a template. It was syntax-checked (python -m py_compile) in this
repository but NOT executed against a live Fluent 2024 R2 session here; treat
the exact attribute names as "verify in your PyFluent version" and rely on the
[MCP]/[PyFluent] readback checklist in docs/automation/04-用MCP核验会话-verify-with-mcp.md.

Why two-step connect:
    launch_fluent() has failed in this project's Windows environment with
    ALLOW_REMOTE_HOST_NOT_PROVIDED (see PITFALLS.md / AUTO cards).
    Safer: start Fluent yourself with -server-info file, then connect.

Example (PowerShell), run from the folder where you want server-info written:
    & "$env:AWP_ROOT242\fluent\\ntbin\\win64\\fluent.exe" 2ddp -g -driver null `
        -sifile=server-info.txt -nm
    python scripts/pyfluent_readback_template.py --server-info server-info.txt

Or against a session launched by MCP/another process that exposes server-info.
No credentials or server-info files are stored in this repo.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path


def connect(server_info: str):
    """Connect to an existing Fluent session via server-info file."""
    import pyfluent  # lazy import: module import works without PyFluent installed
    return pyfluent.connect_to_fluent(
        server_info_file_name=str(Path(server_info).resolve()),
        allow_remote_host=True,
        insecure_mode=True,
        cleanup_on_exit=False,  # do NOT kill someone else's session on exit
    )


def _fmt(value, limit: int = 160) -> str:
    text = repr(value)
    return text if len(text) <= limit else text[:limit] + "..."


def read_only_summary(solver) -> None:
    """Print selected setup facts. Never writes settings."""
    s = solver.settings
    print("== session ==")
    for label, getter in [
        ("general", lambda: s.setup.general),
        ("energy", lambda: s.setup.models.energy.enabled),
        ("viscous", lambda: s.setup.models.viscous.model),
    ]:
        try:
            print(f"{label}: {_fmt(getter())}")
        except Exception as exc:  # noqa: BLE001 - report, do not crash readback
            print(f"{label}: <unavailable: {type(exc).__name__}: {exc}>")

    try:
        zones = s.setup.cell_zone_conditions.get_active_child_names()
        print(f"cell zones ({len(zones)}): {zones}")
        for z in zones:
            try:
                print(f"  zone {z}: {_fmt(s.setup.cell_zone_conditions[z].get_state())}")
            except Exception as exc:  # noqa: BLE001
                print(f"  zone {z}: <unavailable: {type(exc).__name__}>")
    except Exception as exc:  # noqa: BLE001
        print(f"cell zones: <unavailable: {type(exc).__name__}: {exc}>")

    try:
        bc = s.setup.boundary_conditions
        names = bc.get_active_child_names()
        for kind in ("velocity_inlet", "mass_flow_inlet", "pressure_outlet", "wall"):
            try:
                k = bc[kind] if kind in names else None
            except Exception:  # noqa: BLE001
                k = None
            try:
                sub = getattr(bc, kind)
                cn = sub.get_active_child_names()
            except Exception:  # noqa: BLE001
                cn = []
            if cn:
                print(f"{kind}: {cn}")
    except Exception as exc:  # noqa: BLE001
        print(f"boundary conditions: <unavailable: {type(exc).__name__}: {exc}>")

    try:
        u = s.setup.models.user_defined.scalar_equations
        print(f"uds count (scalar_equations): {_fmt(u.get_state())[:120]}")
    except Exception as exc:  # noqa: BLE001
        print(f"uds: <unavailable: {type(exc).__name__}>")

    try:
        rd = s.solution.report_definitions
        print(f"report definitions children: {rd.get_active_child_names()}")
    except Exception as exc:  # noqa: BLE001
        print(f"report definitions: <unavailable: {type(exc).__name__}>")

    print("NOTE: read-only template; verify attributes against your PyFluent version.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server-info", required=True, help="path to Fluent server-info file (never commit it)")
    ap.add_argument("--retries", type=int, default=3)
    args = ap.parse_args(argv)
    if not Path(args.server_info).exists():
        print(f"server-info not found: {args.server_info}")
        return 2
    last_exc = None
    for attempt in range(1, args.retries + 1):
        try:
            solver = connect(args.server_info)
            break
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            print(f"connect attempt {attempt} failed: {type(exc).__name__}: {exc}")
            time.sleep(2)
    else:
        print(f"could not connect: {last_exc}")
        return 1
    read_only_summary(solver)
    # Do not call solver.exit(); disconnect keeps the existing session alive.
    for name in ("disconnect", "disconnect_from_server"):
        fn = getattr(solver, name, None)
        if callable(fn):
            try:
                fn()
            except Exception:  # noqa: BLE001
                pass
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())