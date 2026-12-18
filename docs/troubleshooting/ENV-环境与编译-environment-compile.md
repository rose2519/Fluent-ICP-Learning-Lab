# 环境与编译（ENV）

<a id="env-01"></a>
### ENV-01 中文注释导致 MSVC 报 C4819 / C2001
- **关键词**：`C4819`、`C2001`、`error C2001: newline in constant`、中文注释、UTF-8 无 BOM、GBK、CP936
- **症状**：源码看起来没问题，Build 时报一堆像语法错误的错，位置在中文注释或中文字符串附近。
- **范围**：Windows 中文系统，MSVC 默认 CP936；Fluent 2024 R2 的 UDF 编译。
- **最快检查**：`python scripts/check_udf.py <你的文件.c>` 看是否含非 ASCII 且无 BOM；或看文件编码。
- **根因（实机）**：MSVC 按 CP936 解析无 BOM 文件，UTF-8 无 BOM 的中文字节被拆错。项目 v0.10→v0.16 反复踩过并最终统一为 UTF-8 with BOM 或 GBK。
- **修复**：① 最省心：源码只写 ASCII（v1.3.0 与本仓库示例都这样）；② 存成 UTF-8 **with BOM**；③ GBK。Python 模板替换时用 GBK 编码或显式写入 BOM；生成脚本加断言防静默替换失败。
- **验证**：Build 后 `.trn` 无 C4819/C2001，函数清单完整。
- **仍未知**：无。

<a id="env-02"></a>
### ENV-02 `fluent.exe` 报 WinError 740（需要提权）
- **关键词**：`WinError 740`、`elevation required`、`RUNASADMIN`、`v242_plain`
- **症状**：脚本或程序调用 `fluent.exe` 直接失败；GUI 手动打开正常。
- **范围**：Windows；本机 Fluent 安装的 `fluent.exe` 带“以管理员身份运行此程序”兼容性标记。
- **最快检查**：右键 `fluent.exe` → 属性 → 兼容性 → 看是否勾选“以管理员身份运行此程序”。
- **根因（实机）**：HKCU 兼容性标记导致非提权进程创建被拒（WinError 740）。用户不允许改注册表。
- **修复**：① 建一个目录联接副本（项目里叫 `v242_plain`）指向安装目录，从副本路径调用；② 同目录复制改名（如 `fluent_wb.exe`）。无效做法：设 `__COMPAT_LAYER` 环境变量、把 exe 单独拷走（找不到安装根）。
- **验证**：非提权 Python 子进程能把 `fluent.exe -version` 拉起并得到版本输出。
- **仍未知**：为什么系统和安装器留下这个标记（未追查）。

<a id="env-03"></a>
### ENV-03 PyFluent 启动连接被拒（`ALLOW_REMOTE_HOST_NOT_PROVIDED`）
- **关键词**：`ALLOW_REMOTE_HOST_NOT_PROVIDED`、`launch_fluent`、`connect_to_fluent`、`allow_remote_host`、`insecure_mode`、`server-info`
- **症状**：`launch_fluent()` 在主机名解析为局域网 IP 的机器上连接失败；给 `launch_fluent` 加 `allow_remote_host` 参数也不接受。
- **范围**：PyFluent 0.42 / Fluent 2024 R2（实机）；新版本是否已修需自行验证。
- **最快检查**：看 `ipconfig` / 主机名解析；看是否报 ALLOW_REMOTE_HOST_NOT_PROVIDED。
- **根因（实机）**：推断为远程连接白名单参数只存在于 `connect_to_fluent`；`launch_fluent` 不暴露该参数。
- **修复（两步法，项目实测）**：用 `subprocess.Popen` 自己起 Fluent（`2ddp -g -driver null -sifile=<tmp>/serverinfo.txt -nm ...`），轮询 `serverinfo.txt` 出现后调用 `pyfluent.connect_to_fluent(server_info_file_name=..., allow_remote_host=True, insecure_mode=True, cleanup_on_exit=True)`。配置模板见 [AUTO-03](AUTO-自动化与Git-mcp-git.md#auto-03)。
- **验证**：`solver.scheme.version` / `solver.get_version()` 或列边界成功。
- **仍未知**：不同操作系统/主机名解析方式下是否同样触发。

<a id="env-04"></a>
### ENV-04 路径问题：中文目录打不开；case 里记录的旧源码路径导致静默回到旧库
- **关键词**：中文路径、`File not found`、`UnicodeDecodeError`、`udf_names.c`、旧绝对路径、自动重编译失败、不回退
- **症状**：A. 含中文的目录 Fluent 打开失败或异常；B. 改好新源码放工作目录，读 case 后跑出来还是旧行为。
- **范围**：Windows；Fluent 2024 R2（实机 v0.15、v1.0）。
- **最快检查**：A. 看完整路径是否含中文/空格；B. 打开 `.trn` 看它实际编译的是哪条路径（可能是别的旧目录）。
- **根因（实机）**：A. 历史中文命名目录 Fluent 打不开，全部改 ASCII 才正常。B. v1.0 实测：case 中记录了旧 UDF 源码的绝对路径，读 case 时 Fluent 按旧路径自动重编译，旧源码是 GBK，scons 生成 `udf_names.c` 时报 `UnicodeDecodeError`，失败后**不回退**，直接载入旧路径 `libudf` 里的旧 DLL。
- **修复**：算例目录与工作目录全 ASCII；换目录部署时把两份 `.c` 放新目录、不复制 `libudf`；读 case 后在本会话重新编译目标源码（或用 GUI UDF 面板 Build），并核对 `.trn` 路径与函数清单。
- **验证**：`.trn` 里编译/加载的路径就是当前目录；函数清单与源码一致。
- **仍未知**：Fluent 保存源码路径的具体字段位置（未逆向）。

<a id="env-05"></a>
### ENV-05 “Build 成功”是假象：真正的 C 错误只在 `.trn` 里
- **关键词**：compiled-functions、编译被接受、`libudf` 旧、无 Visual Studio 提示、函数清单、DLL 大小
- **症状**：Build 命令没有报错退出，但功能没变化；或日志里出现“未检测到 Visual Studio”。
- **范围**：Fluent 2024 R2 实机（B01 编译输出出现过未检测到 Visual Studio 的提示，但实际自动构建并加载成功）。
- **最快检查**：打开最新 `fluent-*.trn` 搜 `Error`、`C2`、`LNK`、`udf_names`、函数名；查 `libudf` 下 DLL 修改时间与大小。
- **根因（实机/经验）**：Fluent 的 TUI `compiled-functions compile` 只表示命令被接受；真正的 C 编译错误写在 transcript。反过来，“未检测到 Visual Studio”也可能只是提示，实际已成功。必须看证据，不能看一句话。
- **修复/验证**：确认 DLL 时间戳是刚才、函数清单逐一出现你要的名字；在函数里留 `Message0("[TAG] loaded")` 并在重开会话里看到。项目经验阈值：DLL 存在且 >150 KB + 函数清单（经验值，不是官方标准）。
- **仍未知**：为什么会出现假的“未检测到 Visual Studio”提示（可能与多版本 VS 注册有关）。

<a id="env-06"></a>
### ENV-06 旧 `libudf` / 旧 DLL 悄悄生效
- **关键词**：`libudf`、旧 DLL、换目录、复制算例、改了没生效
- **症状**：新目录里改了代码，结果与旧版本逐位相同；或读 case 时没编译直接就加载了。
- **范围**：所有 Windows Fluent 算例。
- **最快检查**：看新目录里有没有 `libudf/`；看 `.trn` 是否出现编译过程。
- **根因（实机）**：case 记录了旧库路径；拷贝目录时把 `libudf` 一起拷过来，Fluent 直接用旧库。
- **修复**：新目录只复制 `*.cas.h5`、`*.dat.h5` 与 `.c` 源文件；删掉或从不复制 `libudf`；让 Fluent 在新目录重新编译；项目所有试验都带源码 SHA-256 和库加载日志核对。
- **验证**：见 ENV-05 的验证清单。
- **仍未知**：无。

<a id="env-07"></a>
### ENV-07 Build 失败提示找不到 C 编译器
- **关键词**：MSVC、Visual Studio Build Tools、`nmake`、`cl.exe`、UDF 编译失败
- **症状**：Build 时报找不到编译器/无法定位 Visual Studio。
- **范围**：Windows；Fluent 2024 R2。
- **最快检查**：先看 `.trn` 是“未检测到但有构建日志”还是真的失败；确认真实失败再查 VS Build Tools 的 C++ 桌面生成工具是否安装。
- **根因（混合：项目用过 VS2022；具体缺失场景为通用经验）**：UDF 编译依赖本机 MSVC 工具链；仅装 VS Code 不够。
- **修复（通用）**：安装与 Fluent 版本匹配的 Visual Studio Build Tools（含 MSVC v14x 与 Windows SDK），重开 Fluent；或按 Ansys 文档设置编译器环境。
- **验证**：`.trn` 出现编译成功与函数清单。
- **仍未知**：不同 VS 版本与 Fluent 2024 R2 的兼容矩阵未逐一测。

<a id="env-08"></a>
### ENV-08 请求 100 步只跑了 11 步就 `solution is converged`
- **关键词**：收敛判据、`solution is converged`、自动停机、残差 1e-8、旧 case
- **症状**：长跑脚本请求很多步，很快停止；步数远小于预期。
- **范围**：存档算例自带收敛判据时；实机 v1.0 试跑遇到（请求 100 步只跑 11 步）。
- **最快检查**：Console 是否出现 `solution is converged`；Solution → Monitors → Residual 的 Convergence Criteria 是否勾选。
- **根因（实机）**：case 保存了残差到 1e-8 即停的判据；Fluent 认为已收敛便结束。
- **修复**：固定步数验证时清空/取消收敛判据，或把判据设到极低；所有 UDF 长跑脚本另设自己的步数循环。
- **验证**：实际迭代数等于请求步数（看 `.trn` 与 CSV 行数）。
- **仍未知**：无。

<a id="env-09"></a>
### ENV-09 成对读写、检查点占空间与断点续算
- **关键词**：`cas.h5`、`dat.h5`、成对、autosave、检查点、磁盘、续算
- **症状**：只读了 case 没读 data，场变成默认；或硬盘被检查点塞满；中断后丢失进度。
- **范围**：长跑算例；实机项目经验（500 步一个 ckpt，每组可达数十 MB）。
- **最快检查**：`File → Read → Case & Data` 是否成对；目录里 `*.cas.h5` 与 `*.dat.h5` 数量/时间配对；磁盘剩余。
- **根因（实机经验）**：cas 只存设置与网格，dat 才存场；只有 cas 时会重新初始化；检查点策略与占用需要事先规划。
- **修复**：始终成对复制与保存；长跑用 autosave（`/file/auto-save data-frequency N` + root-name，见 AUTO-06）；结论提取后按需保留最终场与少量关键检查点。
- **验证**：重启读入后 Tmax、UDS/UDM 仍是存盘值（例如 C90 交付场 Tmax ≈ 10,364 K）。
- **仍未知**：无。

<a id="env-10"></a>
### ENV-10 配置文件/输出文件不在你以为的当前目录
- **关键词**：工作目录、cwd、config 文件缺失、回退默认、找不到 CSV
- **症状**：`control_config.txt` 明明写了却没用；或 `c90.csv` 不知道写到了哪里。
- **范围**：Windows；Fluent 的相对路径以进程当前工作目录为准（实机 v0.20 根因）。
- **最快检查**：看 Fluent Launcher 的工作目录；看 `.trn` 起始处与文件写出路径；搜磁盘上的同名文件。
- **根因（实机）**：v0.20 复盘：`control_config.txt` 是跑完才复制到算例目录，运行时 Fluent cwd 里没有该文件，`fopen` 失败后全程使用编译默认值（`I_MAX_A=2000` 而非 30000），造成“电流卡死、温度上不去”。后来把配置固化进源码。
- **修复**：启动前确认 cwd 就是算例目录；配置读取失败应显式打印/中止而非静默回退；对关键参数用日志回读。
- **验证**：日志打印出生效参数值，与配置文件逐项一致。
- **仍未知**：无。

<a id="env-11"></a>
### ENV-11 读 case 报错，先看 `.trn` 尾部
- **关键词**：读 case 失败、transcript、`.trn`、报错不清晰
- **症状**：Fluent 弹窗或 Console 报错一句话，看不出原因。
- **范围**：通用；项目经验“读 cas 报错先看 transcript 尾部，别猜”。
- **最快检查**：打开工作目录最新 `fluent-*.trn` 拉到末尾，搜 `Error`、`failed`、路径。
- **根因（经验）**：GUI 只显示摘要，完整堆栈在 transcript。
- **修复/验证**：按 transcript 定位（常见：路径、UDF 编译失败、版本不兼容）。
- **仍未知**：无。

<a id="env-12"></a>
### ENV-12 `[C90] STOP need 2ddp 2 UDS 23 UDM` / `one compute rank only`
- **关键词**：2ddp、Double Precision、UDS 数量、UDM 数量、单计算进程、compute_node_count
- **症状**：刚读入场、第一步就 STOP。
- **范围**：v1.3.0 主 UDF 的启动自检（实机源码第 150–153 行）。
- **最快检查**：Launcher 是否选了 2D + Double Precision + 1 个 Solver Process；UDF → User-Defined → Memory 里的 UDS/UDM 数量。
- **根因**：UDF 要求 `sizeof(real)==8`、`ND_ND==2`、`n_uds>=2`、`n_udm>=23`、`compute_node_count==1`；配置不满足就主动停，避免读越界内存。
- **修复**：按 C90 README 的启动配置重开；不要用单精度或并行进程去“试试看”。历史 v1.0 也加过类似自检：数量配错时 Fluent 自己不报错，只会读越界内存，几千步后才发现。
- **验证**：Console 出现 `[C90 v1.3] step 1 …` 且 CSV 开始写。
- **仍未知**：无。

<a id="env-13"></a>
### ENV-13 找不到 Fluent 安装 / PyFluent 环境变量
- **关键词**：`PYFLUENT_FLUENT_ROOT`、`AWP_ROOT242`、`AWP_ROOT`、产品未找到、启动失败
- **症状**：PyFluent 或 MCP 启动 Fluent 时报找不到安装。
- **范围**：PyFluent 0.43.x / Fluent 2024 R2（实机配置）。
- **最快检查**：`echo $env:PYFLUENT_FLUENT_ROOT`、`echo $env:AWP_ROOT242`；确认路径下存在 `fluent\ntbin\win64\fluent.exe`。
- **根因（实机）**：MCP/PyFluent 通过环境变量定位 Fluent；路径未设或指向需要提权的那个 `fluent.exe` 会失败（见 ENV-02）。
- **修复**：在启动 MCP 的环境或 PyFluent 进程环境里设 `PYFLUENT_FLUENT_ROOT=<FLUENT_ROOT>\fluent`，`AWP_ROOT242=<ANSYS_ROOT>`；只放占位符模板，不把真实路径提交到仓库。
- **验证**：见 [自动化配置](../automation/02-配置FluentMCP-fluent-mcp-setup.md) 的连通检查。
- **仍未知**：其他版本（2025 R1 等）变量名是否仍为 242 后缀。

<a id="env-14"></a>
### ENV-14 journal 调用按需函数报 `invalid function name`
- **关键词**：`invalid function name`、`icp_hold_current::libudf`、journal、双引号、Scheme 字符串
- **症状**：固定电流/恢复自动的 journal 一执行就报 invalid function name 并退出。
- **范围**：Fluent 2024 R2；实机 C90 B01 存盘后第一次直接调用按需函数缺 Scheme 字符串引号触发。
- **最快检查**：journal 里函数调用是否写成带双引号的符号名。
- **根因（实机）**：`(icp_hold_current::libudf)` 这类按需函数在 journal/Scheme 里需要字符串参数形式，裸符号被当变量名。
- **修复**：用带双引号的 journal（项目 Hold01 重做后正常；`cases/C90/run.py --hold` 内置了正确写法）。
- **验证**：`.trn` 无 invalid function name；`c90.csv` 的 `fixed` 列按 0→1→0 变化。
- **仍未知**：无。

<a id="env-15"></a>
### ENV-15 `[C90] STOP` 之后 Fluent 不会自己停
- **关键词**：`[C90] STOP`、源项归零、继续迭代、保护逻辑
- **症状**：日志打印 `[C90] STOP …`，但 Fluent 还是继续迭代、残差照常出；过了一会儿温度/场全不对。
- **范围**：v1.3.0（实机源码 `fail90` + `frozen90`）。
- **最快检查**：搜 `.trn` 与 Console 的 `[C90] STOP`；看 `c90.csv` 是否停止增长。
- **根因（实机）**：`fail90` 只置 `bad90=1` 并打印；`my_adjust` 之后直接返回，`frozen90` 对所有源项返回 0。源项突然变 0，但 Fluent 求解器不知道要停。
- **修复**：人/脚本监视日志出现 STOP 立即终止 Fluent 并保留现场（项目规则：遇 STOP、输出中断、热场异常立即停算）；重启用干净进程，不在带旧全局状态的会话里切算例。
- **验证**：脚本监控 `[C90] STOP` 关键字并核对进程退出。
- **仍未知**：是否能用 Fluent 自身机制让 UDF 主动终止（未采用，可能引入更大风险）。