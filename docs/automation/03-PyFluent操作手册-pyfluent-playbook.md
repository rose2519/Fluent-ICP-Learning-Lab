# PyFluent 实战手册（不用 MCP 也能做完同样的事）

> 版本：PyFluent `ansys-fluent-core` 0.43.x，Fluent 2024 R2，Windows。下面示例的写法来自项目实机脚本与 [PITFALLS 记录](../troubleshooting/INDEX-故障手册总索引.md)，但**本仓库没有在全新会话里逐条重跑**；`scripts/pyfluent_readback_template.py` 只做了语法检查。首次使用请先只读、再修改。

## 1. 两种会话关系

| 场景 | 用哪个 | 说明 |
|---|---|---|
| 让 PyFluent 启动一个全新的 Fluent | `pyfluent.launch_fluent(...)`；若遇到 ENV-03，用下面的“自起进程 + connect”两步法 | 需要许可证；启动较慢；2ddp 在启动参数里定 |
| 接管一个已经在跑的 Fluent | `pyfluent.connect_to_fluent(...)` | 需要该会话的 `server-info` 文件或 ip:port；**不要**再启动新的同算例会话 |

## 2. 启动并用两步法连接（ENV-03 的实机规避）

```python
import os, subprocess, tempfile, time, glob
import ansys.fluent.core as pyfluent

fluent_root = os.environ["PYFLUENT_FLUENT_ROOT"]          # ...\fluent
fluent_exe = os.path.join(fluent_root, "ntbin", "win64", "fluent.exe")
workdir = r"<WORKDIR>"                                    # 全 ASCII 的新目录
sifile = os.path.join(workdir, "serverinfo.txt")

env = os.environ.copy()
env.setdefault("AWP_ROOT242", r"<ANSYS_ROOT>")

log = open(os.path.join(workdir, "fluent_stdout.log"), "w", encoding="utf-8")
proc = subprocess.Popen(
    [fluent_exe, "2ddp", "-g", "-driver", "null",
     f"-sifile={sifile}", "-nm"],
    cwd=workdir, env=env, stdout=log, stderr=subprocess.STDOUT,
)

# 轮询等待 server-info 出现（实机约 10–20 秒，机器慢可能更久）
for _ in range(120):
    if os.path.exists(sifile) and os.path.getsize(sifile) > 0:
        break
    time.sleep(1)
else:
    raise TimeoutError("Fluent did not write server-info; check fluent_stdout.log")

solver = pyfluent.connect_to_fluent(
    server_info_file_name=sifile,
    allow_remote_host=True,
    insecure_mode=True,
    cleanup_on_exit=True,
)
```

要点：

- `2ddp` 表示 2D 双精度；三维不要用这个模板。
- 需要重定向输出时用真实文件描述符；**不要**用自定义对象替换 `sys.stdout`（AUTO-07）。上面直接把子进程 stdout 收到文件更简单。
- `serverinfo.txt` 是连接凭证，不要提交、不要贴到聊天里。

## 3. 只读盘点（接管任何会话的第一步）

`scripts/pyfluent_readback_template.py` 是一个可改的模板，核心是这些只读调用：

```python
print(solver.dimension)            # 2 或 3
print(solver.get_state())          # 会话级状态（是否已初始化等，随版本变化）

# 边界与单元区
bc = solver.settings.setup.boundary_conditions
print(list(bc.keys()))
cz = solver.settings.setup.cell_zone_conditions
print(cz.get_state())

# 报告定义与监视器文件（位置见 AUTO-05）
rd = solver.settings.solution.report_definitions
print(rd.get_object_names())
mon = solver.settings.solution.monitor
print(mon.report_files.get_object_names())

# 停止条件 / 当前迭代
print(solver.settings.solution.monitors.residual.get_state())
```

不同 0.43.x 小版本对象属性可能有差异（如 `residual` 位置）；找不到时先用 `get_state()` 看树，再决定路径，不要硬猜。

## 4. 演示“修改一项 → 读回 → 跑一小段 → 导出 → 核对”

以Part 2最小算例为例，只改出口表压（示例，不是让你在正在跑的研究算例上练）：

```python
import ansys.fluent.core as pyfluent

solver = pyfluent.connect_to_fluent(...)          # 或 launch_fluent(...)

# 1) 改一项
outlet = solver.settings.setup.boundary_conditions.pressure_outlet["outlet"]
outlet.momentum.gauge_pressure = 0.0               # Pa；按你的树结构确认属性路径

# 2) 读回（同一个设置对象 + 必要时 get_state）
print(solver.settings.setup.boundary_conditions.pressure_outlet["outlet"].momentum.gauge_pressure.get_state())

# 3) 短跑
solver.settings.solution.run_calculation.iterate(iter_count=20)

# 4) 读报告定义/写文件（名称以会话里实际存在为准）
print(solver.settings.solution.report_definitions.get_object_names())
```

导出 CSV 的稳妥做法：

1. 在 case 里预先建好 Report Definition 与 Report File（GUI 或 settings API），文件落在工作目录；
2. PyFluent 迭代后用 Python 读该文本文件，或用 `File → Export → Solution Data` 的对等 API 导出截面数据；
3. 不要用 MCP 返回文本当唯一证据（AUTO-08）。

## 5. 迭代与停止

```python
solver.settings.solution.run_calculation.iterate(iter_count=20)
```

- 长跑前清掉残留自动停机判据（ENV-08）。
- 建议分小段调用并检查 CSV（项目试验脚本就是这么做的），每段读 `c90.csv` / 报告文件确认源项没归零、没有 `[C90] STOP`。
- 结束时 `solver.exit()`（若 `cleanup_on_exit=True` 会清理会话）；确认进程退出再复制文件。

## 6. 设置持久化与常见坑

- 写入成功 ≠ 保存成功 ≠ 重开还在：`write_case` + `write_data` 后重新读 case 验证一次。
- Report Definitions 在 `solution.report_definitions`；Report File 在 `solution.monitor.report_files`；`calculation_activity` 下没有 autosave，用 TUI（AUTO-06）。
- 顶层 `file` 已 deprecated。
- 一个算例一个进程；只控制自己启动的会话（AUTO-04）。
- 已知路径地图见 [AUTO-05](../troubleshooting/AUTO-自动化与Git-mcp-git.md#auto-05)。

下一篇：[用 MCP/PyFluent 核验 ICP 算例的验收清单](04-用MCP核验会话-verify-with-mcp.md)。