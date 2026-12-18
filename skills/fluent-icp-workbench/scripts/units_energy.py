#!/usr/bin/env python3
"""Unit conversions and energy-balance helpers for the tutorial minimal case.

Run:
    python scripts/units_energy.py --self-test
    python scripts/units_energy.py --table

No third-party dependency. All values SI unless noted.
"""
from __future__ import annotations

import argparse
import math
import sys

CP_AIR = 1006.43          # J/(kg K)
RHO_AIR = 1.2             # kg/m3
MU_AIR = 1.7894e-5        # kg/(m s)
R_TUBE = 0.020            # m
L_TUBE = 0.200            # m
R_IN = 0.010              # m, inner radius of annular slit
MDOT = 1.0e-4             # kg/s (= 0.1 g/s)
Q_TARGET = 50.0           # W


def gs_to_kgs(g_s: float) -> float:
    """1 g/s = 1e-3 kg/s. Common 1000x mistake guard."""
    return g_s * 1.0e-3


def kgs_to_gs(kg_s: float) -> float:
    return kg_s * 1.0e3


def tube_volume(radius_m: float, length_m: float) -> float:
    return math.pi * radius_m * radius_m * length_m


def annulus_area(r_outer_m: float, r_inner_m: float) -> float:
    return math.pi * (r_outer_m ** 2 - r_inner_m ** 2)


def volumetric_source(power_w: float, volume_m3: float) -> float:
    """DEFINE_SOURCE energy source returns W/m3, not total W."""
    return power_w / volume_m3


def bulk_delta_t(q_w: float, mdot_kg_s: float, cp: float = CP_AIR) -> float:
    """Adiabatic steady rise: dT = Q / (mdot * cp)."""
    return q_w / (mdot_kg_s * cp)


def rebuild_axisym_volume(sum_c_volume_per_rad: float) -> float:
    """In 2D axisymmetric UDF, C_VOLUME is full-ring volume / 2*pi."""
    return 2.0 * math.pi * sum_c_volume_per_rad


def reynolds(mdot_kg_s: float, area_m2: float, dh_m: float,
             rho: float = RHO_AIR, mu: float = MU_AIR) -> float:
    u = mdot_kg_s / (rho * area_m2)
    return rho * u * dh_m / mu


def pressure_drop_order(mdot_kg_s: float) -> dict:
    """Rough laminar estimate for the 20 mm radius, 0.2 m tube (order only)."""
    area_tube = math.pi * R_TUBE ** 2
    u_tube = mdot_kg_s / (RHO_AIR * area_tube)
    dh = 2.0 * R_TUBE
    re = RHO_AIR * u_tube * dh / MU_AIR
    f = 64.0 / re
    dp_friction = f * (L_TUBE / dh) * 0.5 * RHO_AIR * u_tube ** 2
    dp_dyn_inlet = 0.5 * RHO_AIR * u_tube ** 2
    return {"u_tube_m_s": u_tube, "Re_tube": re, "dp_friction_Pa": dp_friction,
            "dp_dynamic_Pa": dp_dyn_inlet}


def energy_balance(mdot_in: float, t_in: float, mdot_out: float, t_out_bulk: float,
                   q_wall: float = 0.0, q_source: float = 0.0,
                   cp: float = CP_AIR) -> dict:
    """Sign convention: q_source > 0 adds heat to the fluid;
    q_wall > 0 is heat leaving the fluid through walls.
    Expected: mdot*cp*(T_out - T_in) = q_source - q_wall.
    """
    q_flow = mdot_out * cp * (t_out_bulk - t_in) if mdot_in == mdot_out else None
    if q_flow is None:
        q_flow = 0.5 * (mdot_in + mdot_out) * cp * (t_out_bulk - t_in)
    residual = q_flow - (q_source - q_wall)
    denom = abs(q_source - q_wall) if abs(q_source - q_wall) > 1e-12 else max(abs(q_flow), 1e-12)
    return {"q_flow_W": q_flow, "residual_W": residual, "relative": residual / denom}


def expected_table() -> list[tuple[str, float, str]]:
    v = tube_volume(R_TUBE, L_TUBE)
    a = annulus_area(R_TUBE, R_IN)
    qvol = volumetric_source(Q_TARGET, v)
    dt = bulk_delta_t(Q_TARGET, MDOT)
    re = reynolds(MDOT, a, 2.0 * (R_TUBE - R_IN))
    pd = pressure_drop_order(MDOT)
    return [
        ("fluid volume", v, "m3"),
        ("inlet annulus area", a, "m2"),
        ("volumetric heat source (50 W)", qvol, "W/m3"),
        ("outlet bulk T (50 W, adiabatic)", 300.0 + dt, "K"),
        ("outlet bulk T (100 W, adiabatic)", 300.0 + 2.0 * dt, "K"),
        ("outlet bulk T (50 W, double flow)", 300.0 + 0.5 * dt, "K"),
        ("inlet Reynolds (annulus Dh)", re, "-"),
        ("tube friction dp estimate", pd["dp_friction_Pa"], "Pa"),
        ("inlet dynamic pressure", pd["dp_dynamic_Pa"], "Pa"),
    ]


def self_test() -> None:
    assert abs(gs_to_kgs(1.8) - 0.0018) < 1e-15
    assert abs(kgs_to_gs(0.0018) - 1.8) < 1e-12
    v = tube_volume(R_TUBE, L_TUBE)
    assert abs(v - 2.5132741228718345e-4) < 1e-15
    assert abs(annulus_area(R_TUBE, R_IN) - 9.42477796076938e-4) < 1e-15
    qvol = volumetric_source(50.0, v)
    assert abs(qvol - 198943.67886486914) < 1e-6
    assert abs(qvol * v - 50.0) < 1e-9
    dt = bulk_delta_t(50.0, MDOT)
    assert abs(dt - 496.8056) < 0.01
    assert abs(300.0 + dt - 796.8056) < 0.01
    assert abs(300.0 + 0.5 * dt - 548.4028) < 0.01
    # 2*pi reconstruction: per-radian volume is V/(2*pi)
    assert abs(rebuild_axisym_volume(v / (2 * math.pi)) - v) < 1e-15
    # axisymmetric 2*pi guard: forgetting 2*pi gives 50/(2*pi) W
    assert abs((qvol * (v / (2 * math.pi))) - 50.0 / (2 * math.pi)) < 1e-9
    re = reynolds(MDOT, annulus_area(R_TUBE, R_IN), 2.0 * (R_TUBE - R_IN))
    assert 100.0 < re < 140.0
    eb = energy_balance(MDOT, 300.0, MDOT, 300.0 + dt, q_wall=0.0, q_source=50.0)
    assert abs(eb["residual_W"]) < 1e-6
    eb2 = energy_balance(MDOT, 300.0, MDOT, 300.0, q_wall=0.0, q_source=0.0)
    assert abs(eb2["residual_W"]) < 1e-12
    print("units_energy self-test: ALL PASSED")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--table", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
    if args.table or not args.self_test:
        print(f"{'quantity':38s} {'value':>16s}  unit")
        print("-" * 68)
        for name, val, unit in expected_table():
            if abs(val) < 1e-3 and val != 0:
                print(f"{name:38s} {val:16.4e}  {unit}")
            else:
                print(f"{name:38s} {val:16.6g}  {unit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())