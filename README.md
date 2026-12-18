# Fluent-ICP-Learning-Lab

把一套真实做过的 **Windows + Ansys Fluent 2024 R2 + 2D 轴对称感应耦合等离子体（ICP）** 仿真经历，整理成新手能跟着做、能自己改参数、能判断对错的教程、故障手册与踩坑复盘。

这里不是 Fluent 百科，也不是研究报告堆叠。它只回答三件事：**参数为什么这样设、改完怎么验证、报错时先查哪里**。

- 科研实现和版本记录在另一个仓库（`ICP-Plasma-Simulation-and-Power-Control-Toolkit`），本仓库不复制、不替代它。
- Agent Skill 已独立成库，见 **[Fluent-ICP-Skills](https://github.com/rose2519/Fluent-ICP-Skills)**（首个技能 `fluent-icp-workbench`）。
- 本仓库只放教程、可公开重建的教学示例、检查脚本、踩坑证据卡与经验复盘；不含原始 Case/Data、DLL、论文全文、他人代码或私有物性表。

## 第一屏：从哪开始

| 我想…… | 去这里 |
|---|---|
| **从零开始一步步做**（只看一个文档就够） | **[从零开始：2D 轴对称 ICP 仿真完整教程（Step-by-Step）](docs/tutorials/从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md)**：Part 1 几何与网格 → Part 2 边界与求解 → Part 3 首跑验收 → Part 4 教学 UDF → Part 5 ICP 参考工况与 Agent 接管 |
| 看看我踩过哪些坑、为什么会踩 | **[踩坑全记录·完整总结（ALL-MISTAKES）](docs/mistakes/00-踩坑全记录-完整总结-ALL-MISTAKES.md)** |
| 按症状查故障卡（“功率到了温度不涨”“电流一直降”） | [故障手册总索引（Troubleshooting Index）](docs/troubleshooting/INDEX-故障手册总索引.md) |
| 深入单个问题：现象—原因—解决 | [专题复盘目录](docs/mistakes/00-踩坑全记录-完整总结-ALL-MISTAKES.md#专题文档)：功率没进温度、电流缓降与多稳态、周期性熄火与缩放补丁、单位物性 2π、UDF 没生效、物性红灯与文献误读、自动化环境 |
| 看懂主 UDF 的数据流与逐函数含义 | [项目 UDF 逐函数讲解](docs/udf/02-项目UDF逐函数讲解-project-walkthrough.md) |
| 用 Agent / MCP / PyFluent 接管会话 | [配置 Fluent MCP](docs/automation/02-配置FluentMCP-fluent-mcp-setup.md) · [PyFluent 操作手册](docs/automation/03-PyFluent操作手册-pyfluent-playbook.md) |
| 让 Agent 按固定流程核验算例 / 查坑 | **[Fluent-ICP-Skills → fluent-icp-workbench](https://github.com/rose2519/Fluent-ICP-Skills/tree/main/fluent-icp-workbench)** |
| 看 ICP 参考工况与公开证据 | [Part 5 ICP 参考工况](docs/tutorials/从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md#part-5icp-参考工况与-agent-接管icp-reference--agent) · [案例证据表](docs/案例证据表-case-evidence.md) |

> 教程不再拆成多个课次文件：**新手主线只有上面那一个 Step-by-Step 文档**，内部按 Part 1–Part 5 分段；其他文档用于查问题和看复盘。

## 环境

| 项目 | 本仓库写作时对照的环境 | 说明 |
|---|---|---|
| 系统 | Windows 10/11 x64 | Linux 读者可参考思路，脚本路径写法需自行调整 |
| Fluent | Ansys Fluent 2024 R2（2024 R2，2ddp） | 菜单与 TUI 以 2024 R2 为准；新版本 API 不当作本机已支持 |
| Python | 3.10+（项目用过 3.10） | 只有 `scripts/` 的检查和 PyFluent 模板需要 |
| PyFluent | `ansys-fluent-core` 0.43.x | 项目记录 0.43.1；MCP 自带环境记录 0.43.0 |
| Fluent MCP | `ansys-fluent-mcp` 0.8.0（stdio） | 见 [MCP 安装与配置](docs/automation/02-配置FluentMCP-fluent-mcp-setup.md) |
| 网格工具 | SpaceClaim / Ansys Meshing / Fluent Meshing / ICEM | 教程主线用 2D 轴对称工作流，不照搬 3D Watertight |

本仓库的脚本不依赖绝对路径，也不需要 Fluent 即可运行自检：

```powershell
python scripts/check_repo.py
python scripts/units_energy.py --self-test
python scripts/check_udf.py examples/minimal-axisymmetric/udf/lesson_source.c
```

## 学习路线（都在同一个教程文档里）

1. **Part 1–3（实验 A）**：空目录 → 2D 轴对称直管流动/传热 → 网格 → 边界与求解 → 用残差、压降、质量与能量平衡验收。
2. **Part 4（实验 B）**：在同一最小算例挂 `DEFINE_SOURCE` 常量体积热源 → 用解析能量平衡对照期望功率 → 再加 `DEFINE_ADJUST` 监控。
3. **Part 5（实验 C）**：读 ICP 参考工况（C90 / v1.3.0）的参数、UDS/UDM 映射与验收口径 → 用 PyFluent 或 Fluent MCP 只读接管，再做“改一项 → 读回 → 短跑 → 导出 → 核对”。

每个 Part 的固定结构：**输入 → 步骤 → 可观察的通过标准 → 常见失败 → 自己改一个参数的练习与预期变化**。

## 已验证 与 未验证（请先看）

本仓库的“已验证”分三种，正文会在每处标注：

| 标记 | 含义 |
|---|---|
| 实机证据 | 来自原项目的源码、Fluent 日志、存盘回读或审计脚本，可追溯到版本/提交 |
| 静态/解析检查 | 脚本、单位换算与解析公式已在 Python 中实际运行；未启动 Fluent |
| 设计值，未实机复验 | 教程里最小算例的网格尺寸与设置是按官方文档和项目经验设计的；作者没有在全新机器上逐屏重跑并保留日志 |

诚实状态：

- **已实际运行**：`scripts/check_repo.py`（全库链接、锚点、禁提交文件与路径检查）、`scripts/units_energy.py --self-test`、`scripts/energy_balance.py`、`scripts/check_udf.py`（两个教学 UDF 的静态检查）、`scripts/make_figures.py`、`scripts/pyfluent_readback_template.py` 的 `py_compile` 语法检查。
- **来自项目实机证据**：故障卡与专题复盘引用的版本、报错关键词、数值与修复结论（见各卡“证据”栏与 [案例证据表](docs/案例证据表-case-evidence.md)）。
- **仅设计、未在 Fluent 里从头跑通**：最小算例从 SpaceClaim 建几何到 Fluent Solver 的逐步操作、教学 UDF 在 Fluent 中的编译与读数。请把它们当“有依据的待验证配方”，首次照做时记录真实输出并提 PR/Issue。
- **ICP 参考工况**：参考工况本身在原项目里跑通过（C90 热态 1.8 g/s、30 kW）；本仓库**不包含**其 Case/Data，也不声称读者能凭本仓库复现原始结果。

## 目录（中文 + 英文命名）

```text
README.md
docs/tutorials/
  从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md   ← 新手唯一主线（Part 1–5）
docs/mistakes/
  00-踩坑全记录-完整总结-ALL-MISTAKES.md             ← 全部踩坑总表
  01–07 专题复盘（问题—原因—解决—验证）
docs/udf/                 UDF 宏、逐函数讲解、编译加载、单位与轴对称
docs/troubleshooting/     故障手册总索引 + 六类证据卡（65 张）
docs/automation/          MCP / PyFluent 配置、操作与核验
docs/案例证据表-case-evidence.md   公开可说的案例证据
docs/参考资料-references.md        精选引用与阅读理由
examples/                 可公开重建的教学算例、UDF、journal、期望输出
scripts/                  检查脚本与图件生成
```

## Agent Skill（已迁出，独立仓库）

- 仓库：**[rose2519/Fluent-ICP-Skills](https://github.com/rose2519/Fluent-ICP-Skills)**
- 首个技能：**[fluent-icp-workbench](https://github.com/rose2519/Fluent-ICP-Skills/tree/main/fluent-icp-workbench)** —— `fluent-icp-*` 技能族通用入口，覆盖只读核验（四功率、质量/能量平衡、出口回流、保护状态）、65 张故障卡症状路由、UDF 静态审查、Fluent MCP/PyFluent 只读读回与教程导航。
- 为什么拆出去：独立仓库更好找，在 GPT/Codex/豆包等客户端里可直接按仓库路径安装，不必先进入教程仓库；后续 `fluent-icp-udf`、`fluent-icp-mcp` 等专项技能都放同一独立库。
- 本仓库不再保留 `skills/` 目录，相关说明以独立仓库 README 为准。

## 许可与边界

- 本仓库新写的脚本与示例代码：MIT；新写的文档：CC BY 4.0。详见 [LICENSE](LICENSE)。
- 不包含旧项目的研究数据、第三方便件或他人材料；哪些内容被排除见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- 问题、勘误、新故障卡请先读 [CONTRIBUTING.md](CONTRIBUTING.md)。