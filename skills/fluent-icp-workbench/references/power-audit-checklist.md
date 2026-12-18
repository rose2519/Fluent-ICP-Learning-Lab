# 只读核验清单：C90 / v1.3.0 与一般 ICP 算例

> 适用：Fluent 2024 R2，2D 轴对称（2ddp），单计算进程，`ICP-Plasma-Simulation-and-Power-Control-Toolkit` v1.3.0（tag `7fffa0c`）。  
> 证据口径：标注“C90 实机”的数字来自原项目 `docs/C90_REPORT.md`、`cases/C90/` 与交付场审计；其它工况不得直接套用这些数字，只能沿用检查方法。  
> 所有检查**先只读**；写操作只在用户明确要求的工作副本上进行。

## 目录

1. 身份与模式
2. 设置读回
3. UDF 是否真的在跑
4. 四个功率口径
5. 质量与能量平衡
6. 出口回流
7. 场量与保护
8. 快照对齐与通过标准
9. 输出格式与禁止事项

## 1. 身份与模式

| 检查项 | 合格标准（基线） | 证据标记 | 不通过时先看 |
|---|---|---|---|
| 求解器模式 | Fluent Solver，非 Meshing | `[MCP]` `solver_status` / `[PyFluent]` `solver.get_state()` | AUTO-02 |
| 维度与精度 | 2D，Double Precision（2ddp；UDF 保护要求 `ND_ND==2`、`sizeof(real)==8`） | `[MCP]` `run_code` 或 `[PyFluent]` `solver.dimension` | ENV-12、GEO-06 |
| 轴对称 | 2D Axisymmetric（带旋流选项，来流无预设旋流） | `[MCP]`/`[PyFluent]` settings 或 `[GUI/journal]` | GEO-06 |
| 时间模型 | 稳态（Steady），已初始化 | `[MCP]` `solver_status` | — |
| 计算进程数 | 单计算进程（v1.3.0 硬要求） | 进程列表/日志 | ENV-12、AUTO-04 |
| 工作目录与 Case | 目标试验目录；不是别的会话 | `[MCP]` `run_code(os.getcwd())` / 标题栏 | AUTO-02 |
| 迭代/快照 | `c90.csv` 末行与 case/data 存盘步可解释（可能差 1 步，见 CONV-04） | `[CSV]` + `[GUI/journal]` | CONV-04 |

## 2. 设置读回

| 检查项 | 合格标准（C90 / v1.3.0） | 读法 |
|---|---|---|
| Cell Zones | zone 10 线圈固体 97 单元、zone 11 绝缘固体 3,664 单元（固定 300 K）；zone 12 `zone_plasma` 流体 8,461 单元 | `[MCP]` `get_state` / `list_named_objects`；`[PyFluent]` `setup.cell_zone_conditions` |
| 源项 | 流体区 Energy 源 `energy_Joule`；x 动量 `z_potential_Vector`；r 动量 `r_potential_Vector` | 同上；注意 `z_potential_Vector` 是轴向洛伦兹力，不是电势 |
| Function Hooks | Adjust = `my_adjust` | `[GUI/journal]` 或 settings；对照 `.trn` |
| UDS | 2 条（UDS0/1 只存 A 实部/虚部），**输运关闭**；6 个旧 `source_uds*` 恒返回 0 | Models → User-Defined → Scalars |
| UDM | 至少 23 个 | 同上 |
| 入口 | 质量流量回读 `0.0018 kg/s`（1.8 g/s），300 K | `[MCP]`/`[PyFluent]`/TUI 回读，不相信输入框一眼 |
| 出口 | 绝对压力 10,000 Pa（Operating Pressure = 0 Pa），回流总温 300 K | 同上；检查表压/绝压口径（BND-02） |
| 材料 | v1.3.0 挂 `air_*` 系列物性钩子；注意原表物性有已知疑点（CONV-08） | `[PyFluent]` `setup.materials` |
| 求解设置 | 压力基、Coupled、能量欠松弛 0.5、动量/温度二阶迎风、k/ε 一阶迎风、低阶格式（视版本） | `[GUI/journal]`/settings |
| 报告定义 | 进/出口质量流量、流体侧热量、温度等 | `[PyFluent]` `solution.report_definitions`；`[MCP]` `get_state` |
| 文本日志 | `.trn` 无未解释的 error；函数清单与源码一致 | 直接读文件（ENV-05） |

## 3. UDF 是否真的在跑

- 检查 `.trn` 的 `udf_names`/函数清单是否包含 `energy_Joule`、`z_potential_Vector`、`r_potential_Vector`、`my_adjust`。
- 检查 `libudf` 构建时间戳是不是本次；换目录后是否误复制旧 `libudf/`（ENV-04、ENV-06）。
- 检查 `c90.csv` 是否随时间增长，表头 `iter`、`step`、`fixed` 列是否更新；`step` 是 UDF 自己的计数，重启后从 1 重计，`iter` 沿用（CONV-04）。
- 只有“Build 窗口说成功”或“Console 说 Loaded”不够；以 `.trn` 函数清单 + DLL 时间戳 + 运行日志新行 + UDM 读数四者互证。

## 4. 四个功率口径（不要混成一个“30 kW”）

| 口径 | 定义 | 读取 | 说明 |
|---|---|---|---|
| 控制器读数 / 目标 | 目标沉积功率 `P90`，名义 30,000 W | `c90.csv` 或日志 | 这是控制器的目标值，不等于实际加进去的热 |
| P7 | 原始焦耳热 `q = ½σω²|A|²`（UDM7）的体积分 | UDF 日志 `P7_W` | 每 8 步电磁刷新后的原始场 |
| P20 | 实际施加热源（UDM20，经 0.35 松弛 + 1.12 增幅限幅后）的体积分 | UDF 日志 `P20_W`、报告 | `energy_Joule` 返回的就是 UDM20 |
| Fluent 原生报告 | User Energy Source 报告总功率 | Report Definition | 求解器口径 |
| 独立体积分 | 从存盘 σ、UDS 重算 q 再积分（同区、同一 data 快照） | 原项目 `audit.py` 或自写脚本 | 不依赖 UDF 自己的计数器 |

**各口径一致性**：

- C90 交付场四项均 ≈ 30,000 W；局部热源差 `dq_W = ∫|q − q_use| dV` 最大 0.782 W。
- 通用期望：同区同快照下，P20、原生报告与独立积分应一致到可解释的数值误差（通常远小于 1%）；P7 与 P20 若差 4–5%，先查松弛/限幅与快照差异（UDF-13），不要直接说“能量不守恒”。
- 只有“功率到了”不能算通过；还要看温度场、质量/能量闭合、回流与电流/峰温历史。

**单位与因子自检**：

- 气体质量流量：1.8 g/s = 1.8×10⁻³ kg/s（不是 1.8；BND-01）。
- 体积热源返回 W/m³；总功率 W = q‴ × 体积。
- 2D 轴对称 UDF 积分：`dV_full = 2π · C_VOLUME`；`P = Σ q · 2π · C_VOLUME`。漏乘 2π 功率为期望的 1/(2π)，多乘则 2π 倍（UDF-08、UDF-14）。Fluent 求解器施加源项和生成原生报告时已经按整圈处理，返回值里不再乘 2π。
- 峰值相量：v1.3.0 的 A、I 为峰值；与 RMS 混用会让 K、I 差 √2，功率差 2 倍。
- 独立脚本：`python3 scripts/units_energy.py --help` / `--table`；最小算例自检 `--self-test`。

## 5. 质量与能量平衡

**质量平衡**（同一步报告）：

```text
入口质量流量（回读）: 0.0018 kg/s（1.8 g/s）
净质量差 = |ṁ_in + ṁ_out| / ṁ_in   目标 < 0.1%
```

**能量平衡（流体侧，C90 交付场参照，单位 W）**：

| 项 | 数值 |
|---|---:|
| 体积源（实际加热） | +30,000 |
| 出口焓流 | −15,225.31 |
| 入口焓流 | −685.08 |
| 壁面/界面（含到固体区） | −14,082.05 |
| 净差 | +7.554（占源 0.0252%） |

符号口径：源项加热流体为正；流出流体为负（BND-06）。一般算例验收：`|净差| / |源项| < 1%` 为基本闭合；若读数是 50 W 量级（最小教学算例），对照 `scripts/energy_balance.py`。对 C90 用：

```bash
python3 scripts/energy_balance.py --mdot-in 0.0018 --T-in 300 --mdot-out 0.0018 --T-out <出口质量平均温度> --q-wall <壁面净热流> --q-source 30000
```

注意脚本默认 `q_wall` 为“流出流体为正”；按你从 Fluent 报告拿到的符号调整，并在输出中写明。

## 6. 出口回流

| 检查项 | C90 交付场实测 | 说明 |
|---|---|---|
| 出口正向流量 | 11.379 g/s | 流出计算域 |
| 出口反向流量 | 9.579 g/s | 回流进入计算域 |
| 净质量流量 | 1.800 g/s | 与入口一致 |
| 回流面积占比 | 约 69.2%（28 个出口面） | 净平衡正常但大量回流（BND-04） |

结论写法：若净流量平衡但反向流量/回流面积明显，必须说明“净质量平衡通过，但出口回流显著，不能据此排除回流对温度/组分的影响”。回流总温设为 300 K，会让回流气体以 300 K 进入，从而影响下游温度。

## 7. 场量与保护（C90 交付场参照）

| 量 | 参照值 | 备注 |
|---|---|---|
| 峰温 Tmax | 10,363.8 K（末千步 10,364.08→10,363.84） | 低于 16,000 K、高于 4,550 K 保护窗 |
| 峰值电流 I | 530.85 A | 末千步 531.036→530.854 A |
| 功率系数 K | ≈ 0.10646 W/A² | K = P / I² |
| 热源峰位 | x = 63.82 mm，r = 15.09 mm（距壁 22.41 mm），峰值 853.19 MW/m³ | 与 2019 文献热源峰位置不同，别拿错验收（CONV-14） |
| 温度峰位 | x = 69.15 mm，r = 3.00 mm | 单温模型 |
| 下游轴温 | x=250 mm≈3542 K；x=460 mm≈2785 K；x=662 mm≈2411 K | 与实验图 12 约 5600 K 仍差很多 |
| 重启复现 | Restart01 独立重启 500 步：电流 530.846 A、Tmax 10,363.83 K、热量差 2.00 W | 见 CONV-04 |
| 恒流恢复 | Hold01 固定 400 步：P20 30,000.008–30,000.975 W；恢复 400 步：30,000 W、530.844 A、差 0.566 W | — |
| UDF 保护 | 温度窗 4550–16000 K；σ ∈ [0, 1e5)；`unit90 ∈ (7.5e-3, 1e5)`；zone 10/11 固体、12 流体；几何 x<0.83 m、r<0.409 m；线圈体积项 [1.45e-4, 1.55e-4]；单元 97/3664/8461 | 任一不满足 → `[C90] STOP`，但 Fluent 可能继续迭代（ENV-15） |

**重要**：残差平稳不等于物理正确；“30 kW”可能是控制器读数，也可能来自虚高电导率（CONV-07）。只有四功率 + 质量/能量平衡 + 温度和电流历史 + 回流一起看，才能说“在当前设置下可继续研究”。这仍不等于物理模型已被实验验证。

## 8. 快照对齐与通过标准

1. 先记下当前迭代号/步号与数据来源（运行内存、存盘 case/data、CSV、独立审计文件）。
2. 所有读数按同一快照取；若 CSV 末行比存盘多一步，写明差几步及原因（CONV-04）。
3. 计算独立积分前核对 zone 列表、单元数、体积分（应等于该区物理体积）。
4. 通过判定三选一：
   - **通过（当前设置下自洽）**：四功率一致、质量/能量闭合、无 STOP、场量在合理范围、日志与快照可对上。
   - **不通过**：任一项定量检查失败或出现 STOP/异常。
   - **无法判定**：缺少活会话/关键报告/同快照数据；列出缺什么、如何补。

## 9. 输出格式与禁止事项

使用 `assets/audit-report-template.md`。要求：

- 结论先行；每条读数带单位、证据标记、快照/步号。
- 区分“日志/CSV 读数”“控制器读数”“原生报告”“独立积分”。
- 没验证的写“未验证/待核实”，不把“MCP 调用成功”写成“验收通过”。
- 不改写原始文件，不贴出 `server-info`、令牌、本机用户名路径。

## 相关卡片（在线证据卡）

- 功率与能量：CONV-06、CONV-07、UDF-13、BND-06
- 回流与单位：BND-01、BND-04、UDF-08
- 加载与保护：ENV-05、ENV-06、ENV-15、GEO-02
- 快照与重启：CONV-04
- 索引：https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/INDEX.md
- 在线验收清单：https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/04-verify-with-mcp.md