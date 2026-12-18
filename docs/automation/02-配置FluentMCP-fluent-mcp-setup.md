# Fluent MCP 安装、配置与连通检查（2024 R2，Windows）

> 本文所述配置形状来自本机实测的 MCP 0.8.0 stdio 接入；路径全部用占位符。你实际安装的插件/客户端可能略有差异，以 `session_status` 等工具的返回为准。

## 1. 它是什么

`ansys-fluent-mcp` 是一个通过 MCP 协议暴露 Fluent 会话能力的服务：后端用 PyFluent 连接 Fluent Solver；它提供会话状态、对象枚举、设置读取、执行代码、截图、摘要等工具（见 [AUTO-01](../troubleshooting/AUTO-自动化与Git-mcp-git.md#auto-01)）。MCP 服务本身**不是** Fluent 许可证或求解器。

## 2. 安装与确认版本

在你自己选定的独立 Python 环境里安装（示例命令，版本以官方发布为准）：

```powershell
python -m venv <MCP_VENV>
& <MCP_VENV>\Scripts\python.exe -m pip install --upgrade pip
& <MCP_VENV>\Scripts\python.exe -m pip install "ansys-fluent-mcp==0.8.0"
```

确认：

```powershell
& <MCP_VENV>\Scripts\python.exe -I -c "import importlib.metadata as d; print(d.version('ansys-fluent-mcp'), d.version('ansys-fluent-core'))"
& <MCP_VENV>\Scripts\python.exe -I -c "import ansys.fluent.mcp, os; print(os.path.dirname(ansys.fluent.mcp.__file__))"
```

写作时本机读到的结果是 `0.8.0 0.43.0`，模块位于该环境的 `site-packages\ansys\fluent\mcp`。**不要把第三方仓库里来历不明的安装脚本直接在你的工作机上执行。**

## 3. 配置模板（Codex `config.toml` 形状）

放在用户目录的客户端配置文件里（不要放进任何项目仓库）：

```toml
[mcp_servers.ansys-fluent]
command = "<MCP_VENV>\\Scripts\\python.exe"
args = ["-I", "-B", "-X", "utf8", "-m", "ansys.fluent.mcp", "--transport", "stdio"]

[mcp_servers.ansys-fluent.env]
AWP_ROOT = "<ANSYS_ROOT>"
AWP_ROOT242 = "<ANSYS_ROOT>"
PYFLUENT_FLUENT_ROOT = "<FLUENT_ROOT>"
FASTMCP_CHECK_FOR_UPDATES = "off"
FASTMCP_SHOW_SERVER_BANNER = "false"
FLUIDS_MCP_HOST_CONTRACT = "1"
FLUIDS_MCP_LOG_LEVEL = "INFO"
```

| 占位符 | 含义 | 本机检查 |
|---|---|---|
| `<MCP_VENV>` | 装 `ansys-fluent-mcp` 的 Python 环境 | 上面第 2 节的命令能打印版本 |
| `<ANSYS_ROOT>` | Ansys 安装根（含 `v242` 的目录） | 目录存在 |
| `<FLUENT_ROOT>` | Fluent 子目录（其下应有 `ntbin\win64\fluent.exe`） | `Test-Path` |

其他客户端（Claude Desktop、其他 Agent 框架）只是把同样的 command/args/env 换成本客户端的 MCP 配置格式。

**绝对不要提交**：含真实用户名的 `config.toml`、`server-info` / `serverinfo.txt`、任何令牌、`.lic`、环境变量导出文件。`.gitignore` 已排除常见名字，但仍要自己检查。

## 4. 连通检查清单

在 Agent 客户端里（或 MCP Inspector 等工具里）按顺序调用：

| 步骤 | 工具 | 期望 | 不对时先看 |
|---|---|---|---|
| 1 | `session_status` | 返回服务端状态；未连接会话时说清楚未连接 | MCP 进程是否起来；stdio 是否被日志污染 |
| 2 | `connect` | 启动或连接 PyFluent 会话成功 | `PYFLUENT_FLUENT_ROOT`（ENV-13）、提权问题（ENV-02）、ENV-03 的远程连接参数 |
| 3 | `solver_status` | 返回维度/模式/是否初始化/是否稳态 | 是否连到了 Meshing；2D/3D 是否选错 |
| 4 | `list_named_objects` / `get_object_names("setup.boundary_conditions")` | 能列出边界名 | 是否还没读 case |
| 5 | `get_state(["setup.cell_zone_conditions"])` 或类似路径 | 返回单元区与源项 | 路径是否大小写/层级不对（AUTO-05） |
| 6 | `run_code("print(solver.dimension)")` 之类只读代码 | 返回会话变量结果 | `run_code` 走 PyFluent，语法要符合当前 PyFluent 版本 |

如果 `session_status` 能过但 `connect` 失败：

- 看 MCP 服务日志（`FLUIDS_MCP_LOG_LEVEL=INFO` 时更详细）；
- 看 Fluent 的 `fluent-*.trn`；
- 检查是否已有正在跑的 Fluent 被占用（AUTO-04）——不要杀掉别人的进程；
- 命令行先单独用 PyFluent 连一次（见下一篇），确认环境本身没问题。

## 5. 工具速查（0.8.0 默认集）

`session_status`、`connect`、`disconnect`、`list_named_objects`、`find_named_object`、`select_named_objects`、`find_api`、`get_state`、`get_targeted_context`、`get_help`、`solver_status`、`run_code`、`validate_code`、`screenshot`、`summarize_setup`、`simulation_report`。

典型用法：

- 不知道路径怎么写：`find_api` / `get_help` / `get_targeted_context`。
- 查当前值：`get_state([...])`。
- 查不到的功能：`run_code(...)` 用 PyFluent 等价 API；仍不行就回退到 TUI journal / GUI，并在记录里标“MCP 缺口”。

## 6. 常见排错

| 现象 | 原因/处理 |
|---|---|
| 客户端列不出工具 | MCP 进程没起来或命令路径错；先手动执行 `python -m ansys.fluent.mcp --transport stdio` 看是否立即退出并报错 |
| 工具返回里混着迭代文本 | AUTO-08：以 CSV 与 `.trn` 为准 |
| “连接被拒 / ALLOW_REMOTE_HOST_NOT_PROVIDED” | ENV-03：用 `connect_to_fluent(... allow_remote_host=True, insecure_mode=True)` 两步法或改启动方式 |
| 想看某个报告定义的值但 MCP 没有专用工具 | `get_state` / `run_code` 读 `solution.report_definitions`、`monitor.report_files`（AUTO-05） |

下一篇：[PyFluent 实战手册（不用 MCP 也能做完同样的事）](03-PyFluent操作手册-pyfluent-playbook.md)