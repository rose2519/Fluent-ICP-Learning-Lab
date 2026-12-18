# 故障手册索引

先按**你看到的现象**查表，再点进对应的证据卡。每张卡固定回答：关键词、症状、范围、最快检查、根因（带证据）、修复、验证、仍未知。

分类文件：

- [环境与编译 ENV](ENV-环境与编译-environment-compile.md)
- [几何与网格 GEO](GEO-几何与网格-geometry-mesh.md)
- [边界与单位 BND](BND-边界与单位-boundary-units.md)
- [UDF](UDF-编译与钩子-udf.md)
- [收敛与物理 CONV](CONV-收敛与物理-convergence-physics.md)
- [MCP、自动化与 Git AUTO](AUTO-自动化与Git-mcp-git.md)

> 证据口径：标注“实机”的来自原项目 `ICP-Plasma-Simulation-and-Power-Control-Toolkit`（v1.3.0 = `7fffa0c`，文档截至 `6fe75cd`）的源码、日志与报告；“通用”表示没有本项目日志支撑，仅按 Fluent 常规行为给出；卡片里的“仍未知”请勿当结论引用。

## 按症状查

| 我看到的症状 / 报错关键词 | 先看哪张卡 |
|---|---|
| MSVC 报 `C4819`、`C2001`，位置在中文注释附近 | [ENV-01](ENV-环境与编译-environment-compile.md#env-01) |
| 非提权调用 `fluent.exe` 报 `WinError 740` | [ENV-02](ENV-环境与编译-environment-compile.md#env-02) |
| `launch_fluent()` 连接被拒 `ALLOW_REMOTE_HOST_NOT_PROVIDED` | [ENV-03](ENV-环境与编译-environment-compile.md#env-03) |
| Fluent 打不开路径 / 读 case 后跑的还是旧行为 / 自动重编译报 `UnicodeDecodeError` | [ENV-04](ENV-环境与编译-environment-compile.md#env-04) |
| Build 窗口说成功但结果没变；不知道编译有没有真成功 | [ENV-05](ENV-环境与编译-environment-compile.md#env-05) |
| 换目录后加载了旧 DLL / 我改的代码“没生效” | [ENV-06](ENV-环境与编译-environment-compile.md#env-06) |
| Build 失败，提示找不到编译器 | [ENV-07](ENV-环境与编译-environment-compile.md#env-07) |
| 请求 100 步只跑了 11 步，提示 `solution is converged` | [ENV-08](ENV-环境与编译-environment-compile.md#env-08) |
| 续算丢进度 / `cas` 与 `dat` 不成对 / 检查点太多占满盘 | [ENV-09](ENV-环境与编译-environment-compile.md#env-09) |
| 配置文件改了没生效 / 输出 CSV 找不到 | [ENV-10](ENV-环境与编译-environment-compile.md#env-10) |
| 读 case 报错，不知道错在哪 | [ENV-11](ENV-环境与编译-environment-compile.md#env-11) |
| `[C90] STOP need 2ddp 2 UDS 23 UDM` / `one compute rank only` | [ENV-12](ENV-环境与编译-environment-compile.md#env-12) |
| 找不到 Fluent 安装 / `PYFLUENT_FLUENT_ROOT` 无效 | [ENV-13](ENV-环境与编译-environment-compile.md#env-13) |
| journal 调按需函数报 `invalid function name` | [ENV-14](ENV-环境与编译-environment-compile.md#env-14) |
| 出现 `[C90] STOP …` 但 Fluent 还在继续迭代 | [ENV-15](ENV-环境与编译-environment-compile.md#env-15) |
| 边界列表里没有 `inlet`/`axis`，或 `axis` 变成 wall | [GEO-01](GEO-几何与网格-geometry-mesh.md#geo-01) |
| `[C90] STOP zone or storage mismatch / geometry / not chamber 128` | [GEO-02](GEO-几何与网格-geometry-mesh.md#geo-02) |
| 换了网格后 UDF 保护触发；或用 UDF 加密后结果仍不对 | [GEO-03](GEO-几何与网格-geometry-mesh.md#geo-03) |
| 热源峰位/温度峰位和论文差十几毫米，径向剖面不对 | [GEO-04](GEO-几何与网格-geometry-mesh.md#geo-04) |
| 电流、温度和历史算例对不上，怀疑用了错的几何 | [GEO-05](GEO-几何与网格-geometry-mesh.md#geo-05) |
| 结果数量级全错，怀疑 2D/3D 或 planar/axisymmetric 选错 | [GEO-06](GEO-几何与网格-geometry-mesh.md#geo-06) |
| 入口流量大 1000 倍 / “1.8 g/s 跑出来像 1.8 kg/s” | [BND-01](BND-边界与单位-boundary-units.md#bnd-01) |
| 出口压力不对 / 10 kPa 设成了表压 / 操作压力没改 | [BND-02](BND-边界与单位-boundary-units.md#bnd-02) |
| 几何保护/日志里的坐标对不上，mm 与 m 混用 | [BND-03](BND-边界与单位-boundary-units.md#bnd-03) |
| 净流量正常但出口大量回流（Reverse Flow） | [BND-04](BND-边界与单位-boundary-units.md#bnd-04) |
| 壁面热损失对不上；固体 300 K 像无底洞 | [BND-05](BND-边界与单位-boundary-units.md#bnd-05) |
| 能量平衡怎么算都不闭合，怀疑符号口径 | [BND-06](BND-边界与单位-boundary-units.md#bnd-06) |
| 加了源项残差爆炸 / 温度尖峰；`dS` 怎么填 | [UDF-01](UDF-编译与钩子-udf.md#udf-01) |
| 改了 config 参数，多组结果完全一样 | [UDF-02](UDF-编译与钩子-udf.md#udf-02) |
| 熄火/保护触发，但不知道是谁在动作 | [UDF-03](UDF-编译与钩子-udf.md#udf-03) |
| 日志/CSV 滞后，`Get-Content -Wait` 看不到新行 | [UDF-04](UDF-编译与钩子-udf.md#udf-04) |
| 监视器里的电流总比控制器慢一步 | [UDF-05](UDF-编译与钩子-udf.md#udf-05) |
| 续算起点不对，带着上次失败的状态 | [UDF-06](UDF-编译与钩子-udf.md#udf-06) |
| 表函数返回值怪异，电导率像数组下标 | [UDF-07](UDF-编译与钩子-udf.md#udf-07) |
| 功率积分是期望的 1/(2π) 或 2π 倍 | [UDF-08](UDF-编译与钩子-udf.md#udf-08) |
| 并行后功率比串行大 / ghost 单元重复计数 | [UDF-09](UDF-编译与钩子-udf.md#udf-09) |
| 并行时 host 崩溃 / 写文件冲突 | [UDF-10](UDF-编译与钩子-udf.md#udf-10) |
| 首迭代 `C_UDSI_G` 野指针 SIGSEGV | [UDF-11](UDF-编译与钩子-udf.md#udf-11) |
| 打开 UDS 输运后功率/场莫名其妙 | [UDF-12](UDF-编译与钩子-udf.md#udf-12) |
| UDM7（原始热源）与 UDM20（实际热源）差 4–5% | [UDF-13](UDF-编译与钩子-udf.md#udf-13) |
| 圆周率精度/2π 写法不统一 | [UDF-14](UDF-编译与钩子-udf.md#udf-14) |
| 残差停在高位不降 / 振荡，或残差降了但场不合理 | [CONV-01](CONV-收敛与物理-convergence-physics.md#conv-01) |
| 冷启动点不着，或 `hot start required` | [CONV-10](CONV-收敛与物理-convergence-physics.md#conv-10) |
| 电流一直在降 / 一直在升；功率恒定但电流变了 | [CONV-13](CONV-收敛与物理-convergence-physics.md#conv-13) |
| 温度在切换设置/格式后突然跳高 | [CONV-03](CONV-收敛与物理-convergence-physics.md#conv-03) |
| 5000 步跑完还在漂，“到底算不算稳” | [CONV-02](CONV-收敛与物理-convergence-physics.md#conv-02) |
| 5000 步存盘的场和 5400 步 CSV 末行对不上 | [CONV-04](CONV-收敛与物理-convergence-physics.md#conv-04) |
| “我们改了两组参数，结果一模一样” | [CONV-05](CONV-收敛与物理-convergence-physics.md#conv-05) |
| 控制器说 30 kW，温度却不涨 / 四个功率读数对不上 | [CONV-06](CONV-收敛与物理-convergence-physics.md#conv-06) |
| 冷态就有 30 kW、电流降一半功率不动 | [CONV-07](CONV-收敛与物理-convergence-physics.md#conv-07) |
| 焓、密度、黏度跟 NASA9/手册差很多 | [CONV-08](CONV-收敛与物理-convergence-physics.md#conv-08) |
| 改层流后不收敛 / 质量能量不闭合 / 触发 16000 K | [CONV-09](CONV-收敛与物理-convergence-physics.md#conv-09) |
| 高流量下温度反而塌下去；10 kW 工况温度只有 3000 K | [CONV-11](CONV-收敛与物理-convergence-physics.md#conv-11) |
| 冷启动和续算的准稳态电流不一样（440 A vs 303 A） | [CONV-12](CONV-收敛与物理-convergence-physics.md#conv-12) |
| 拿 2019 的“距壁 3.5 mm”去验收 2014 温度峰 | [CONV-14](CONV-收敛与物理-convergence-physics.md#conv-14) |
| MCP 工具列表/版本对不上；缺接口 | [AUTO-01](AUTO-自动化与Git-mcp-git.md#auto-01) |
| 分不清启动新 Fluent 还是连接已有会话 | [AUTO-02](AUTO-自动化与Git-mcp-git.md#auto-02) |
| MCP 配置怎么写；`server-info` 能不能提交 | [AUTO-03](AUTO-自动化与Git-mcp-git.md#auto-03) |
| 多个 Fluent 同时在跑，不敢乱关 | [AUTO-04](AUTO-自动化与Git-mcp-git.md#auto-04) |
| PyFluent 找不到 report_definitions / report_files | [AUTO-05](AUTO-自动化与Git-mcp-git.md#auto-05) |
| TUI 命令 2024 R2 报 invalid command（autosave） | [AUTO-06](AUTO-自动化与Git-mcp-git.md#auto-06) |
| 重定向 PyFluent 启动输出时卡死 | [AUTO-07](AUTO-自动化与Git-mcp-git.md#auto-07) |
| MCP 输出里混进迭代文本，步数对不上 | [AUTO-08](AUTO-自动化与Git-mcp-git.md#auto-08) |
| 新仓库提交了不该提交的场文件/旧历史/绝对路径 | [AUTO-09](AUTO-自动化与Git-mcp-git.md#auto-09) |
| 用 Agent 接管一个正在跑的算例 | [AUTO-10](AUTO-自动化与Git-mcp-git.md#auto-10) |