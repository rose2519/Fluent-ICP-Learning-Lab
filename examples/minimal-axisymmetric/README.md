# 最小 2D 轴对称直管算例（实验 A + B）

一个不依赖任何外部 Case、不上 ICP 的教学算例：环缝入口的 2D 轴对称直管，先做无热源流动/传热验收，再挂常量体积热源 UDF 做能量平衡。它对应教程第 1–4 课。

> 状态：**设计值，未在 Fluent 里逐屏实机复验**。几何尺寸、设置与解析期望值是按 Fluent 2024 R2 与项目经验设计的；脚本 `scripts/units_energy.py` 已实际计算过本文所有解析数值。

## 目录

```text
minimal-axisymmetric/
├── README.md
├── udf/
│   ├── lesson_source.c           # DEFINE_SOURCE 常量体积热源（50 W 对应 198943.6789 W/m3）
│   └── lesson_power_monitor.c    # DEFINE_ADJUST 2π 体积分并写 lesson_power.csv
├── journal/
│   └── run_500.jou               # 500 步迭代 + 写 case/data（TUI 语法未逐条实机复验）
└── expected/
    └── expected_values.csv       # 解析期望值（不是实测输出）
```

## 几何与网格

![几何草图](../../docs/assets/minimal_geometry.svg)

| 边 | 位置（m） | Fluent 类型 |
|---|---|---|
| `inlet` | x=0，y∈[0.010,0.020] | mass-flow-inlet |
| `wall_hub` | x=0，y∈[0,0.010] | wall |
| `wall` | y=0.020，x∈[0,0.200] | wall |
| `outlet` | x=0.200，y∈[0,0.020] | pressure-outlet |
| `axis` | y=0，x∈[0,0.200] | axis |

结构化四边形网格：x 向 100 等分（Δx=2 mm，可选入口偏置），y 向 40 等分（Δy=0.5 mm，可选壁面偏置），约 4,000 单元。详细步骤见 [Part 1](../../docs/tutorials/从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md)。

## 边界与求解一览

| 项 | 值 |
|---|---|
| 维度 / 精度 / 进程 | 2D Axisymmetric；Double Precision；1 个计算进程 |
| 能量 / 粘性 | Energy On；Laminar（估计 Re≈119） |
| 材料 air | ρ=1.2 kg/m³，c_p=1006.43 J/(kg·K)，k=0.0242 W/(m·K)，μ=1.7894×10⁻⁵ kg/(m·s) |
| inlet | ṁ=1×10⁻⁴ kg/s（0.1 g/s），T=300 K，Normal to Boundary |
| outlet | Gauge 0 Pa（Operating 101325 Pa），回流总温 300 K |
| wall / wall_hub | 绝热，No-Slip |
| 求解 | Steady；SIMPLE 起步（可对比 Coupled）；二阶迎风；默认松弛 |
| 初始化 | Standard，from inlet，300 K |
| 监视 | 残差；`mdot_in`、`mdot_out`、`T_out_bulk`、`q_wall`；写入 Report File |

全部菜单路径与“为什么”见 [Part 2](../../docs/tutorials/从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md)。

## 解析期望值（基线无热源，绝热壁）

| 量 | 期望 |
|---|---|
| 流体域体积 | 2.51327×10⁻⁴ m³ |
| 入口环缝面积 | 9.42478×10⁻⁴ m² |
| 质量平衡 | \|ṁ_in + ṁ_out\|/ṁ_in < 0.1% |
| 出口质量平均温度 | 300.0 K（无热源） |
| 入口雷诺数 | ≈119 |
| 压降 | 约 10⁻² Pa 量级（记录即可，不追小数） |

## 实验 B 期望值（挂 `lesson_source.c`，绝热壁，50 W）

| 量 | 期望 |
|---|---|
| 体积热源 | 198943.6789 W/m³ |
| `lesson_power.csv` 的 power | ≈ 50.000000 W |
| `lesson_power.csv` 的 volume | ≈ 2.51327×10⁻⁴ m³ |
| 出口质量平均温度 | ≈ 796.8 K |
| 能量闭合 | \|ṁc_p(T_out−300) − 50\|/50 < 1% |

练习：热源翻倍（100 W）→ 出口 ≈ 1293.6 K；流量翻倍（2×10⁻⁴ kg/s）→ 出口 ≈ 548.4 K；壁面改 350 K → 出口略低于 796.8 K 且壁面热流为正。

## 一键自检（不用 Fluent）

```powershell
python scripts/check_udf.py examples/minimal-axisymmetric/udf/lesson_source.c
python scripts/check_udf.py examples/minimal-axisymmetric/udf/lesson_power_monitor.c
python scripts/units_energy.py --self-test
python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 796.8 --q-wall 0 --q-source 50
```

## 首次照做时请记录（并欢迎提 PR）

- 你的 Fluent 版本/小版本、Python/PyFluent 版本；
- 实际单元数、正交质量、从 SpaceClaim 到 Fluent 读入是否遇到 Named Selection 或单位问题；
- 500 步实际残差、`T_out_bulk`、`q_wall`、压降；
- 挂 UDF 后 `.trn` 的函数清单与 `lesson_power.csv` 前几行；
- 如与上面的期望不符，按 [故障手册索引](../../docs/troubleshooting/INDEX-故障手册总索引.md) 排查并反馈。