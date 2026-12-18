# 自动化、环境与文件管理踩坑（PyFluent / MCP / Fluent Launcher）

> 适用：Windows + Fluent 2024 R2 + PyFluent 0.42/0.43 + Fluent MCP 0.8.0。  
> 相关：[我犯过的错·总表](00-我犯过的错-完整总结-ALL-MISTAKES.md)、[配置 Fluent MCP](../automation/02-配置FluentMCP-fluent-mcp-setup.md)、[PyFluent 操作手册](../automation/03-PyFluent操作手册-pyfluent-playbook.md)、故障卡 ENV、AUTO 系列。

## 1. Fluent.exe 的 RUNASADMIN 标记 → WinError 740

**现象**：非提权启动 Fluent（尤其 PyFluent 子进程）报 `WinError 740`（需要提升权限）。  
**原因**：HKCU 兼容性标记里有 `~ RUNASADMIN`，而用户不允许改注册表。  
**实测绕过**：
- 目录联接 `v242_plain` → `v242`，用 `v242_plain\fluent\ntbin\win64\fluent.exe`（PyFluent 注入实测有效）。
- 或同目录改名副本 `fluent_wb.exe`。
- **无效**：`__COMPAT_LAYER` 环境变量；把 exe 单独拷走（找不到安装根，秒退）。

## 2. 中文路径

Fluent 对含中文的目录路径打开失败/异常；算例目录**一律全英文**。Agent 建的中文名目录曾导致“打不开”，全部改回英文。注意：本学习仓库的文档文件名可以用中文，但算例/工作目录不要用中文。

## 3. PyFluent 启动连接（0.42 / 2024 R2 的最大坑）

**现象**：`launch_fluent()` 连接被拒，报 `ALLOW_REMOTE_HOST_NOT_PROVIDED`；`launch_fluent` 不接受 `allow_remote_host` 参数（那是 `connect_to_fluent` 的）。  
**已验证解法（两步法）**：

```python
proc = subprocess.Popen([
    r"<ANSYS_ROOT>\v242_plain\fluent\ntbin\win64\fluent.exe",
    "2ddp", "-g", "-driver", "null",
    "-sifile=<tmp>/serverinfo.txt", "-nm",
    "-command=(set-session-idle-timeout 3)"],
    cwd=workdir, env=env)
# 轮询等待 serverinfo.txt 出现（约 10–20 s）
solver = pyfluent.connect_to_fluent(
    server_info_file_name=sifile,
    allow_remote_host=True,   # 必须
    insecure_mode=True,       # 免 TLS 证书，必须
    cleanup_on_exit=True)
```

**stdout 重定向**：不能用自定义对象替换 `sys.stdout`（gRPC 拿不到真实 fd，会卡在 launch）；用 fd 级 `os.dup2(file.fileno(), 1/2)`。

## 4. settings API 地图（0.42 实测，位置容易找错）

```text
solver.settings
├── file                        # 顶层访问已 deprecated
├── setup.cell_zone_conditions
└── solution
    ├── report_definitions      # report definitions 在 solution 下
    │   └── volume / flux / expression ...
    ├── monitor
    │   ├── residual
    │   ├── report_files        # 输出文件在 monitor 下，不在 report_definitions！
    │   └── report_plots
    └── calculation_activity    # 这里没有 autosave
```

- `child_names` 是**属性**（list），不是方法。
- 命名容器**赋值创建**：`mon.report_files["name"] = {...}`。
- 读已有对象用 `get_state()`；列全部对象名用 `get_object_names()`；cas 里已有 report definitions 时先盘点，别重建。

## 5. TUI 与版本差异

- autosave 的 settings API 在 0.42 缺失 → 用 TUI：`/file/auto-save data-frequency 1000` + `/file/auto-save root-name ...`；**不是** `auto-save-data-frequency`（2024 R2 报 invalid command）。
- TUI 命令一次给全参数，否则非交互模式会卡在提示符。
- `scheme_eval` 已 deprecated（仍能用），优先 `session.scheme`。
- 会话/迭代限制：PyFluent `iterate` 单会话约 1000 步后可能 inactive，需要重启或分批；别把“脚本返回了”当作“跑满了”。

## 6. 写入成功 ≠ 保存成功 ≠ 重开还在

监控注入流程：先 `get_state()` 盘点 → 赋值创建 report file → TUI 设 autosave → `write_case` + `write_data` → **重新读 cas 验证持久化**。项目用过 `verify_final.py` 做这一步。只看到 API 返回 ok 就交付，后面重开可能丢设置。

## 7. Fluent MCP 的几个现实限制

- 2D 存盘场读取曾报 `File has wrong dimensions (2)`；MCP 读不了时降级 PyFluent 2ddp 只读会话读 checkpoint。
- 清理已终止会话后，MCP 可能进入 retired-solver 不可恢复态，工具报 `Not connected`；此时用 `connect_to_fluent(cleanup_on_exit=False)` 连**同一个** Fluent 会话读取/回读，不要另起第二个 Fluent。
- 运行中有一次迭代输出混入 MCP 标准输出，步数以 CSV / transcript 为准。
- 单进程/单会话纪律：启动任何新 Fluent 前查 `tasklist`，绝不抢正在跑的实验；看护/队列保证同一时刻只有一个 runner / 一个 Fluent。
- 按需函数缺 Scheme 字符串引号会报 invalid function name 后退出；用带引号的 journal 重做并检查 `fixed` 列。

## 8. 文件、checkpoint 与“到底跑了哪份”

- `cas.h5 + dat.h5` 成对读写；每 500 步 ckpt 极占空间（每组 50M+），**结论提取后只留 final**，别把大场提交 Git。
- 长跑必配 autosave（`data-frequency 1000` + root-name），中断不丢进度；但 autosave 与结束步数要记清，别把中间检查点当稳态。
- 读 case 报错先看 transcript（`.trn`）尾部，别猜。
- 独立试验用**独立 ASCII 目录**；禁止覆盖同名目录；新脚本核对父包哈希、复制两份 C 和 cas/dat、**不复制 libudf**；每组保存 `run_manifest.json`、两份 C 的 SHA-256、设置快照和父场哈希。
- 失败/被 STOP 的组保留 `stopped.cas/dat` 和实际完成步数；不要为了目录整洁删现场。
- 旧驱动脚本可能清理同名目录；含语法错误的辅助脚本（如历史上的 `patch_runner.py`、`extend_thermo.py`）禁止用于续跑。只运行已验证入口。
- 源码/配置/结果三者对齐：日志记录 UDF MD5、case/data MD5、iter 偏移；否则“电流 381 A vs 303 A”这种分支差异会被误判为算错。
- 截图/报告里写清数据来源：本项目仿真 / 论文计算 / 实验测量；来源图例不清会被要求返工。

## 9. 协作与 Git 纪律（来自项目规则）

- 接手先读 `MANIFEST.md`、`decision_shturl`、`literature_table.csv`、README，对齐版本/改动/结论。
- 修改仿真算例、UDF、PPT 前**必须备份并写决策日志**；共享目录只读，不清理他人未提交改动。
- 两个 Agent 分工互通，不重复做相同消融实验；知网检索避免并发风控。
- 提交时只暂存明确文件，审查 diff；不提交原始大文件、私有物性表、绝对路径、凭据。

**一句话**：自动化脚本最容易骗人的地方是“命令返回成功”；真正的验收是读回、重开、时间戳、哈希和日志对得上。