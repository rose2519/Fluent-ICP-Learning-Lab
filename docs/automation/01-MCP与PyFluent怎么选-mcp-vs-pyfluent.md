# FluentMCP、PyFluent、Fluent 会话与 Agent 客户端不是一回事

新手最容易把这四个东西混成一个词。先把它们摆到同一张图上：

```text
┌──────────────────────────┐
│  Agent 客户端（Codex、Claude 等）│  会调 MCP 工具 / 跑脚本
└─────────────┬────────────┘
              │ stdio / HTTP（MCP 协议）
┌─────────────▼────────────┐
│  Fluent MCP 服务（ansys-fluent-mcp 0.8.0）│  暴露 session_status / connect / get_state / run_code 等
└─────────────┬────────────┘
              │ 后端就是 PyFluent 的 gRPC 连接
┌─────────────▼────────────┐
│  PyFluent（ansys-fluent-core 0.43.x）│  Python API，可单独用，不经 MCP
└─────────────┬────────────┘
              │ gRPC + server-info
┌─────────────▼────────────┐
│  Fluent 会话（2024 R2，2ddp Solver 或 Meshing）│  真正算、真正存 case/data
└──────────────────────────┘
```

| 名称 | 是什么 | 能做什么 | 不能做什么 / 常见误解 |
|---|---|---|---|
| Fluent 会话 | 一个 Fluent 进程（Solver 或 Meshing；2D 或 3D） | 求解、读/写 case/data、出报告 | 一个会话一个模式；2D/3D 启动时定；Meshing 会话不是 Solver |
| PyFluent | Ansys 官方 Python 包，通过 gRPC 控 Fluent | 启动/连接会话、`solver.settings` 读写、迭代、导出 | 不是求解器本身；API 路径随版本变（AUTO-05） |
| Fluent MCP | 把 PyFluent 的通用能力包成 MCP 工具（0.8.0，stdio） | `session_status`、`connect`、`list_named_objects`、`get_state`、`run_code` 等 | 没有“每个面板一个专用工具”；运行时输出可能混进 stdout（AUTO-08）；版本会变 |
| Agent 客户端 | 你用的 AI 工具（本机例子是 Codex 的 `config.toml`） | 根据系统提示调 MCP 工具或自己写脚本 | 它的“成功”是模型转述，最终以文件/日志为准 |

## 为什么项目中一会儿说 MCP 不可用、一会儿说连上了

- 2026-12 上旬 v1.1 的实机记录：当时本机没有装 FluentMCP，任务书要求的 MCP 核验项全部用 PyFluent 等价实现，报告里如实写了“本机未安装，用 PyFluent 替代”。
- 2026-12-18 C90 记录：Codex 的独立 Ansys Fluent MCP 0.8.0 通过本地 stdio 接入 B01，返回已连接、已初始化、稳态。运行中有一条迭代文本混入 MCP 标准输出，步数以 CSV 和 transcript 为准。

这说明：**“用 MCP 验证”与“用 PyFluent 验证”要分别标清楚**，不能拿 PyFluent 的结果冒充 MCP，也不能拿一次 MCP 成功就说所有接口都齐。

## 实用选择

| 你的目标 | 首选 | 备选 |
|---|---|---|
| 批量启动/续算/读取大场、写自定义循环 | PyFluent 脚本 | MCP `run_code` |
| 让 Agent 现场查“这个会话是什么状态、这个区有什么源项” | MCP `session_status` / `solver_status` / `get_state` | PyFluent 只读脚本（[模板](../../scripts/pyfluent_readback_template.py)） |
| 设 autosave 等 settings API 没覆盖的命令 | TUI journal（AUTO-06） | — |
| 读 case 报错定位 | 直接看 `.trn` | — |

## 最小事实清单（写作时核对）

| 项 | 值 |
|---|---|
| Fluent | 2024 R2；2D 双精度（2ddp）；单计算进程 |
| MCP 包 | `ansys-fluent-mcp` 0.8.0，Apache-2.0，独立 Python 3.13 环境；同环境 `ansys-fluent-core` 0.43.0 |
| 主 Python 环境 | Python 3.10，`ansys-fluent-core` 0.43.1（原项目记录） |
| 启动方式 | `python -m ansys.fluent.mcp --transport stdio` |
| 连接信息 | `server-info` / `serverinfo.txt` 文件或 ip:port —— **不要提交到仓库** |

配置步骤见 [Fluent MCP 安装与配置](02-配置FluentMCP-fluent-mcp-setup.md)，不用 MCP 的脚本方式见 [PyFluent 实战手册](03-PyFluent操作手册-pyfluent-playbook.md)。