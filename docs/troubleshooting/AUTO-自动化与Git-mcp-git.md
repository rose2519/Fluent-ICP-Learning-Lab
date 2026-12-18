# MCP、自动化与 Git（AUTO）

<a id="auto-01"></a>
### AUTO-01 Fluent MCP 是什么、版本与接口缺口
- **关键词**：`ansys-fluent-mcp`、0.8.0、stdio、工具列表、`run_code`、`get_state`、`solver_status`、FluentMCP 未安装
- **症状**：文档里一会儿说 FluentMCP 未安装、一会儿说连上了；不知道 MCP 能读什么、不能做什么。
- **范围（实机核对）**：本项目写作时本机安装 `ansys-fluent-mcp 0.8.0`（Python 3.13 独立环境，Apache-2.0 头，`python -m ansys.fluent.mcp --transport stdio`），同环境 `ansys-fluent-core 0.43.0`；主 Python 环境 PyFluent 0.43.1。原报告记录：2026-12 上旬的 v1.1 认为“FluentMCP 未安装”，全部用 PyFluent 等价实现；之后 Codex 通过本地 stdio 接入 0.8.0，对 B01 返回已连接、已初始化、稳态。
- **它有什么**：源码静态列出默认工具 `session_status`、`connect`、`disconnect`、`list_named_objects`、`find_named_object`、`select_named_objects`、`find_api`、`get_state`、`get_targeted_context`、`get_help`、`solver_status`、`run_code`、`validate_code`、`screenshot`、`summarize_setup`、`simulation_report`。后端就是 PyFluent：`run_code` 实际在 PyFluent 会话里执行 Python。
- **缺口**：没有“每个面板一个专用工具”的大而全接口；查某个具体设置靠 `get_state` / `list_named_objects` / `find_api` / `run_code`。查不到时用 PyFluent、TUI journal 或 GUI 替代，并在报告里写明“这是 PyFluent/journal 验证，不是 MCP 验证”。
- **修复/用法**：见 [MCP 配置](../automation/02-配置FluentMCP-fluent-mcp-setup.md)；先 `session_status` → `connect` → `solver_status` → `list_named_objects` → `get_state`。
- **仍未知**：不同 MCP 客户端对工具名/参数的包装可能不同；0.8.0 之后版本的工具面会变。

<a id="auto-02"></a>
### AUTO-02 启动新 Fluent 还是连接已有会话；2D/3D、Meshing/Solver
- **关键词**：`connect()`、attach、`connect(ip, port)`、launch、Meshing 模式、Solver 模式、2ddp、3ddp
- **症状**：以为在操作某个算例，实际开了新空会话；或连到了 Meshing 模式/3D 会话。
- **范围**：MCP 0.8.0 / PyFluent 0.43.x / Fluent 2024 R2。
- **最快检查**：`session_status`、`solver_status`；看会话的工作目录、读入的 case 名、维度（2D/3D）；必要时用 run_code 查 `solver.dimension` 或读回的网格信息。
- **根因**：Fluent 的 Meshing 与 Solver 是不同产品/模式；2D/3D 在启动时决定；“连上了一个 Fluent”不等于“连到了你以为的那个算例”。
- **修复**：要接管正在跑的会话，用已有 `server-info` 文件/端口连接，不要新起；要新起就在全新 ASCII 目录按 `2ddp -g -driver null -sifile=... -nm` 方式启动（见 [PyFluent 指南](../automation/03-PyFluent操作手册-pyfluent-playbook.md) 与 ENV-03）；一个算例只用一个计算进程。
- **验证**：读回的 case 名/目录/维度/单元数与目标完全一致。
- **仍未知**：MCP `connect` 在你们客户端里是 launch 还是 attach，取决于其参数与后端，首次使用请用 `session_status` 读回确认。

<a id="auto-03"></a>
### AUTO-03 MCP 配置模板、占位符与不能提交的文件
- **关键词**：`config.toml`、`mcp_servers`、`AWP_ROOT242`、`PYFLUENT_FLUENT_ROOT`、`serverinfo`、`server-info`、API key
- **症状**：照搬别人配置路径全错；或把含本机用户名/许可证信息的配置提交到了仓库。
- **范围（实机形状）**：Codex 的 `config.toml` 里有 `[mcp_servers.ansys-fluent]`，`command = "<MCP_PYTHON>"`，`args = ["-I","-B","-X","utf8","-m","ansys.fluent.mcp","--transport","stdio"]`，`env` 里设 `AWP_ROOT`、`AWP_ROOT242`、`PYFLUENT_FLUENT_ROOT`、`FLUIDS_MCP_HOST_CONTRACT=1`、`FLUIDS_MCP_LOG_LEVEL=INFO`、`FASTMCP_*`。模板见 [docs/automation/02-配置FluentMCP-fluent-mcp-setup.md](../automation/02-配置FluentMCP-fluent-mcp-setup.md)。
- **根因（经验）**：配置含本机绝对路径与私密环境；`server-info`/`serverinfo` 文件含会话连接信息，等于临时凭证。
- **修复**：仓库里只用 `<PLACEHOLDER>`；真实配置放用户目录不入库；`.gitignore` 排除 `server-info*`、`serverinfo*`、`*.lic`、`*.key`、`.env*`。
- **验证**：`python scripts/check_repo.py` 扫描无绝对路径/敏感文件名。
- **仍未知**：无。

<a id="auto-04"></a>
### AUTO-04 多个 Fluent 同时在跑：只控自己的进程
- **关键词**：tasklist、多开、资源争抢、supervisor、结束进程、单计算进程
- **症状**：Agent 想“清理一下”把别人正在跑的 Fluent 杀了；或自己连到了别人的会话。
- **范围**：项目纪律（实机多次强调）；Chamber15 曾并行跑多组独立试验（每组单计算进程）。
- **最快检查**：启动前列出 Fluent 进程、命令行与工作目录；确认端口/server-info 对应哪个进程。
- **根因**：同机多实验共存；一个算例一个目录；Fluent 会话间状态互不共享。
- **修复**：只启动、连接、停止自己创建的会话；等待资源释放（supervisor 轮询 tasklist）；新算例新目录独立进程。
- **验证**：进程清单与你的试验目录一一对应。
- **仍未知**：无。

<a id="auto-05"></a>
### AUTO-05 PyFluent settings API 位置找错
- **关键词**：`settings`、`report_definitions`、`monitor.report_files`、`child_names`、`get_state`、`get_object_names`、`deprecated`、assignment creates
- **症状**：在 `report_definitions` 下找不到 report file；或把 `child_names` 当方法调用；或顶层 `file` 访问报 deprecated。
- **范围**：实机 PyFluent 0.42/0.43（Fluent 2024 R2）实测地图：
  ```text
  solver.settings
  ├── file                      # 顶层访问已 deprecated
  ├── setup.cell_zone_conditions
  ├── solution
  │   ├── report_definitions    # 报告定义在 solution 下（volume/flux/expression…）
  │   ├── monitor
  │   │   ├── residual
  │   │   ├── report_files      # 报告文件在 monitor 下！
  │   │   └── report_plots
  │   ├── calculation_activity  # 没有 autosave
  │   └── run_calculation
  ```
- **最快检查**：`get_state()` 看结构；`get_object_names()` 列已有对象名；`child_names` 是属性（list）不是方法。
- **根因**：路径层级与直觉不同；命名容器赋值即创建（`mon.report_files["name"] = {...}`）。
- **修复**：先盘点已有定义（C90 case 里预置了 10 个 volume defs）再建，不要重建覆盖；写后**重新读 case 验证持久化**（写入成功 ≠ 保存成功 ≠ 重开还在）。
- **验证**：`verify_final.py` 式读回。
- **仍未知**：更高版本路径可能变；缺的功能用 TUI 补（AUTO-06）。

<a id="auto-06"></a>
### AUTO-06 TUI 命令随版本变化（autosave 报 invalid command）
- **关键词**：`/file/auto-save data-frequency`、`auto-save-data-frequency`、invalid command、TUI、`scheme_eval`、`session.scheme`
- **症状**：用旧教程的连字符命令设自动保存失败；或 TUI 非交互模式卡在提示输入参数。
- **范围**：实机 PyFluent 0.42 + Fluent 2024 R2：settings API 没有 autosave；用 TUI `/file/auto-save data-frequency 1000` + `/file/auto-save root-name ...`，而 `auto-save-data-frequency` 在 2024 R2 报 invalid command。
- **最快检查**：看 `.trn` 里命令是否被接受；先交互式敲 `?`/帮助确认参数名。
- **根因**：TUI 语法随版本变，settings API 不覆盖所有命令。
- **修复**：TUI 一次给全参数；`scheme_eval` 已 deprecated，改用 `session.scheme`（仍可用但别写新代码）。
- **验证**：读回 `auto-save` 设置；运行后检查目录里确实按频率产生检查点。
- **仍未知**：新版本推荐 API 未测。

<a id="auto-07"></a>
### AUTO-07 重定向 PyFluent 启动输出导致卡死
- **关键词**：`sys.stdout`、`launch_fluent`、gRPC、卡在 launch、`os.dup2`、文件描述符
- **症状**：把 `sys.stdout` 替换成自定义对象后 `launch_fluent` 卡死。
- **范围**：实机 PyFluent 0.42（`PITFALLS.md` III.2）。
- **最快检查**：是否在启动前改了 `sys.stdout/stderr` 为 Python 对象。
- **根因**：gRPC 子进程需要真实文件描述符；自定义对象拿不到 fd。
- **修复**：用 fd 级重定向 `os.dup2(log.fileno(), 1)` / `2`；启动完成后再恢复。
- **验证**：启动日志写入文件且不卡。
- **仍未知**：Windows 控制台编码问题（建议 UTF-8）。
- **相关**：用 MCP 启动时由 MCP 管生命周期，不要自己再包一层。

<a id="auto-08"></a>
### AUTO-08 MCP 输出里混入迭代文本，步数对不上
- **关键词**：stdout 污染、MCP 标准输出、迭代输出、步数、CSV、transcript
- **症状**：MCP 返回内容里夹杂 Fluent 迭代文本；工具说步数 X，CSV/日志是 Y。
- **范围**：实机 C90 B01：运行中有一条迭代输出混入 MCP 标准输出；咨询结论是以 CSV 和 Fluent `.trn` 为准。
- **最快检查**：对比 `c90.csv` 的 `iter/step`、`.trn` 的迭代输出、MCP 返回。
- **根因**：Fluent/PyFluent 的打印与 MCP stdio 通道共用输出。
- **修复/验证**：验收一律用落盘 CSV 与 transcript；MCP 只用于实时查询/交互；需要干净判定时别依赖 MCP 返回的文本步数。
- **仍未知**：0.8.0 是否完全修复；仍建议以文件为准。

<a id="auto-09"></a>
### AUTO-09 Git 与发布：不要把旧历史、大文件和隐私推上去
- **关键词**：`git add .`、旧 `.git`、大文件、`libudf`、绝对路径、许可证、待推历史审查、强制推送、旧标签
- **症状**：新仓库体积巨大；或提交历史里有本机路径/私有数据；或误把旧仓库历史合并。
- **范围**：实机项目规则与本仓库首发流程。
- **最快检查**：`git log --stat`、`git rev-list --objects --all`、`python scripts/check_repo.py`、GitHub 端文件树回读。
- **根因（经验）**：从历史工作目录直接 `git add .` 会把被忽略的二进制、日志、第三方代码带进来；把旧 `.git` 或全部历史推过去会泄露旧提交。
- **修复**：在**独立新目录** `git init`；只提交筛选后的文件；`.gitignore` 排除 `*.h5`、`*.msh`、`libudf/`、`*.dll`、`*.trn`、`server-info*` 等；新仓库历史从零开始；稳定版再打附注标签；旧仓库标签不改。发布前把拟发布清单、排除清单、许可给作者确认后才远程建库/push；push 后回读远程 README、文件树与提交号。
- **验证**：`git ls-files` 清单人工过一遍；`check_repo.py` 通过；远端回读一致。
- **仍未知**：无。

<a id="auto-10"></a>
### AUTO-10 Agent 接管一个算例的最小流程（只读 → 读回 → 短跑 → 导出 → 核对）
- **关键词**：接管、只读、工作副本、短跑、导出 CSV、证据标签、FluentMCP vs PyFluent
- **症状**：Agent 一上来就改参数/长跑，出事才发现初场不对或源项为 0。
- **范围**：本仓库教程Part 5、原项目交接文档与 Chamber15 实践（每组独立目录、5000 步、配对审计）。
- **最快检查**：按下面清单逐条打勾，缺哪条补哪条。
- **流程**：
  1. 认会话：`session_status` / `solver_status`，确认 2D/3D、Solver/Meshing、工作目录、已加载 case。
  2. 只读盘点：单元区、源项、UDS/UDM 数量、钩子、材料、边界、报告定义、残差、迭代数；与 README 表核对。
  3. 读初场：Tmax、I、UDM20 积分、入口质量流量回读；交付场应与记录一致（如 C90 Tmax≈10,364 K）。
  4. 复制到新目录做副本；改**一个**参数；立刻读回新值。
  5. 短跑 20–100 步 → 导出 CSV → 查 P7、P20、Tmax、入口流量、保护关键字、步数。
  6. 源项未归零且无 STOP → 才进入长跑；固定电流 400 步 + 恢复做闭环诊断。
  7. 报告里标清每条证据来自 MCP、PyFluent 还是 journal/GUI。
- **验证**：短跑 CSV 与 `.trn` 一致；源项积分等于目标；没有 `[C90] STOP`。
- **仍未知**：无。