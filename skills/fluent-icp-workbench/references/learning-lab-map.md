# 公开学习仓库地图与最小算例速查

> 仓库：`https://github.com/rose2519/Fluent-ICP-Learning-Lab`（公开，代码 MIT / 文档 CC BY 4.0）。  
> 另一处是科研实现与版本记录：`ICP-Plasma-Simulation-and-Power-Control-Toolkit`（不是镜像，不复制其原始 Case/Data/私有物性表）。  
> 注意：教程里的最小算例与教学 UDF 是“设计值 + 静态检查”，原作者没有在 Fluent 里实机逐屏复验；不要把解析值说成 Fluent 实测结果。

## 文档索引

| 主题 | 文件 | 在线地址 |
|---|---|---|
| 总入口 / 学习路线 | `README.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab |
| 第 1 课：空目录建 2D 轴对称直管（几何+网格） | `docs/tutorials/01-geometry-and-mesh.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/01-geometry-and-mesh.md |
| 第 2 课：边界、材料与求解设置（实验 A） | `docs/tutorials/02-boundary-and-solver.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/02-boundary-and-solver.md |
| 第 3 课：首跑验收（残差/压降/质量/能量） | `docs/tutorials/03-first-run-check.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/03-first-run-check.md |
| 第 4 课：第一个教学 UDF（实验 B） | `docs/tutorials/04-udf-source-term.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/04-udf-source-term.md |
| 第 5 课：ICP 参考工况与 Agent 接管（实验 C） | `docs/tutorials/05-icp-reference-case.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/05-icp-reference-case.md |
| 故障手册索引（按症状查） | `docs/troubleshooting/INDEX.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/INDEX.md |
| UDF 宏速查 | `docs/udf/01-macros.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/udf/01-macros.md |
| 项目 UDF 逐函数讲解（v1.3.0） | `docs/udf/02-project-udf-walkthrough.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/udf/02-project-udf-walkthrough.md |
| Windows 编译与加载 | `docs/udf/03-compile-load-windows.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/udf/03-compile-load-windows.md |
| 单位、2π 与轴对称 | `docs/udf/04-units-and-axisymmetric.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/udf/04-units-and-axisymmetric.md |
| MCP / PyFluent / Fluent 会话的区别 | `docs/automation/01-mcp-vs-pyfluent.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/01-mcp-vs-pyfluent.md |
| Fluent MCP 安装与配置 | `docs/automation/02-fluent-mcp-setup.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/02-fluent-mcp-setup.md |
| PyFluent 实战手册 | `docs/automation/03-pyfluent-playbook.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/03-pyfluent-playbook.md |
| 用 Agent 核验 ICP 算例（验收清单） | `docs/automation/04-verify-with-mcp.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/04-verify-with-mcp.md |
| 公开案例证据表 | `docs/case-evidence.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/case-evidence.md |
| 精选引用 | `docs/references.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/references.md |
| 仓库内 Skill | `skills/fluent-icp-workbench/SKILL.md` | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/skills/fluent-icp-workbench/SKILL.md |

## 最小教学算例（实验 A + B）速查

**几何**：2D 轴对称直管，x∈[0, 0.200] m（轴向），y∈[0, 0.020] m（径向）；左边 x=0 在 y=0.010 m 处分成下半 `wall_hub`（y∈[0,0.010]）和上半 `inlet` 环缝（y∈[0.010,0.020]）；`wall` 为 y=0.020；`outlet` 为 x=0.200；`axis` 为 y=0。  
**网格主线**：Ansys Meshing，四边形 Quadrilateral/Face Meshing；水平边 100 等分（Δx=2 mm），竖直边 40 等分（Δy=0.5 mm），约 4,000 quads；Fluent Meshing 2D 工作流为备选（不要把 3D Watertight 照搬到 2D）。

| 边界/设置 | 值 |
|---|---|
| 维度/精度/进程 | 2D Axisymmetric；Double Precision；1 个计算进程 |
| 能量/粘性 | Energy On；Laminar（Re≈119） |
| 材料 air | ρ=1.2 kg/m³；c_p=1006.43 J/(kg·K)；k=0.0242 W/(m·K)；μ=1.7894×10⁻⁵ kg/(m·s) |
| inlet | 质量流量 1×10⁻⁴ kg/s（0.1 g/s）；T=300 K；Normal to Boundary |
| outlet | Gauge 0 Pa（Operating Pressure 101325 Pa）；回流总温 300 K |
| wall / wall_hub | 绝热，No-Slip |
| 初始化 | Standard，from inlet，300 K |

**解析期望值**（`examples/minimal-axisymmetric/expected/expected_values.csv`）：

| 量 | 值 | 类型 |
|---|---|---|
| 流体体积 | 2.513274×10⁻⁴ m³ | 解析 |
| 入口环缝面积 | 9.424778×10⁻⁴ m² | 解析 |
| 入口平均速度 | 0.0884 m/s | 解析 |
| 入口 Re（Dh=0.02 m） | ≈119 | 解析 |
| 50 W 均匀体积热源 | 198943.6789 W/m³ | 解析 |
| 出口质量平均温度（50 W，绝热） | ≈796.8 K | 解析 |
| 热源 100 W | ≈1293.6 K | 解析 |
| 流量翻倍至 2×10⁻⁴ kg/s | ≈548.4 K | 解析 |
| 基线压降 | 约 10⁻² Pa 量级（只作量级参考） | 估算 |
| 壁面改 350 K | 出口略低于 796.8 K，壁面热流为正 | 练习 |

**教学 UDF**：`examples/minimal-axisymmetric/udf/lesson_source.c` 只含最少的 `DEFINE_SOURCE(lesson_heat_source, ...)`，`dS[eqn]=0`，返回常量 W/m³；`lesson_power_monitor.c` 用 `DEFINE_ADJUST(lesson_integrate_power, d)` 遍历 `FLUID_THREAD_P` + `begin_c_loop_int`，以 `dv = 2π·C_VOLUME` 积分并写 `lesson_power.csv`（表头 `call,volume_m3,power_W`）。挂载：Cell Zone Conditions → 流体区 → Source Terms → Energy → 选 `lesson_heat_source::libudf`；确认 `lesson_power.csv` 的 `volume_m3 ≈ 2.51327×10⁻⁴`、`power_W ≈ 50`。

**仓库内直接可用脚本**（`scripts/`）：`check_repo.py`、`units_energy.py`、`energy_balance.py`、`check_udf.py`、`pyfluent_readback_template.py`、`make_figures.py`。本 skill 已内置前三个检查脚本中的核心（`check_udf.py`、`units_energy.py`、`energy_balance.py`），可离线运行。

## C90 / v1.3.0 参考工况要点

- 空气 10 kPa；1.76 MHz；P90=30000 W；入口 1.8 g/s（0.0018 kg/s）、300 K；Operating Pressure 0；出口 10000 Pa；Fluent 2024 R2 2ddp，稳态，压力基，轴对称，单计算进程。
- 128 带后腔体网格 12,222 单元：zone 10 线圈固体 97，zone 11 绝缘固体 3,664（固定 300 K），zone 12 流体 8,461；zone 13 轴线；14 压力出口；15 质量入口；18/19 流体侧壁面。
- 交付场验收数字与保护详见 `power-audit-checklist.md`、`udf-notes.md`；完整参数见第 5 课与 `examples/icp-reference/README.md`。
- 不做原始 Case/Data 的公开复现承诺；冷启动未验证，C01 在 300 K 2 步被保护拒绝。

## 常见问答式入口

- “帮我从零学 Fluent” → 第 1–3 课顺序；不要先上 ICP。
- “UDF 编译/加载” → 第 4 课 + `udf-notes.md`；先查编码与 `.trn`。
- “C90 结果怎么验收” → 第 5 课 + `power-audit-checklist.md`。
- “报错/异常” → `symptom-routing.md` / 第 5 课故障手册索引。
- “用 Agent 接管” → `mcp-pyfluent-notes.md` + 自动化 02–04。