# Fluent-ICP-Learning-Lab

把一套真实做过的 **Windows + Ansys Fluent 2024 R2 + 2D 轴对称感应耦合等离子体（ICP）** 仿真经历，整理成新手能跟着做、能自己改参数、能判断对错的教程与故障手册。

这里不是 Fluent 百科，也不是研究报告堆叠。它只回答三件事：**参数为什么这样设、改完怎么验证、报错时先查哪里**。

- 科研实现和版本记录在另一个仓库（`ICP-Plasma-Simulation-and-Power-Control-Toolkit`），本仓库不复制、不替代它。
- 本仓库只放教程、可公开重建的教学示例、检查脚本和踩坑证据卡；不含原始 Case/Data、DLL、论文全文、他人代码或私有物性表。

## 第一屏：从哪开始

| 我想…… | 去这里 |
|---|---|
| 从零跑第一个算例（不装 ICP，不需要外部 Case） | [第 1 课 几何与网格](docs/tutorials/01-geometry-and-mesh.md) → [第 2 课 边界与求解](docs/tutorials/02-boundary-and-solver.md) → [第 3 课 首跑验收](docs/tutorials/03-first-run-check.md) |
| 给算例挂第一个教学 UDF | [第 4 课 常量热源 UDF](docs/tutorials/04-udf-source-term.md) |
| 按症状找坑（“电流不变”“功率到了温度不涨”） | [故障手册索引](docs/troubleshooting/INDEX.md) |
| 用 Agent / MCP / PyFluent 接管会话 | [配置 Agent 与 MCP](docs/automation/02-fluent-mcp-setup.md) |
| 看 ICP 参考工况是什么样 | [第 5 课 ICP 参考工况](docs/tutorials/05-icp-reference-case.md) 与 [examples/icp-reference](examples/icp-reference/README.md) |
| 看懂主 UDF 的数据流 | [项目 UDF 逐函数讲解](docs/udf/02-project-udf-walkthrough.md) |
| 让 Agent 按固定流程核验算例 / 查坑 | [Agent Skill：ICP 仿真工作台](skills/fluent-icp-workbench/SKILL.md)（[skills/ 说明](skills/README.md)） |

## 环境

| 项目 | 本仓库写作时对照的环境 | 说明 |
|---|---|---|
| 系统 | Windows 10/11 x64 | Linux 读者可参考思路，脚本路径写法需自行调整 |
| Fluent | Ansys Fluent 2024 R2（2024 R2，2ddp） | 菜单与 TUI 以 2024 R2 为准；新版本 API 不当作本机已支持 |
| Python | 3.10+（项目用过 3.10） | 只有 `scripts/` 的检查和 PyFluent 模板需要 |
| PyFluent | `ansys-fluent-core` 0.43.x | 项目记录 0.43.1；MCP 自带环境记录 0.43.0 |
| Fluent MCP | `ansys-fluent-mcp` 0.8.0（stdio） | 见 [MCP 安装与配置](docs/automation/02-fluent-mcp-setup.md) |
| 网格工具 | SpaceClaim / Ansys Meshing / Fluent Meshing / ICEM | 教程主线用 2D 轴对称工作流，不照搬 3D Watertight |

本仓库的脚本不依赖绝对路径，也不需要 Fluent 即可运行自检：

```powershell
python scripts/check_repo.py
python scripts/units_energy.py --self-test
python scripts/check_udf.py examples/minimal-axisymmetric/udf/lesson_source.c
```

## 学习路线

1. **主线（实验 A）**：空目录 → 2D 轴对称直管流动/传热 → 网格 → 边界与求解 → 用残差、压降、质量与能量平衡验收。
2. **UDF（实验 B）**：在同一最小算例挂 `DEFINE_SOURCE` 常量体积热源 → 用解析能量平衡对照期望功率 → 再加 `DEFINE_ADJUST` 监控。
3. **进阶（实验 C）**：读 ICP 参考工况（C90 / v1.3.0）的参数、UDS/UDM 映射与验收口径 → 用 PyFluent 或 Fluent MCP 只读接管，再做“改一项 → 读回 → 短跑 → 导出 → 核对”。

每一课的固定结构：**输入 → 步骤 → 可观察的通过标准 → 常见失败 → 自己改一个参数的练习与预期变化**。

## 已验证 与 未验证（请先看）

本仓库的“已验证”分三种，正文会在每处标注：

| 标记 | 含义 |
|---|---|
| 实机证据 | 来自原项目的源码、Fluent 日志、存盘回读或审计脚本，可追溯到版本/提交 |
| 静态/解析检查 | 脚本、单位换算与解析公式已在 Python 中实际运行；未启动 Fluent |
| 设计值，未实机复验 | 教程里最小算例的网格尺寸与设置是按官方文档和项目经验设计的；作者没有在全新机器上逐屏重跑并保留日志 |

首发版本的诚实状态：

- **已实际运行**：`scripts/check_repo.py`（全库链接、锚点、禁提交文件与路径检查）、`scripts/units_energy.py --self-test`（解析期望值）、`scripts/energy_balance.py`（两块算例与带热源算例）、`scripts/check_udf.py`（两个教学 UDF 的静态检查，并对原项目 `main_udf.c` 做过只读复核）、`scripts/make_figures.py`（生成并 XML 解析了 2 张 SVG）、`scripts/pyfluent_readback_template.py` 的 `py_compile` 语法检查。最小算例的解析期望值由 `scripts/units_energy.py` 计算并写入 `expected/`。
- **来自项目实机证据**：故障卡引用的版本、报错关键词、数值与修复结论（见各卡的“证据”栏与 [历史证据表](docs/case-evidence.md)）。
- **仅设计、未在 Fluent 里从头跑通**：最小算例从 SpaceClaim 建几何到 Fluent Solver 的逐步操作、教学 UDF 在 Fluent 中的编译与读数。请把它们当“有依据的待验证配方”，首次照做时记录你的真实输出并提 PR/Issue。
- **ICP 参考工况**：参考工况本身在原项目里跑通过（C90 热态 1.8 g/s、30 kW）；本仓库**不包含**其 Case/Data，也不声称读者能凭本仓库复现原始结果。

## 目录

```text
README.md
docs/tutorials/      从几何到结果逐课操作
docs/udf/            宏、逐函数讲解、UDS/UDM、单位与轴对称
docs/troubleshooting/ 踩坑索引与证据卡
docs/automation/     FluentMCP / PyFluent 安装、配置与排错
docs/case-evidence.md 公开可说的案例证据表
docs/references.md   精选引用与阅读理由
examples/            可公开重建的教学算例、UDF、journal、期望输出
scripts/             可重复检查脚本与图件生成
skills/              Agent Skills（首个：fluent-icp-workbench）
```

## Agent Skill

- [`skills/fluent-icp-workbench/`](skills/fluent-icp-workbench/SKILL.md)：`fluent-icp-*` 技能族的通用入口。覆盖只读核验（四功率、质量/能量平衡、出口回流、保护状态）、按症状定位 65 张故障卡、UDF 静态审查、Fluent MCP/PyFluent 只读读回与教学导航。默认只读，脚本自带 `check_udf.py`、`units_energy.py`、`energy_balance.py`。
- 命名约定与安装说明见 [`skills/README.md`](skills/README.md)。后续专项技能沿用 `fluent-icp-<topic>` 前缀（如 `fluent-icp-udf`、`fluent-icp-mcp`）。

## 许可与边界

- 本仓库新写的脚本与示例代码：MIT；新写的文档：CC BY 4.0。详见 [LICENSE](LICENSE)。
- 不包含旧项目的研究数据、第三方便件或他人材料；哪些内容被排除见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- 问题、勘误、新故障卡请先读 [CONTRIBUTING.md](CONTRIBUTING.md)。