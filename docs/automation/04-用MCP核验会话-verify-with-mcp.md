# 用 Agent（MCP / PyFluent）核验一个 ICP 算例：验收清单

> 对应教程Part 5“实验 C：演示 Agent 接管一个小任务”。下面每项都给出：要确认什么、在哪读、合格标准、缺接口时怎么办。全部检查**先只读**，再动副本。

## 0. 先标明你用的是哪条通道

| 通道 | 标记 | 说明 |
|---|---|---|
| MCP 工具（`get_state` / `solver_status` / `run_code` 等） | `[MCP]` | 通过 `ansys-fluent-mcp` 调用 |
| PyFluent 直接脚本 | `[PyFluent]` | 不经 MCP |
| journal / GUI | `[GUI/journal]` | 前两者没有对应接口时的替代，不能写成 MCP 验证 |

报告里逐条带标记。项目里曾出现“MCP 未安装时期全部用 PyFluent 等价实现”的情况，当时就是这样记录的。

## 1. 会话与身份（只读）

| 检查 | 怎么读 | 合格标准 | 替代 |
|---|---|---|---|
| 会话已连接、已初始化、稳态 | `[MCP]` `session_status`、`solver_status` | 返回已连接/已初始化/Steady | `[PyFluent]` `solver.get_state()` |
| 维度与精度 | `[MCP]` `run_code` 查维度；或 `[PyFluent]` `solver.dimension` | 2D，2ddp（UDF 要求 `ND_ND==2`、`sizeof(real)==8`） | `[GUI]` General 面板 |
| 工作目录与 case | `[MCP]` 会话摘要/`run_code` 查 `os.getcwd()`、case 名 | 是目标试验目录，不是别的会话 | `[GUI]` 标题栏/最近文件 |
| 计算进程数 | 进程列表 / 日志 | 单计算进程（v1.3.0 硬要求） | `[GUI]` Console 启动信息 |

## 2. 设置读回（只读，对照参数表）

| 检查 | 怎么读 | 合格标准（C90 / v1.3.0） |
|---|---|---|
| Cell Zone Conditions（3 区类型与源项） | `[MCP]` `get_state`（`setup.cell_zone_conditions`）；`[MCP]` `list_named_objects` | zone 10/11 固体；zone 12 流体；流体能量源 `energy_Joule`、动量源 `z_potential_Vector`/`r_potential_Vector` |
| UDS 数量与输运开关 | `[MCP]` `get_state` / `[PyFluent]` settings；`[GUI]` Models → User-Defined → Scalars | 2 条 UDS 存在，**输运关闭**；6 个旧 `source_uds*` 返回 0 |
| UDM 数量 | 同上 | ≥23；下标含义见 [UDF 映射](../udf/02-项目UDF逐函数讲解-project-walkthrough.md) |
| 边界：入口/出口/壁/轴 | `[MCP]` `list_named_objects` / `get_state` | 入口质量流量**回读** 0.0018 kg/s、300 K；出口压力 10000 Pa（操作压力 0）；出口回流温度 300 K；zone 13 轴线 |
| 材料 | `[PyFluent]` `setup.materials` | 空气表挂的是 `air_*` 系列钩子；注意原表物性疑点（CONV-08） |
| 求解设置 | `[PyFluent]` `solution` 子树 | 稳态、压力基、Axisymmetric（带旋流选项）、Coupled、能量欠松弛 0.5、二阶迎风（动量/温度）、一阶迎风（k/ε）、残差监控开 |
| UDF 钩子 | `[MCP]` `get_state` / `[GUI]` Function Hooks | Adjust = `my_adjust`；三个源项挂在流体区；读 case 日志函数清单与源码哈希一致 |
| 报告定义 | `[MCP]` `get_state`（`solution.report_definitions`）；`[PyFluent]` `solution.report_definitions` | 入出口质量流量、流体侧热量、温度等可读 |

找不到具体路径时：`[MCP]` 用 `find_api`/`get_help`/`get_targeted_context`；仍不行转 `[PyFluent]` 或 `[GUI]`，并记录缺口。

## 3. 场与功率核验（同一快照）

| 检查 | 合格标准（C90 交付场实机数字） |
|---|---|
| Tmax 读回 | ≈ 10,364 K（存场）；若是 300 K，说明被初始化或读错 data |
| 峰值电流 I / K | ≈ 530.85 A；K ≈ 0.10646 W/A² |
| P7（UDM7 原始热源积分） | 30,000 W |
| P20（UDM20 实际热源积分） | 30,000 W；`dq_W` 体积分 ≤ 0.782 W |
| Fluent 原生 User Energy Source | +30,000 W |
| 独立体积分 | 与上述一致（原项目 `audit.py`：从存盘 σ、UDS 重算） |
| 入口质量流量回读 | 1.8×10⁻³ kg/s，净质量差 ≈ 0 |
| 能量闭合（流体侧） | 源 +30,000；出口 −15,225.31；入口 −685.08；壁/界面 −14,082.05；净差 +7.554 W（0.0252%） |
| 回流提醒 | 出口正向 11.379 g/s、反向 9.579 g/s，28 面约 69.2% 面积回流——净平衡无法排除回流影响（BND-04） |
| 保护与日志 | 没有 `[C90] STOP`；`c90.csv` 行数与 `.trn` 迭代对应 |
| 热源峰位 | x=63.82 mm、r=15.09 mm（距壁 22.41 mm；不是 2019 实验的 3.5 mm 热源峰验收位置） |

## 4. 演示任务：改一项 → 读回 → 短跑 → 导出 → 核对

在**副本**上做，不碰交付场：

1. 复制 case/data/源码到新 ASCII 目录，不复制 `libudf`；按 manifest 核对哈希。
2. 改一项：例如只把目标功率 `P90` 30000→27000（P01 的改法）或只改一个 report file 名字。
3. 立刻读回：确认新值在会话里生效（不是“我改过”）。
4. 短跑 20–100 步（先关旧收敛判据）：检查第一步的 I、P7、P20、Tmax 是否合理。
5. 导出 CSV / 报告文件；与预期比较：改功率为 27 kW 时 P7≈P20≈27,000 W，电流应低于 530 A、Tmax 应低于 10,364 K（参考 P01 末态 526.6 A、10,126 K）。
6. 确认无误才进入 5000 步长跑与 400 步恒流诊断；中途每段都检查 `[C90] STOP` 与源项是否归零。

## 5. 换网格前的检测清单

1. zone ID、zone 类型（solid/fluid）与单元计数（97 / 3664 / 8461）。
2. 几何范围 x<0.83 m、r<0.409 m；线圈体积项在 [1.45e-4, 1.55e-4]。
3. UDF 内部 FEM 网格是否仍覆盖新域（GEO-03）。
4. 输入哈希与源码哈希写进 `run_manifest.json`。
5. 短跑 20 步确认源项未归零、无 STOP 再长跑。

## 6. 证据标签与报告写法

- 每条结论后写 `[MCP]` / `[PyFluent]` / `[GUI/journal]` 和读取时间点（哪一步快照）。
- 区分“日志读数”“控制器读数”“原生报告”“独立审计”。
- 没验证的写“未验证/待核实”；不要把“MCP 调用成功”写成“算例已验收”。
- 已知 MCP 局限：无专用面板工具、输出可能混入迭代文本（AUTO-08）、不同客户端工具名不同。发现缺口请在 PR 中记录到 [AUTO-01](../troubleshooting/AUTO-自动化与Git-mcp-git.md#auto-01)。