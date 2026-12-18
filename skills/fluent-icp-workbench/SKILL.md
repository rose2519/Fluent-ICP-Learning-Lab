---
name: fluent-icp-workbench
display_name: "ICP 仿真工作台"
description: "Ansys Fluent 2024 R2 轴对称 ICP 仿真的工作台：只读核验算例与功率/能量平衡、按症状定位踩坑、静态审查 UDF、通过 Fluent MCP/PyFluent 读取会话、导航公开实验教程。用户提到 Fluent ICP、等离子体炬、C90 或 v1.3.0 验收、P7/P20 功率对不上、UDM/UDS、电流不变、温度不涨、熄火、回流、UDF 编译或没生效、Fluent MCP/PyFluent 读回、最小 2D 轴对称算例等场景时使用。默认只读；不用于自行修改科研原算例、自动点火或无人值守长跑。"
---

# ICP 仿真工作台

这是 `fluent-icp-*` 技能族的通用入口（后续专项技能可命名为 `fluent-icp-udf`、`fluent-icp-mcp`、`fluent-icp-chamber` 等）。它把“这个 Fluent ICP 算例现在能不能信、错在哪、下一步查什么”变成一套固定流程。

**适用基线**：Ansys Fluent 2024 R2，2D 轴对称（2ddp），单计算进程；科研证据来自 `ICP-Plasma-Simulation-and-Power-Control-Toolkit` 的 v1.3.0（tag `7fffa0c`）及后续单温研究记录；公开教程与故障手册在 `Fluent-ICP-Learning-Lab`（`https://github.com/rose2519/Fluent-ICP-Learning-Lab`）。遇到其它版本/网格时，明确写出“基线不同，以下仅作参考”。

## 0. 四条硬规矩

1. **只读优先**：默认不修改 Case/Data、不改设置、不写 journal、不启动或终止任何 Fluent 进程。用户明确要求写入时，只在复制出的新工作副本上做，并先备份、记录来源与哈希。
2. **证据分层**：每条结论标 `[MCP]`、`[PyFluent]`、`[GUI/journal]`、`[CSV]`、`[static]` 或 `[未验证]`。没读到的写“未读取”，不编造数值、日志、通过率；不把“编译成功”“MCP 调用成功”说成“算例已验收”。
3. **原始资料不动**：科研库的 `v0/`、`v1/`、交付场与历史输入只读；不覆盖、不清理、不 `git add .`；不提交 `.cas/.dat/.h5/.msh`、DLL、`libudf/`、`.trn`、`server-info`、私有物性表、本机绝对路径或密钥。
4. **异常即停**：见到 `[C90] STOP`、输出中断、Tmax/电导率/zone 类型/几何范围异常、或无法确认当前加载的是哪一版库时，停止推进，只汇报已确认事实与现场位置。

## 1. 先判断证据从哪来

按以下顺序找**当前可用**的证据源，找不到就降级并注明，不要假装连上了 Fluent：

| 优先级 | 证据源 | 怎么确认可用 | 能做什么 |
|---|---|---|---|
| 1 | 运行中的 Fluent 会话（经 MCP 工具） | `session_status`、`solver_status` 有返回 | 只读查会话、设置、报告定义；必要时 `run_code`（先只读） |
| 2 | 运行中的 Fluent 会话（PyFluent 直连） | 有会话的 `server-info` 文件或 ip:port（占位符，绝不贴出） | 只读读回 settings / 报告 / 导出 |
| 3 | 已保存的文件 | Case/Data 文件名、`.trn`、`c90.csv`、`*.out`、report 文件、源码 | 离线检查、脚本核算、历史对照 |
| 4 | 用户贴出的片段 | 仅限用户给出的日志/表格/代码 | 只对片段本身下结论 |

没有活会话时，报告标题写 **“离线/静态核验（未连接 Fluent）”**，不要用“会话正常”“已运行”等措辞。

## 2. 意图分流

| 用户想做什么 | 进入模式 | 先读 |
|---|---|---|
| 看看某个正在跑/存盘的 ICP 算例对不对、功率/能量是否闭合 | A 只读核验 | `references/power-audit-checklist.md` |
| 报错、现象异常、结果对不上、想找根因 | B 症状定位 | `references/symptom-routing.md` |
| 审查/修改 UDF、编译加载、改了没生效 | C UDF 审查 | `references/udf-notes.md` + `scripts/check_udf.py` |
| 从零学 Fluent 2D 轴对称、跑最小算例、看教程 | D 上手导航 | SKILL.md 第 6 节 + 公开仓库链接 |
| 要写入、点数、续跑、改设置 | E 写入任务 | 先说明风险并得到明确确认；仅在副本上，按 `references/udf-notes.md` 的保护清单执行 |

## 3. 模式 A：只读核验（核心流程）

**目标**：给出“同一快照、同一区域口径”的验收结论，而不是只看一个 30 kW 读数。所有数字都要能在同一迭代步对上。

1. **确认身份**：Fluent 版本/小版本、2D 还是 3D、单/双精度（2ddp）、Solver 还是 Meshing、稳态/瞬态、是否轴对称、计算进程数、工作目录/Case 名、当前迭代步/是否初始化。任一不符合基线（如 3D、单精度 `2d`、多计算进程、Meshing）先停下来说明。
2. **读回设置**：Cell Zone Conditions（zone 10/11 应为固体、zone 12 流体；v1.3.0 要求单元计数 97 / 3,664 / 8,461）、能量与动量源项挂的是 `energy_Joule`、`z_potential_Vector`、`r_potential_Vector`；Function Hooks 的 Adjust 是 `my_adjust`；UDS 数量 ≥2 且**输运关闭**；UDM 数量 ≥23；入口质量流量回读 `1.8×10⁻³ kg/s`、300 K；出口绝对压力 `10000 Pa`（Operating Pressure 0）、回流总温 300 K；材料挂的 `air_*` 钩子；报告定义存在。
3. **核对 UDF 是否真的在跑**：读 `.trn` 的函数清单、`libudf` 构建时间戳、`c90.csv` 是否在增长、迭代步与 `step` 列是否对应；没有新日志就先查加载（ENV-05、ENV-06），不要直接解读结果。
4. **四功率 + 两条平衡**（同一快照）：
   - 控制器/目标 P90（名义 30,000 W）；
   - P7 = ∫ UDM7（原始焦耳热）dV；
   - P20 = ∫ UDM20（限幅、松弛后的实际热源）dV，同时看 `dq_W = ∫|q − q_use| dV`；
   - Fluent 原生 User Energy Source 报告；
   - 独立体积分（从存盘 σ/UDS 重算或 TUI/Report 读同区同快照）。

   能量账：源 +30,000、出口 −15,225.31、入口 −685.08、壁/界面 −14,082.05 W，净差 +7.554 W（0.0252%）；质量平衡：入口 1.8 g/s，出口正向 11.379 g/s、反向 9.579 g/s、净 1.800 g/s，约 69.2% 出口面积回流。**净流量正常不能排除回流影响**。

   场量参照：Tmax ≈ 10,363.8 K、峰值电流 I ≈ 530.85 A、K ≈ 0.10646 W/A²、热源峰 x=63.82 mm / r=15.09 mm（距壁 22.41 mm）。以上是 **C90 / v1.3.0 交付场**的参照值，只用于同版本同快照对照，不是所有工况的通用合格线；其它工况写清期望来源或标 `[未验证]`。
5. **查保护与物理合理性**：日志无 `[C90] STOP`；Tmax 在 UDF 窗口 `[4550, 16000] K` 内；σ 范围保护与 `unit90 ∈ (7.5e-3, 1e5)`；检查步数/快照是否错位（CONV-04）；检查 90 kW 面板标签、30 kW 沉积目标、控制器读数与真实热源是否被混为一谈。
6. **输出**：按 `assets/audit-report-template.md` 给出结论、证据表、未验证项、下一步。每行写清通道与快照。

细则、字段读法与判定表见 `references/power-audit-checklist.md`。

## 4. 模式 B：按症状定位

1. 在 `references/symptom-routing.md` 按用户原话或报错关键词命中卡片编号（ENV/GEO/BND/UDF/CONV/AUTO）。
2. 读取对应卡片（可离线时读公开仓库里的 `docs/troubleshooting/<分类>.md` 对应锚点），用卡片结构回答：**最快检查 → 根因（区分“实机证据”和“通用风险”）→ 修复 → 验证 → 仍未知**。
3. 未命中任何卡片时，明确说“未命中现有证据卡”，给出最多 2 个待验证假设并标 `[推测]`，不要套用相似卡片当结论。
4. 通用排查顺序：版本/Case/快照 → 单位与维度/轴对称 → 当前加载的库与 hooks → zone/边界/初值 → 求解设置 → 物理解释。不要一上来就怪网格或让用户改松弛因子。

高频入口：功率到了温度不涨查 CONV-06/CONV-07/UDF-13；改了 UDF 没变化查 ENV-05/ENV-06；温度切换后跳高查 CONV-03；出口大量回流查 BND-04；冷启动点不着查 CONV-10；换网格触发保护查 GEO-02/GEO-03；2π 倍/1000 倍查 UDF-08/UDF-14/BND-01/BND-03；`[C90] STOP` 后仍在迭代查 ENV-15；MCP/PyFluent 连不上查 ENV-03/AUTO-01/AUTO-02/AUTO-05。

## 5. 模式 C：UDF 静态审查

先跑脚本（只读、不编译、不需要 Fluent）：

```bash
python3 scripts/check_udf.py <你的文件.c>
python3 scripts/units_energy.py --self-test
python3 scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 796.8 --q-source 50
```

脚本只处理编码/BOM、括号、`udf.h`、`DEFINE_*` 清单、`dS[eqn]`、`begin_c_loop` 并行风险、`RP_HOST`、绝对路径、`fopen/fclose` 等静态问题；**不等于 MSVC 编译通过**。

然后按 `references/udf-notes.md` 人工核对：

- 精度/维度/并行/zone ID/单元计数/几何范围/UDS、UDM 数量保护；
- 2D 轴对称积分是否恰乘一次 2π：`P = Σ q · 2π · C_VOLUME`；`DEFINE_SOURCE` 返回值是 W/m³，不再乘 2π；
- 单位：m、kg/s、W、W/m³、rad/s；g/s 写成 kg/s 会差 1000 倍，Hz 当 ω 会让焦耳热差约 39 倍；
- 峰值相量 vs RMS（差 √2，功率差 2 倍）；
- 修改后是否重新 Build → Load、case 里 hooks 是否重新选、`.trn` 是否出现新函数、DLL 时间戳是否更新；旧 `libudf` 不要复制到新目录。

`references/udf-notes.md` 附 v1.3.0 的 UDM 映射、`DEFINE_SOURCE` 清单与 `refresh90` 保护阈值，仅供对照，不要当成其它版本自动成立。

## 6. 模式 D：上手与公开教程

公开资料（可直接给用户链接）：

| 需求 | 页面 |
|---|---|
| 总入口 / 学习路线 | https://github.com/rose2519/Fluent-ICP-Learning-Lab |
| 从零最小 2D 轴对称：几何与网格 | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/01-geometry-and-mesh.md |
| 边界与求解设置 | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/02-boundary-and-solver.md |
| 首跑验收 | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/03-first-run-check.md |
| 第一个教学 UDF（常量体积热源） | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/04-udf-source-term.md |
| ICP 参考工况（C90/v1.3.0） | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/tutorials/05-icp-reference-case.md |
| 按报错找坑 | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/INDEX.md |
| Fluent MCP 配置与核验 | https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/02-fluent-mcp-setup.md |

最小教学算例的关键值（**设计值，未在 Fluent 中实机逐屏复验**）：轴向 x∈[0, 0.200] m、径向 y∈[0, 0.020] m 的 2D 轴对称直管；入口为 x=0 上 y∈[0.010, 0.020] m 的环缝，ṁ = 1×10⁻⁴ kg/s（0.1 g/s）、300 K；出口 0 Pa 表压；壁面绝热；层流，Re ≈ 119；流体体积 2.513274×10⁻⁴ m³；50 W 对应 q‴ = 198943.6789 W/m³，解析出口质量平均温度 ≈ 796.8 K；100 W → ≈ 1293.6 K；流量翻倍 → ≈ 548.4 K。不要把解析值说成 Fluent 实测结果。更多见 `references/learning-lab-map.md`。

## 7. 模式 E：写入/续跑（高风险）

默认拒绝直接动手，先把方案、副本路径、只改哪一项、回滚方式、停止条件列给用户确认。获批后也只在新 ASCII 目录副本执行：不复制旧 `libudf/`；记录父试验、源码/输入哈希、迭代起点；改一项立刻读回；先短跑 20–100 步确认 I/P7/P20/Tmax/源项未归零且无 STOP，再考虑长跑；每段后读 `c90.csv` 与 `.trn`；不杀不属于自己启动的 Fluent 进程。

## 8. 工具连接要点（详见 references/mcp-pyfluent-notes.md）

- **Fluent MCP**（`ansys-fluent-mcp` 0.8.0，stdio）：先 `session_status`，再按需 `connect`、`solver_status`、`get_state`、`list_named_objects`、`find_api`、`get_help`、`run_code`。0.8.0 没有“每个面板一个专用工具”；缺接口就降级到 PyFluent/journal/GUI 并标 `[MCP 缺口]`。
- **PyFluent**（`ansys-fluent-core` 0.43.x）：接已有会话用 `pyfluent.connect_to_fluent(server_info_file_name=..., allow_remote_host=True, insecure_mode=True, cleanup_on_exit=False)`；`launch_fluent()` 在 Windows 项目里曾报 `ALLOW_REMOTE_HOST_NOT_PROVIDED`，可改“自起进程 + 连接”两步法。不要替换 `sys.stdout` 为自定义对象（会卡死），重定向用真实文件。
- **凭据**：`server-info`/`serverinfo.txt`、令牌、`config.toml` 真实内容不进仓库、不进聊天；配置用占位符。
- **报告写法**：文首放结论（通过/不通过/无法判定 + 一句原因），随后证据表（检查项｜读数｜单位｜期望/依据｜证据标记与快照｜状态），最后列未验证与下一步。简短直接，不堆砌泛泛的 Fluent 教材内容。

## 9. 资源地图

| 文件 | 什么时候读 |
|---|---|
| `references/power-audit-checklist.md` | 模式 A；四功率口径、平衡公式、通过标准、C90 参照值 |
| `references/symptom-routing.md` | 模式 B；症状→卡片→最快检查→公开链接 |
| `references/udf-notes.md` | 模式 C/E；v1.3.0 钩子/UDM/保护清单、单位与 2π、加载确认 |
| `references/mcp-pyfluent-notes.md` | 需要连会话或排查 MCP/PyFluent 时 |
| `references/learning-lab-map.md` | 模式 D；公开仓库内容索引与最小算例期望值 |
| `scripts/check_udf.py` | UDF 静态自检（不编译） |
| `scripts/units_energy.py` | 单位/解析值自检，或计算 g/s→kg/s、体积源、温升 |
| `scripts/energy_balance.py` | 用 Fluent 报告读数检查质量/能量闭合 |
| `assets/audit-report-template.md` | 模式 A 输出报告模板 |