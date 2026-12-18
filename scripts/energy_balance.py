#!/usr/bin/env python3
"""Check energy balance from Fluent report-definition readings.

Sign convention
    q_source : heat added to the fluid by the UDF/volume source [W], > 0 adds
    q_wall   : heat leaving the fluid through walls [W], > 0 leaves
Expected: mdot*cp*(T_out_bulk - T_in) = q_source - q_wall

Examples
    python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 300
    python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 796.8 --q-source 50
"""
from __future__ import annotations

import argparse
import sys

from units_energy import CP_AIR, energy_balance


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mdot-in", type=float, required=True, help="inlet mass flow magnitude [kg/s]")
    ap.add_argument("--T-in", dest="t_in", type=float, required=True, help="inlet temperature [K]")
    ap.add_argument("--mdot-out", type=float, default=None, help="outlet mass flow magnitude [kg/s], default=mdot-in")
    ap.add_argument("--T-out", dest="t_out", type=float, required=True, help="outlet mass-weighted average temperature [K]")
    ap.add_argument("--q-wall", type=float, default=0.0, help="wall heat loss [W], positive leaves fluid")
    ap.add_argument("--q-source", type=float, default=0.0, help="volumetric source total [W]")
    ap.add_argument("--cp", type=float, default=CP_AIR, help="specific heat [J/(kg K)]")
    args = ap.parse_args(argv)

    mdot_out = args.mdot_out if args.mdot_out is not None else args.mdot_in
    res = energy_balance(args.mdot_in, args.t_in, mdot_out, args.t_out,
                         q_wall=args.q_wall, q_source=args.q_source, cp=args.cp)
    mass_imbalance = abs(args.mdot_in - mdot_out) / max(args.mdot_in, 1e-30)
    print(f"flow enthalpy rise : {res['q_flow_W']: .6f} W")
    print(f"expected (source - wall) : {args.q_source - args.q_wall: .6f} W")
    print(f"residual           : {res['residual_W']: .6f} W")
    print(f"relative residual  : {res['relative'] * 100: .4f} %")
    print(f"mass imbalance     : {mass_imbalance * 100: .3e} %")
    ok = abs(res["relative"]) < 0.01 and mass_imbalance < 0.001
    print("PASS" if ok else "CHECK (target: |relative residual| < 1%, mass imbalance < 0.1%)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())