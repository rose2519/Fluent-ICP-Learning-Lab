# 症状路由表（65 张证据卡）

> 来源：`Fluent-ICP-Learning-Lab` 的 [故障手册索引](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/INDEX.md)。
> 卡片里的“实机”指原项目 `ICP-Plasma-Simulation-and-Power-Control-Toolkit` v1.3.0（`7fffa0c`）的源码/日志/报告；“通用”指没有本项目日志支撑、仅按 Fluent 常规行为给出。不要跳过“仍未知”栏。

## 使用顺序

1. 用用户原话或报错关键词在下面表格里找 1–2 张最接近的卡（先按症状，不按猜测的根因）。
2. 打开卡片读“根因（证据）/修复/验证/仍未知”，确认区分实机证据与通用风险。
3. 先做卡片里的“最快检查”，把结果和下一步告诉用户；不要在未读回数据前给结论。
4. 未命中：说明“未命中现有证据卡”，最多给 2 个标 `[推测]` 的假设与验证方法。

## 通用分诊顺序（从便宜到贵）

1. **身份与快照**：版本、2D/3D、2ddp、Solver/Meshing、稳态/瞬态、轴对称、计算进程数、case 路径、迭代步；`.cas` 与 `.dat` 是否成对。
2. **单位与维度**：入口流量回读（g/s vs kg/s）、表压/操作压力、坐标 m vs 日志 mm、能量/动量源项是否挂反、2D/3D 或 planar/axisymmetric 是否选错。
3. **加载与 hooks**：`.trn` 函数清单、DLL 时间戳、是否误载旧 `libudf`、GUI 里源项名称是否仍在、UDS 输运是否误开、UDM 数量。
4. **区域与保护**：zone ID/类型/单元计数、几何范围、温度窗口、电导率范围、Fluent 是否真停了（`[C90] STOP` 不等于 Fluent 停止迭代）。
5. **求解设置与初值**：初始化/热启动、收敛判据提前停机、松弛/格式、层流/湍流与质量能量闭合。
6. **物理与解释**：物性表疑点、电流/峰温/回流、功率口径混用、实验对照位置与温度定义。

## 按症状查

| 我看到的症状 / 报错关键词 | 卡片 | 最快检查（摘要） | 在线卡片 |
|---|---|---|---|
| MSVC 报 `C4819`、`C2001`，位置在中文注释附近 | ENV-01 | `python scripts/check_udf.py <你的文件.c>` 看是否含非 ASCII 且无 BOM；或看文件编码。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-01) |
| 非提权调用 `fluent.exe` 报 `WinError 740` | ENV-02 | 右键 `fluent.exe` → 属性 → 兼容性 → 看是否勾选“以管理员身份运行此程序”。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-02) |
| `launch_fluent()` 连接被拒 `ALLOW_REMOTE_HOST_NOT_PROVIDED` | ENV-03 | 看 `ipconfig` / 主机名解析；看是否报 ALLOW_REMOTE_HOST_NOT_PROVIDED。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-03) |
| Fluent 打不开路径 / 读 case 后跑的还是旧行为 / 自动重编译报 `UnicodeDecodeError` | ENV-04 | A. 看完整路径是否含中文/空格；B. 打开 `.trn` 看它实际编译的是哪条路径（可能是别的旧目录）。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-04) |
| Build 窗口说成功但结果没变；不知道编译有没有真成功 | ENV-05 | 打开最新 `fluent-*.trn` 搜 `Error`、`C2`、`LNK`、`udf_names`、函数名；查 `libudf` 下 DLL 修改时间与大小。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-05) |
| 换目录后加载了旧 DLL / 我改的代码“没生效” | ENV-06 | 看新目录里有没有 `libudf/`；看 `.trn` 是否出现编译过程。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-06) |
| Build 失败，提示找不到编译器 | ENV-07 | 先看 `.trn` 是“未检测到但有构建日志”还是真的失败；确认真实失败再查 VS Build Tools 的 C++ 桌面生成工具是否安装。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-07) |
| 请求 100 步只跑了 11 步，提示 `solution is converged` | ENV-08 | Console 是否出现 `solution is converged`；Solution → Monitors → Residual 的 Convergence Criteria 是否勾选。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-08) |
| 续算丢进度 / `cas` 与 `dat` 不成对 / 检查点太多占满盘 | ENV-09 | `File → Read → Case & Data` 是否成对；目录里 `*.cas.h5` 与 `*.dat.h5` 数量/时间配对；磁盘剩余。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-09) |
| 配置文件改了没生效 / 输出 CSV 找不到 | ENV-10 | 看 Fluent Launcher 的工作目录；看 `.trn` 起始处与文件写出路径；搜磁盘上的同名文件。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-10) |
| 读 case 报错，不知道错在哪 | ENV-11 | 打开工作目录最新 `fluent-*.trn` 拉到末尾，搜 `Error`、`failed`、路径。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-11) |
| `[C90] STOP need 2ddp 2 UDS 23 UDM` / `one compute rank only` | ENV-12 | Launcher 是否选了 2D + Double Precision + 1 个 Solver Process；UDF → User-Defined → Memory 里的 UDS/UDM 数量。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-12) |
| 找不到 Fluent 安装 / `PYFLUENT_FLUENT_ROOT` 无效 | ENV-13 | `echo $env:PYFLUENT_FLUENT_ROOT`、`echo $env:AWP_ROOT242`；确认路径下存在 `fluent\ntbin\win64\fluent.exe`。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-13) |
| journal 调按需函数报 `invalid function name` | ENV-14 | journal 里函数调用是否写成带双引号的符号名。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-14) |
| 出现 `[C90] STOP …` 但 Fluent 还在继续迭代 | ENV-15 | 搜 `.trn` 与 Console 的 `[C90] STOP`；看 `c90.csv` 是否停止增长。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/environment-compile.md#env-15) |
| 边界列表里没有 `inlet`/`axis`，或 `axis` 变成 wall | GEO-01 | Fluent → Boundary Conditions 列表逐个点类型；SpaceClaim 的 Named Selection 面板看每项元素数是否为 1；Ansys Meshing 导出时是否勾选导出 Named Selections。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/geometry-mesh.md#geo-01) |
| `[C90] STOP zone or storage mismatch / geometry / not chamber 128` | GEO-02 | 对照 C90 README：zone 10 线圈固体 97 单元、zone 11 绝缘固体 3,664 单元、zone 12 流体 8,461 单元；几何范围 x<0.83 m、r<0.409 m；UDS/UDM 是否挂在所有三区。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/geometry-mesh.md#geo-02) |
| 换了网格后 UDF 保护触发；或用 UDF 加密后结果仍不对 | GEO-03 | 确认新网格 zone ID/计数/几何范围；确认 UDF 内部 FEM 网格仍包住 Fluent 域；确认不是只加密了表面。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/geometry-mesh.md#geo-03) |
| 热源峰位/温度峰位和论文差十几毫米，径向剖面不对 | GEO-04 | 统计入口面数、穿过 x=75 mm 径向线的流体单元数；看热源峰距壁距离。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/geometry-mesh.md#geo-04) |
| 电流、温度和历史算例对不上，怀疑用了错的几何 | GEO-05 | 核对网格单元数（旧 E19 通道 14,602 单元、流体区 23；新 128 带腔体 12,222 单元含固体）与 zone 结构。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/geometry-mesh.md#geo-05) |
| 结果数量级全错，怀疑 2D/3D 或 planar/axisymmetric 选错 | GEO-06 | General 面板看 2D Space 选项；Console 读网格输出的维度；体积报告对比 πR²L。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/geometry-mesh.md#geo-06) |
| 入口流量大 1000 倍 / “1.8 g/s 跑出来像 1.8 kg/s” | BND-01 | Fluent 里用 Quantity 读回入口质量流量，或 Report Definition → Mass Flow Rate on inlet；不要只看输入框。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/boundary-units.md#bnd-01) |
| 出口压力不对 / 10 kPa 设成了表压 / 操作压力没改 | BND-02 | General → Operating Conditions 看 Operating Pressure；Boundary → outlet 看 Gauge Pressure；用面积平均压力报告回读。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/boundary-units.md#bnd-02) |
| 几何保护/日志里的坐标对不上，mm 与 m 混用 | BND-03 | 看表头单位；看 Fluent Domain Extents（m）；把论文尺寸（常为 mm）换算成 m 后再填。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/boundary-units.md#bnd-03) |
| 净流量正常但出口大量回流（Reverse Flow） | BND-04 | 在出口面读正向与反向质量流量（项目 `c90.csv` 的 `out_kg_s`、`back_kg_s` 列），不只看净流量；看回流温度设置（300 K）。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/boundary-units.md#bnd-04) |
| 壁面热损失对不上；固体 300 K 像无底洞 | BND-05 | 分开看流体侧与固体侧壁面热流；确认你引用的是哪一个报告。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/boundary-units.md#bnd-05) |
| 能量平衡怎么算都不闭合，怀疑符号口径 | BND-06 | 先统一符号约定（热流入控制体为正还是流出为正），逐项列表；用原生报告取数，别手算完忘了界面/壁面项。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/boundary-units.md#bnd-06) |
| 加了源项残差爆炸 / 温度尖峰；`dS` 怎么填 | UDF-01 | 源码里 `dS[eqn]` 是否总有赋值；值是否 ≤ 0；能量源是否返回了 W/m³。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-01) |
| 改了 config 参数，多组结果完全一样 | UDF-02 | 读 UDF 的解析段 + 后处理钳制段 + 该变量所有赋值点；在日志里打印生效参数。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-02) |
| 熄火/保护触发，但不知道是谁在动作 | UDF-03 | 每步日志里是否有每个保护的状态量列；逐列对照事件步。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-03) |
| 日志/CSV 滞后，`Get-Content -Wait` 看不到新行 | UDF-04 | 函数里是否每次调用 `fopen → fprintf → fclose` 或显式 `fflush`。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-04) |
| 监视器里的电流总比控制器慢一步 | UDF-05 | 同一步的 UDM5 与日志电流对比；看源码里写 UDM 与调电流的先后顺序。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-05) |
| 续算起点不对，带着上次失败的状态 | UDF-06 | 读起始几行 CSV/日志；看目录里是否有旧的状态文件；看是否在同一 Fluent 会话里换过算例。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-06) |
| 表函数返回值怪异，电导率像数组下标 | UDF-07 | 调用外部 C 函数前是否有与定义完全一致的原型；编译器警告 C4013 之类。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-07) |
| 功率积分是期望的 1/(2π) 或 2π 倍 | UDF-08 | 打印 Σ2π·C_VOLUME 与几何体积比对；看 UDF 里积分是否恰好乘一次 2π。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-08) |
| 并行后功率比串行大 / ghost 单元重复计数 | UDF-09 | 源码里做全局统计的循环用的是哪一个；是否用 `PRF_GRSUM1` 等做跨节点归约。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-09) |
| 并行时 host 崩溃 / 写文件冲突 | UDF-10 | 所有单元循环、`C_*` 访问、全局积分是否在 `#if !RP_HOST` 内；写文件是否只在节点 0。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-10) |
| 首迭代 `C_UDSI_G` 野指针 SIGSEGV | UDF-11 | 是否直接读 `C_UDSI_G(c,t,i)` 而没有先查存储是否分配。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-11) |
| 打开 UDS 输运后功率/场莫名其妙 | UDF-12 | UDS 的 Equations 是否设成 None/关；旧源项钩子是否还挂着（返回 0 不伤人，但输运开了就伤人）。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-12) |
| UDM7（原始热源）与 UDM20（实际热源）差 4–5% | UDF-13 | `c90.csv` 的 P7、P20、dq_W；能量源项挂的是不是 UDM20。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-13) |
| 圆周率精度/2π 写法不统一 | UDF-14 | `grep` 源码里所有 PI 定义是否只有一个宏。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/udf.md#udf-14) |
| 残差停在高位不降 / 振荡，或残差降了但场不合理 | CONV-01 | 是否 Initialize；入口 mass flow 单位；`axis` 是否为 axis；材料物性是否离谱（c_p 写成 1.006 等）；有没有源项没挂上。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-01) |
| 冷启动点不着，或 `hot start required` | CONV-10 | 看 STOP 文本与初始温度；看是否是“热态保护”而不是数值发散。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-10) |
| 电流一直在降 / 一直在升；功率恒定但电流变了 | CONV-13 | 查场是否还在适应（每 8 步刷新 σ）；用当前场算 K 与 I² 的关系；区分 fixed=1 的恒流段与自动段（`c90.csv` 的 `fixed` 列）。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-13) |
| 温度在切换设置/格式后突然跳高 | CONV-03 | 对比切换前后的时间序列；确认是否只发生一次（启动瞬态）还是持续；看末窗统计（相位无关指标）而不是挑窗口。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-03) |
| 5000 步跑完还在漂，“到底算不算稳” | CONV-02 | 看末 1000 步（或更长）峰温、电流、代表截面温度/速度的相对跨度；不能只看最后一两行。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-02) |
| 5000 步存盘的场和 5400 步 CSV 末行对不上 | CONV-04 | 看 CSV 的 `iter` 与 `step` 两列；看存盘文件名/时间与 CSV 行号；看 `.trn` 的实际全局迭代数。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-04) |
| “我们改了两组参数，结果一模一样” | CONV-05 | 日志里生效参数值；case/data 修改时间；是否重新 Build+Load+重挂源项；是否真的读了新目录。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-05) |
| 控制器说 30 kW，温度却不涨 / 四个功率读数对不上 | CONV-06 | 同一快照、同一区域，把四个数并排列出；缺哪个先补哪个。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-06) |
| 冷态就有 30 kW、电流降一半功率不动 | CONV-07 | 把 σ 地板关掉（或换成真实表）看功率变化；分区积分焦耳热（全流体 vs 流体核心）；看 UDM0 σ 分布。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-07) |
| 焓、密度、黏度跟 NASA9/手册差很多 | CONV-08 | 查物性表在已知温度的 H、ρ、μ 与公开平衡空气表/独立工具对比；检查 Cp 与 dH/dT 是否自洽（线性插值点态导数可不一致）。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-08) |
| 改层流后不收敛 / 质量能量不闭合 / 触发 16000 K | CONV-09 | 读质量误差、能量差、末温与 STOP 原因；检查进口流量回读是否仍为 0.0018 kg/s。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-09) |
| 高流量下温度反而塌下去；10 kW 工况温度只有 3000 K | CONV-11 | 看比焓 ṁ 与功率配比、σ 分布是否几乎全是地板值、分区焦耳热。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-11) |
| 冷启动和续算的准稳态电流不一样（440 A vs 303 A） | CONV-12 | 保存场快照逐段比较；看末段是否仍在单调漂；改变初始场重复。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-12) |
| 拿 2019 的“距壁 3.5 mm”去验收 2014 温度峰 | CONV-14 | 对每张图核对：作者/年份/图号、流量、压力、温度定义（平动/电子/振动/转动）、站位零点、实验还是计算。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/convergence-physics.md#conv-14) |
| MCP 工具列表/版本对不上；缺接口 | AUTO-01 |  | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-01) |
| 分不清启动新 Fluent 还是连接已有会话 | AUTO-02 | `session_status`、`solver_status`；看会话的工作目录、读入的 case 名、维度（2D/3D）；必要时用 run_code 查 `solver.dimension` 或读回的网格信息。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-02) |
| MCP 配置怎么写；`server-info` 能不能提交 | AUTO-03 |  | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-03) |
| 多个 Fluent 同时在跑，不敢乱关 | AUTO-04 | 启动前列出 Fluent 进程、命令行与工作目录；确认端口/server-info 对应哪个进程。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-04) |
| PyFluent 找不到 report_definitions / report_files | AUTO-05 | `get_state()` 看结构；`get_object_names()` 列已有对象名；`child_names` 是属性（list）不是方法。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-05) |
| TUI 命令 2024 R2 报 invalid command（autosave） | AUTO-06 | 看 `.trn` 里命令是否被接受；先交互式敲 `?`/帮助确认参数名。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-06) |
| 重定向 PyFluent 启动输出时卡死 | AUTO-07 | 是否在启动前改了 `sys.stdout/stderr` 为 Python 对象。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-07) |
| MCP 输出里混进迭代文本，步数对不上 | AUTO-08 | 对比 `c90.csv` 的 `iter/step`、`.trn` 的迭代输出、MCP 返回。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-08) |
| 新仓库提交了不该提交的场文件/旧历史/绝对路径 | AUTO-09 | `git log --stat`、`git rev-list --objects --all`、`python scripts/check_repo.py`、GitHub 端文件树回读。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-09) |
| 用 Agent 接管一个正在跑的算例 | AUTO-10 | 按下面清单逐条打勾，缺哪条补哪条。 | [打开](https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/troubleshooting/mcp-git.md#auto-10) |

## 高频场景速记

- **“功率到了 30 kW，温度不涨 / 四个功率对不上”**：CONV-06、CONV-07、UDF-13、BND-06 → 按 `power-audit-checklist.md` 做四功率 + 能量账。
- **“UDF 改了没生效 / 编译成功但结果没变”**：ENV-05、ENV-06、ENV-04 → 看 `.trn` 函数清单与 `libudf` 时间戳；不要复制旧 `libudf`。
- **“电流不变 / 电流一直降 / 切换后温度跳高”**：CONV-13、CONV-03、UDF-05 → 先核对恒流模式（`c90.csv` 的 `fixed` 列）与刷新间隔 `EVERY=8` 的时序。
- **“温度在切换设置/格式后跳高”**：CONV-03；同时对照 CONV-09（层流/能量闭合/16000 K）。
- **“出口净流量正常但大量回流”**：BND-04 → 读正向/反向质量流量与回流温度，不要只看净流量。
- **“冷启动点不着 / hot start required”**：CONV-10；冷启动与续算的准稳态电流不同见 CONV-12。
- **“换网格后结果不对 / 保护触发”**：GEO-02、GEO-03、GEO-01 → 先查 zone ID/类型/单元数/几何范围，再用 20 步短跑确认源项未归零。
- **“2π 倍 / 1000 倍 / 单位错”**：UDF-08、UDF-14、BND-01、BND-02、BND-03。
- **“`[C90] STOP` 但 Fluent 还在跑”**：ENV-15 → 立即停算保留现场，不能把“还能出图”当没停。
- **“MCP/PyFluent 连接、工具列表、report_definitions、autosave、输出卡死”**：AUTO-01、AUTO-02、AUTO-03、AUTO-05、AUTO-06、AUTO-07、AUTO-08；远程连接与权限见 ENV-02、ENV-03、ENV-13。
- **“物性表数值不对 / 层流不收敛 / 高流量温度塌 / 文献峰位对不上”**：CONV-08、CONV-09、CONV-11、CONV-14；GEO-04、GEO-05。
- **“提交了不该提交的文件 / 控制多个 Fluent 进程”**：AUTO-04、AUTO-09、AUTO-10。
