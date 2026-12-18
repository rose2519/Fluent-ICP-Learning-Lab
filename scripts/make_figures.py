#!/usr/bin/env python3
"""Generate the two lightweight SVG diagrams referenced by the tutorials.

    python scripts/make_figures.py

Outputs (overwritten, no external dependency):
    docs/assets/minimal_geometry.svg   schematic of the minimal axisymmetric case
    docs/assets/udf_dataflow.svg       data flow of the project UDF (v1.3.0)

The SVGs use only shapes/text (no embedded raster, no external fonts/links),
so they render on GitHub and can be diffed as plain text.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
FONT = "'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', sans-serif"


def minimal_geometry_svg() -> str:
    # domain in metres -> SVG px; x: 0..0.200 m -> 80..720 px (3.2 px/mm)
    def X(x_mm: float) -> float:
        return 80 + x_mm * 3.2

    def Y(y_mm: float) -> float:
        return 340 - y_mm * 14.0

    x0, x1 = X(0), X(200)
    y0, y20 = Y(0), Y(20)
    y10 = Y(10)
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="860" height="470" viewBox="0 0 860 470" role="img" '
        'aria-label="最小 2D 轴对称直管几何示意">',
        f'<rect x="0" y="0" width="860" height="470" fill="#ffffff"/>',
        f'<text x="430" y="34" text-anchor="middle" font-family="{FONT}" font-size="19" font-weight="700" fill="#1f2937">'
        '最小 2D 轴对称直管（x 为轴向，y 为径向；非等比例）</text>',
        # fluid domain
        f'<rect x="{x0:.1f}" y="{y20:.1f}" width="{x1 - x0:.1f}" height="{y0 - y20:.1f}" '
        'fill="#e0f2fe" stroke="#0369a1" stroke-width="2"/>',
        # inlet slit highlight
        f'<rect x="{x0:.1f}" y="{y20:.1f}" width="10" height="{y10 - y20:.1f}" fill="#16a34a" opacity="0.85"/>',
        f'<rect x="{x0:.1f}" y="{y10:.1f}" width="10" height="{y0 - y10:.1f}" fill="#f59e0b" opacity="0.75"/>',
        # axis
        f'<line x1="{x0 - 40:.1f}" y1="{y0:.1f}" x2="{x1 + 40:.1f}" y2="{y0:.1f}" stroke="#111827" stroke-width="2" stroke-dasharray="10 5"/>',
        f'<text x="{x1 + 46:.1f}" y="{y0 + 5:.1f}" font-family="{FONT}" font-size="14" fill="#111827">axis (y = 0)</text>',
        # walls
        f'<line x1="{x0:.1f}" y1="{y20:.1f}" x2="{x1:.1f}" y2="{y20:.1f}" stroke="#7c3aed" stroke-width="4"/>',
        f'<text x="{(x0 + x1) / 2:.1f}" y="{y20 - 10:.1f}" text-anchor="middle" font-family="{FONT}" font-size="14" fill="#5b21b6">'
        'wall（y = 20 mm，绝热，No-Slip）</text>',
        f'<line x1="{x0:.1f}" y1="{y10:.1f}" x2="{x0:.1f}" y2="{y0:.1f}" stroke="#b45309" stroke-width="4"/>',
        f'<text x="{x0 - 6:.1f}" y="{(y10 + y0) / 2 + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="13" fill="#92400e">'
        'wall_hub</text>',
        f'<text x="{x0 - 6:.1f}" y="{(y10 + y0) / 2 + 22:.1f}" text-anchor="end" font-family="{FONT}" font-size="12" fill="#92400e">'
        'x=0，y∈[0,10] mm</text>',
        # inlet
        f'<text x="{x0 - 6:.1f}" y="{y10 + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="13" fill="#166534">inlet</text>',
        f'<line x1="{x0 - 44:.1f}" y1="{(y20 + y10) / 2:.1f}" x2="{x0 - 6:.1f}" y2="{(y20 + y10) / 2:.1f}" stroke="#16a34a" stroke-width="3" marker-end="url(#arr)"/>',
        f'<text x="{x0 + 16:.1f}" y="{(y20 + y10) / 2 - 8:.1f}" font-family="{FONT}" font-size="12" fill="#166534">'
        '环形窄缝 y∈[10,20] mm</text>',
        f'<text x="{x0 + 16:.1f}" y="{(y20 + y10) / 2 + 10:.1f}" font-family="{FONT}" font-size="12" fill="#166534">'
        'ṁ = 1×10⁻⁴ kg/s，T = 300 K</text>',
        # outlet
        f'<line x1="{x1:.1f}" y1="{y10:.1f}" x2="{x1 + 44:.1f}" y2="{y10:.1f}" stroke="#0369a1" stroke-width="3" marker-end="url(#arr2)"/>',
        f'<text x="{x1 + 10:.1f}" y="{y10 - 10:.1f}" font-family="{FONT}" font-size="13" fill="#075985">outlet</text>',
        f'<text x="{x1 - 6:.1f}" y="{y10 + 26:.1f}" text-anchor="end" font-family="{FONT}" font-size="12" fill="#075985">'
        'pressure-outlet，0 Pa 表压</text>',
        # dimension lines
        f'<line x1="{x0:.1f}" y1="{y0 + 42:.1f}" x2="{x1:.1f}" y2="{y0 + 42:.1f}" stroke="#374151" stroke-width="1.5"/>',
        f'<line x1="{x0:.1f}" y1="{y0 + 34:.1f}" x2="{x0:.1f}" y2="{y0 + 50:.1f}" stroke="#374151" stroke-width="1.5"/>',
        f'<line x1="{x1:.1f}" y1="{y0 + 34:.1f}" x2="{x1:.1f}" y2="{y0 + 50:.1f}" stroke="#374151" stroke-width="1.5"/>',
        f'<text x="{(x0 + x1) / 2:.1f}" y="{y0 + 64:.1f}" text-anchor="middle" font-family="{FONT}" font-size="14" fill="#1f2937">'
        'L = 200 mm（x ∈ [0, 0.200] m）</text>',
        f'<line x1="{x1 + 96:.1f}" y1="{y0:.1f}" x2="{x1 + 96:.1f}" y2="{y20:.1f}" stroke="#374151" stroke-width="1.5"/>',
        f'<line x1="{x1 + 88:.1f}" y1="{y0:.1f}" x2="{x1 + 104:.1f}" y2="{y0:.1f}" stroke="#374151" stroke-width="1.5"/>',
        f'<line x1="{x1 + 88:.1f}" y1="{y20:.1f}" x2="{x1 + 104:.1f}" y2="{y20:.1f}" stroke="#374151" stroke-width="1.5"/>',
        f'<text x="{x1 + 108:.1f}" y="{(y0 + y20) / 2 + 5:.1f}" font-family="{FONT}" font-size="14" fill="#1f2937">R = 20 mm</text>',
        # notes
        f'<text x="80" y="432" font-family="{FONT}" font-size="12.5" fill="#374151">'
        '网格（Ansys Meshing 主线）：全四边形；x 向 100 等分（Δx = 2 mm），y 向 40 等分（Δy = 0.5 mm），约 4,000 单元。</text>',
        f'<text x="80" y="454" font-family="{FONT}" font-size="12.5" fill="#374151">'
        '流体体积 V = πR²L = 2.513274×10⁻⁴ m³；50 W 均匀体积热源 ⇒ q‴ = 198943.6789 W/m³；绝热解析出口温度 ≈ 796.8 K。</text>',
        '<defs>',
        '<marker id="arr" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#16a34a"/></marker>',
        '<marker id="arr2" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#0369a1"/></marker>',
        '</defs>',
        '</svg>',
    ]
    return "\n".join(parts) + "\n"


def udf_dataflow_svg() -> str:
    W, H = 900, 610
    box_fill = "#f8fafc"
    box_stroke = "#475569"
    accent = "#0f766e"

    def box(x, y, w, h, title, lines, fill=box_fill, stroke=box_stroke):
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>']
        out.append(f'<text x="{x + w / 2:.1f}" y="{y + 22}" text-anchor="middle" font-family="{FONT}" font-size="14" font-weight="700" fill="#0f172a">{title}</text>')
        for i, line in enumerate(lines):
            out.append(f'<text x="{x + w / 2:.1f}" y="{y + 42 + i * 17}" text-anchor="middle" font-family="{FONT}" font-size="12" fill="#334155">{line}</text>')
        return out

    def arrow(x1, y1, x2, y2, label="", color="#334155"):
        out = [f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2" marker-end="url(#af)"/>']
        if label:
            out.append(f'<text x="{(x1 + x2) / 2:.1f}" y="{(y1 + y2) / 2 - 6:.1f}" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="#475569">{label}</text>')
        return out

    p = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="v1.3.0 项目 UDF 数据流">',
        '<defs><marker id="af" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#334155"/></marker></defs>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{W / 2}" y="32" text-anchor="middle" font-family="{FONT}" font-size="19" font-weight="700" fill="#111827">'
        '项目 UDF（v1.3.0）数据流：磁矢势 → 焦耳热 → 功率积分 → 电流控制</text>',
    ]
    # Row 1: solve A, conductivity, post
    p += box(30, 60, 250, 105, "① 频域磁矢势 FEM（frozen90）",
             ["每 EVERY=8 步触发 DEFINE_ADJUST", "UDS0/1 = A 实部/虚部（输运关闭）", "A = I_peak · A₁（峰值电流响应）"])
    p += box(325, 60, 250, 105, "② 电导率查表（frozen90）",
             ["σ(T) → UDM0 = sigma", "10 kPa 空气表，底数固定 1", "检查 unit90 ∈ (7.5e-3, 1e5)"])
    p += box(620, 60, 250, 105, "③ 场量回写（UDM）",
             ["12–13 ER/EI = Eθ；14–15 JR/JI = Jθ", "16–17 BZR/BZI = Bz；18–19 BRR/BRI = Br", "8 FRAD、9 FAX = 径向/轴向力密度"])
    p += arrow(280, 112, 322, 112, "T → σ")
    p += arrow(575, 112, 617, 112)
    p += arrow(745, 165, 745, 217, "每 8 步")

    # Row 2: source + power + control
    p += box(30, 220, 270, 110, "④ 热源松弛（monitor90，每步）",
             ["q = ½ σ ω² |A|² → UDM7（JOULE）", "松弛 EM_RELAX=0.35、增幅 Q_GROWTH=1.12", "实际源项写 UDM20（USED）"], fill="#ecfdf5", stroke=accent)
    p += box(325, 220, 250, 110, "⑤ 功率积分（每步）",
             ["P7 = ∫ UDM7 dV；P20 = ∫ UDM20 dV", "轴对称为 2π·Σ C_VOLUME", "另算 dq_W = ∫|q − q_use| dV"])
    p += box(620, 220, 250, 110, "⑥ 电流控制（refresh90，每 8 步）",
             ["K = ½ω²∫σ|A₁|²dV；I_peak = √(P90/K)", "UDM5=AMPS；恒流可用 icp_hold_current", "保护：Tmax、σ、zone、几何范围、单元数"], fill="#fff7ed", stroke="#c2410c")
    p += arrow(300, 275, 322, 275, "UDM7/20")
    p += arrow(575, 275, 617, 275, "K（W/A²）")

    # Row 3: hooks & outputs
    p += box(30, 390, 390, 150, "Fluent 侧挂点与监视",
             ["DEFINE_SOURCE（9 个）：energy_Joule 读 UDM20，z/r_potential_Vector 读 UDM9/8",
              "DEFINE_ADJUST(my_adjust)：每步 monitor90，每 8 步 refresh90",
              "Report Definition：P7/P20/质量流量/温度；UDF 写 c90.csv",
              "UDS0/1 只存 A 实/虚部，UDS 输运方程在 GUI 关闭"])
    p += box(480, 390, 390, 150, "必须在同一步核对的四个功率口径",
             ["① 控制器目标 / 报告 P90（如 30000 W）",
              "② UDM5 电流 × K 计算出的设定",
              "③ 实际热源积分 P20（UDM20 × 体积 × 2π）",
              "④ 独立后处理体积分（同区、同一 data 快照）"])
    p += arrow(165, 325, 165, 387, "Energy 源")
    p += arrow(450, 275, 520, 387, "功率/电流")
    p = p[:]
    # fix arrow direction for 165,325 -> 165,387 (downwards fine)
    p += [
        f'<text x="{W / 2}" y="578" text-anchor="middle" font-family="{FONT}" font-size="12.5" fill="#475569">'
        '注：UDM 0–22 完整映射见 docs/udf/02-项目UDF逐函数讲解-project-walkthrough.md；图中数字为 v1.3.0 main_udf.c 的行为，非通用要求。</text>',
        '</svg>',
    ]
    return "\n".join(p) + "\n"


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "minimal_geometry.svg").write_text(minimal_geometry_svg(), encoding="utf-8")
    (ASSETS / "udf_dataflow.svg").write_text(udf_dataflow_svg(), encoding="utf-8")
    print("wrote", ASSETS / "minimal_geometry.svg")
    print("wrote", ASSETS / "udf_dataflow.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())