# Fluent MCP / PyFluent 连接与只读读回笔记

> 适用基线：Fluent 2024 R2（2ddp）；`ansys-fluent-mcp` 0.8.0（stdio）；`ansys-fluent-core` 0.43.x（项目记录：主环境 0.43.1，MCP 独立环境 0.43.0）。  
> 下面的配置/代码来自项目实测记录与公开教程，但部分接口未在全新会话逐条重跑；以你当前返回值为准，并标清证据通道。

## 目录

1. 四个概念不要混
2. 连接已有会话 vs 启动新会话
3. Fluent MCP 0.8.0 速查
4. PyFluent 只读模板要点
5. 只读读回顺序与证据标记
6. 常见故障速查
7. 安全与仓库卫生

## 1. 四个概念不要混

```text
Agent 客户端 → (MCP stdio) → Fluent MCP 服务（0.8.0）→ PyFluent（gRPC）→ Fluent 会话（Solver/Meshing）
                                      └──────────── 也可以直接从 Python 用 PyFluent 连 Fluent
```

| 名称 | 是什么 | 不能做什么 |
|---|---|---|
| Fluent 会话 | 真正求解的进程（Solver 或 Meshing；2D/3D 启动时定） | 一个会话一个模式；Meshing 会话不是 Solver |
| PyFluent | Ansys 官方 Python 包，经 gRPC 读写/控制 Fluent | 不是求解器；API 路径随版本变 |
| Fluent MCP | 把 PyFluent 通用能力包成 MCP 工具的服务 | 不是许可证；没有“每个面板一个专用工具” |
| Agent 客户端 | 调用 MCP 工具或运行脚本的 AI 工具 | 它的转述不是最终证据，以文件/日志为准 |

“MCP 验证”与“PyFluent 验证”必须分别标注；MCP 未安装时用 PyFluent 等价实现要如实写“用 PyFluent 替代”。

## 2. 连接已有会话 vs 启动新会话

- **接管已运行的 Fluent（默认，首选）**：不要在 Default 之外再起同算例会话；需要该会话的 `server-info` 文件或 ip:port。只控制自己启动的会话，不杀不认识的多余 Fluent 进程（AUTO-04）。
- **MCP**：先 `session_status` 看服务端状态；再用 `connect`（可能启动或连接 PyFluent 会话，取决于服务端参数）；再 `solver_status` 确认是否连到 Solver、维度、是否初始化、是否稳态。
- **PyFluent 直连**：

```python
import pyfluent

solver = pyfluent.connect_to_fluent(
    server_info_file_name="<SERVER_INFO_FILE>",
    allow_remote_host=True,
    insecure_mode=True,
    cleanup_on_exit=False,   # 不要顺手杀掉别人的会话
)
```

- 项目实机踩坑：Windows 下直接 `pyfluent.launch_fluent(...)` 曾报 `ALLOW_REMOTE_HOST_NOT_PROVIDED`（ENV-03）。绕法是“自己用 `fluent.exe 2ddp -g -driver null -sifile=... -nm` 起进程 → 轮询 `server-info` → `connect_to_fluent`”，或改用 MCP `connect`。
- `server-info` / `serverinfo.txt` 是连接凭证：不进仓库、不贴聊天、不写进报告。

## 3. Fluent MCP 0.8.0 速查

默认工具集（0.8.0）：`session_status`、`connect`、`disconnect`、`list_named_objects`、`find_named_object`、`select_named_objects`、`find_api`、`get_state`、`get_targeted_context`、`get_help`、`solver_status`、`run_code`、`validate_code`、`screenshot`、`summarize_setup`、`simulation_report`。

| 步骤 | 工具 | 期望 | 不对时先看 |
|---|---|---|---|
| 1 | `session_status` | 返回服务端状态；未连接时说清楚未连接 | MCP 进程是否起来、stdio 是否被日志污染 |
| 2 | `connect` | 连接/启动 PyFluent 会话成功 | ENV-13（Fluent 路径）、ENV-02（提权 740）、ENV-03（远程连接参数） |
| 3 | `solver_status` | 返回维度/模式/是否初始化/是否稳态 | 是否连到 Meshing；2D/3D 是否选错 |
| 4 | `list_named_objects` | 能列出边界/区域名 | 是否还没读 case |
| 5 | `get_state([...])` | 返回设置子树 | 路径层级/大小写不对（AUTO-05） |
| 6 | `run_code("print(solver.dimension)")` 之类只读代码 | 返回结果 | `run_code` 走 PyFluent，语法要符合当前版本 |

- 不知道 API 路径先用 `find_api` / `get_help` / `get_targeted_context` / `summarize_setup` / `simulation_report`。
- `run_code` 只读优先；不要写设置、不要调用 `solver.exit()`，除非用户明确要求接管。
- 输出可能混入迭代文本（AUTO-08）→ 以 `.trn` 与 CSV 为准；客户端工具名可能与 0.8.0 清单略不同（AUTO-01），以实际返回为准。
- 缺接口（如报告定义/autosave）→ 用 `get_state`/`run_code` 读 `solution.report_definitions`、`monitor.report_files`（AUTO-05）；autosave 用 TUI journal（AUTO-06，2024 R2 注意 `/file/auto-save data-frequency`，`auto-save-data-frequency` 无效）；仍不行用 GUI，并标 `[MCP 缺口]` + `[PyFluent]`/`[GUI/journal]`。

MCP 客户端配置形状（占位符；放在客户端用户配置里，**不要放进仓库**）：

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

## 4. PyFluent 只读模板要点

1. `print(solver.dimension)` 确认 2/3；`solver.get_state()` 看会话级状态（是否初始化等，随版本变化）。
2. `bc = solver.settings.setup.boundary_conditions`、`cz = solver.settings.setup.cell_zone_conditions`；用 `get_state()` / `get_object_names()` 看结构，不硬猜属性路径。
3. `rd = solver.settings.solution.report_definitions`（Report Definition 在这里）；`mon = solver.settings.solution.monitor`，`mon.report_files`（Report File 在这里）；`calculation_activity` 下没有 autosave。
4. 顶层 `file` 在 0.43.x 已 deprecated；`scheme_eval` deprecated，改用 `session.scheme`。
5. 读报告/导出优先读已存在的 Report File 或用 File → Export 的对等 API；**不要用 MCP/PyFluent 返回文本当唯一证据**。
6. 写操作（改一项 → 读回 → 短跑 → 导出 → 核对）：只在副本上；改完立即 `get_state()` 读回；先短跑 20–100 步并检查 I/P7/P20/Tmax/源项；写 case/data 后重新读回验证。
7. 重定向启动输出时用真实文件（`subprocess.Popen(..., stdout=logfile)`）或 `os.dup2`；**不要把 `sys.stdout` 换成自定义对象**，会卡死（AUTO-07）。
8. `get_state`/`child_names` 等属性名随 0.43.x 小版本可能变化（如 `residual` 位置）；先用 `get_state()` 查看树再选路径。`get_active_child_names()` 是方法，`child_names` 是属性。

只读流程示例（伪代码，属性名以现场为准）：

```python
print(solver.dimension)
print(solver.get_state())
print(list(solver.settings.setup.boundary_conditions.keys()))
print(solver.settings.setup.cell_zone_conditions.get_state())
print(solver.settings.solution.report_definitions.get_object_names())
print(solver.settings.solution.monitor.report_files.get_object_names())
```

## 5. 只读读回顺序与证据标记

1. 会话身份：Fluent 版本、2D/3D、2ddp、Solver/Meshing、稳态/瞬态、是否初始化、工作目录；标 `[MCP]` 或 `[PyFluent]`。
2. 设置读回：Cell Zone Conditions 与源项、UDS 数量与输运开关、UDM 数量、Function Hooks、边界（入口质量流量回读、出口压力/回流温度）、材料、求解设置、报告定义。
3. 产物核对：`.trn` 函数清单与报错、`c90.csv` 新行、存盘 case/data 的迭代号；标 `[CSV]`/`[GUI/journal]`。
4. 结论按 `power-audit-checklist.md` 的四功率、质量/能量平衡、回流、保护逐项判定。

## 6. 常见故障速查

| 现象 | 处理 |
|---|---|
| `ALLOW_REMOTE_HOST_NOT_PROVIDED` / 连接被拒 | ENV-03：`allow_remote_host=True, insecure_mode=True` 两步法或改启动方式 |
| `WinError 740`（非提权调用 fluent.exe） | ENV-02；按本机情况处理提权，不要绕过系统约束 |
| 找不到 Fluent / `PYFLUENT_FLUENT_ROOT` 无效 | ENV-13：核对安装根与 `fluent.exe` 路径；配置只用占位符 |
| 找不到 `report_definitions` / `report_files` | AUTO-05：确认路径在 `solution.report_definitions` / `solution.monitor.report_files` |
| TUI autosave 报 invalid command | AUTO-06：2024 R2 用 `/file/auto-save data-frequency` 等正确命令 |
| 重定向 PyFluent 输出卡死 | AUTO-07：用真实文件描述符，不替换 `sys.stdout` |
| MCP 输出混入迭代文本，步数对不上 | AUTO-08：以 `.trn` 和 CSV 为准 |
| MCP 工具清单/版本对不上 | AUTO-01：记录实际工具；缺接口走 PyFluent/journal/GUI 并标缺口 |
| 多个 Fluent 并行，不敢乱关 | AUTO-04：只控制自己启动的会话；不要 kill 别人的进程 |
| `session_status` 正常但 `connect` 失败 | 看 MCP 日志（`FLUIDS_MCP_LOG_LEVEL=INFO`）、`fluent-*.trn`、是否已有会话占用；命令行单独用 PyFluent 连一次 |

## 7. 安全与仓库卫生

- 不提交：含真实用户名的 `config.toml`、`server-info`/`serverinfo.txt`、令牌、`.lic`、环境变量导出文件、本机绝对路径。
- 不把 `libudf/`、`.trn`、`.cas/.dat` 纳入 Git；提交前用 `scripts/check_repo.py` 一类脚本检查链接、敏感路径与禁提交文件。
- 证据标记：`[MCP]` / `[PyFluent]` / `[GUI/journal]` / `[CSV]` / `[static]` / `[未验证]`；报告里写清读取时间点或迭代步。

在线详细文档：https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/02-fluent-mcp-setup.md 、https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/03-pyfluent-playbook.md 、https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/automation/04-verify-with-mcp.md 。