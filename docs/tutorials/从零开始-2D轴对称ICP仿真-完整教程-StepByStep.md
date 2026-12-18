# 从零开始：2D 轴对称 ICP 仿真一步步教程（2D Axisymmetric ICP Step-by-Step Tutorial）

> **只读这一篇就能从头做到尾。** 本文件把原来的分节教程合并成 Part 1–Part 5，按顺序做即可：建网格 → 设边界与求解 → 首跑验收 → 挂第一个教学 UDF → 看 ICP 参考工况与 Agent 接管。  
> 状态标记沿用全仓库口径：最小算例与教学 UDF 为**设计值，未在 Fluent 中逐屏实机复验**；ICP 参考工况的数字来自原项目实机日志与存盘审计，详见[案例证据表](../案例证据表-case-evidence.md)。

**适用环境**：Windows 10/11 x64 · Ansys Fluent 2024 R2 · 2D 轴对称（Axisymmetric）· 单计算进程（Solver Processes = 1）· Python 3.10+（仅脚本需要）。

## 目录（Contents）

- [Part 1｜从空目录建一个 2D 轴对称直管（Geometry + Mesh）](#part-1从空目录建一个-2d-轴对称直管geometry--mesh)
- [Part 2｜边界条件、材料与求解设置（Boundary + Solver）](#part-2边界条件材料与求解设置boundary--solver)
- [Part 3｜首跑验收：残差、压降、质量与能量平衡（First-Run Check）](#part-3首跑验收残差压降质量与能量平衡first-run-check)
- [Part 4｜在最小算例上挂第一个教学 UDF（UDF Source Term）](#part-4在最小算例上挂第一个教学-udfudf-source-term)
- [Part 5｜ICP 参考工况与 Agent 接管（ICP Reference + Agent）](#part-5icp-参考工况与-agent-接管icp-reference--agent)

## 开始前：先记住四条

1. **一次只改一个变量**，并且另存新的 case/data 文件名；不要在同一份 case 上改一堆参数后猜是谁的影响。
2. **“改了”不算数，“读回”才算数**：边界、材料、源项、求解器设置改完都重新打开面板或读回设置确认。
3. **功率/流量/温度必须交叉核对**：目标值 ≠ 实际施加值；净流量平衡 ≠ 没有回流；残差下降 ≠ 验收通过。
4. **卡住了先查症状**：[故障手册总索引](../troubleshooting/INDEX-故障手册总索引.md)；想先看别人踩过什么坑：[踩坑全记录·完整总结](../mistakes/00-踩坑全记录-完整总结-ALL-MISTAKES.md)。

---

## Part 1｜从空目录建一个 2D 轴对称直管（Geometry + Mesh）

> 实验 A · 第 1 步 / 共 3 步　·　状态：**设计值，未实机逐屏复验**（基于 Fluent 2024 R2 界面与项目里实际用过的 SpaceClaim / Ansys Meshing 经验整理）

目标：不用任何外部 Case，从一张白纸建出 2D 轴对称的“有环缝入口的直管”，拿到干净网格并能在 Fluent 里通过网格检查。它不包含 ICP，但几何习惯（环缝、轴线、局部加密）与后面 Part 5 的 ICP 炬管一脉相承。

### 1. 先分清三个工具

| 工具 | 干什么 | 不干什么 |
|---|---|---|
| SpaceClaim（SCDM） | 画 2D 草图、切分边、起 Named Selection 名字 | 不生成网格 |
| Ansys Meshing / Fluent Meshing | 划网格、设尺寸与膨胀层、导出 `.msh` | 不改几何意图 |
| Fluent（Solver） | 读网格、设边界/求解/材料、迭代、后处理 | 不重新划网格（局部加密可用内置 Adapt，但见 GEO-02） |

本节主线用 **SpaceClaim → Ansys Meshing（2D）→ Fluent Solver**，因为 2D 结构化四边形网格在 Ansys Meshing 里最容易一次做对。Fluent Meshing 的 2D 工作流与 ICEM 见本节第 5 小节。

### 2. 尺寸草图

![最小算例几何草图](../assets/minimal_geometry.svg)

坐标系（Fluent 的 2D 轴对称约定）：**x 轴沿轴线（气流方向），y 轴为径向**；旋转轴是 y = 0 这条边。草图里所有尺寸最终都以 **米** 进入 Fluent，SCDM 里用 mm 画完后务必核对导入后的 Domain Extents。

| 边 / 区域 | 位置（m） | 在 Fluent 里设成 | 为什么这样设计 |
|---|---|---|---|
| `inlet` | x = 0，y ∈ [0.010, 0.020] | mass-flow-inlet，1.0×10⁻⁴ kg/s，300 K | 环缝靠近壁面，是 ICP 炬管入口的简化；流量写 kg/s，不写 g/s（见 BND-01） |
| `wall_hub` | x = 0，y ∈ [0, 0.010] | wall（绝热） | 入口下方的堵头；不设它，入口就变成全截面，失去“环缝”意义 |
| `wall` | y = 0.020，x ∈ [0, 0.200] | wall（先绝热） | 外壁；先绝热是为了让能量账好算，练习再改成 350 K |
| `axis` | y = 0，x ∈ [0, 0.200] | axis | 旋转轴。**必须是 axis 类型**，不是 symmetry，也不是 wall |
| `outlet` | x = 0.200，y ∈ [0, 0.020] | pressure-outlet，0 Pa 表压，回流 300 K | 允许回流并显式给回流温度，不要用“禁止回流”掩盖问题 |
| 流体域 | 矩形 x∈[0, 0.200]，y∈[0, 0.020] | 一个 Fluid cell zone | 体积 V = πR²L = 2.5133×10⁻⁴ m³ |

几何上就是**一个矩形 + 左边一条边在 y = 10 mm 处切一刀**。

### 3. 在 SpaceClaim 里画（约 5 分钟）

1. 新建 SpaceClaim 文档 → 选 **Sketch** 模式，工作平面选 **XY**（屏幕水平为 X，竖直为 Y）。单位设为 **mm**（File → SpaceClaim Options → Document → Units 或右下角单位）。
2. 用 **Rectangle** 从原点 (0, 0) 画到 (200, 20)。确认是四条独立边、一个面。
3. 用 **Split**（修改工具栏里的 Split Curve / Split Body 按 2024 R2 界面名）在左边那条竖边上、坐标 (0, 10) 处切出一个顶点，把左边分成上下两段。
4. 建 **Named Selection**（Groups 面板 → Named Selections → 新建），名字用小写英文，后面会原样出现在 Fluent：
   - `inlet`：左下角切点 (0,10) 到左上角 (0,20) 的边；
   - `wall_hub`：原点 (0,0) 到 (0,10) 的边；
   - `wall`：上边 y = 20；
   - `outlet`：右边 x = 200；
   - `axis`：下边 y = 0。
   每条 Named Selection 只含一条边。选中后右键 → Create Named Selection，检查列表里的元素数量是 1（不是 0 也不是 2）。
5. 另存为 `minimal_axisym.scdoc`，放在全英文路径的独立目录，例如 `<WORKDIR>\minimal\geom\`。中文路径在 Fluent 读写时会出问题（ENV-04）。

### 4. 在 Ansys Meshing 里划网格

如果从 Workbench 进：拖入 **Fluid Flow (Fluent)** 或独立的 **Geometry + Mesh**，Geometry 右键 → Edit in SpaceClaim 或直接选你保存的 `.scdoc`；右键 Mesh → Edit。

不要做的事：不要打开 3D 的 Watertight 几何选项，不要用 Fluent Meshing 的 3D Watertight 工作流去套这个 2D 面。

1. **确认是 2D**：Mesh 的 Details → Geometry 里看到的是面/边（没有体）。Units 用 Metric；注意 Ansys Meshing 内部多用 m，导出到 Fluent 后核对域范围应为 x: 0–0.2 m、y: 0–0.02 m。
2. **网格方法**：选整个面 → 右键 Insert → Method → Method 选 **Quadrilateral**（如果可用，再加 Face Meshing 让它走映射网格）。一个简单矩形应该能得到规则四边形。
3. **边尺寸**：
   - 选上下两条水平边（`axis` 与 `wall`，x 方向）→ Insert → Sizing → Type: Number of Divisions = **100**（Δx = 2 mm）；可以加 Bias 让入口侧更密（Bias Factor 3–5，朝 x = 0）。
   - 选左右两条竖直边（y 方向）→ Number of Divisions = **40**（Δy = 0.5 mm）；加 Bias 朝 y = 20（壁面）加密，Bias Factor 4。
   - 映射网格要求对边划分数一致：注意选的是“两条水平边一组、两条竖直边一组”，不要每条边各设一遍导致冲突。若只给一条边设了 division，另一条对称边会自动同步；以 Mesh 生成后统计的节点/单元数为准。
4. **局部加密（第一遍可以先跳过）**：练熟后可在 x = 0.02 m 处把面切一刀（把矩形分成两段），对 0–20 mm 段单独加 2 倍 x 向节点，并在壁面 y = 20 附近加 Inflation：选 `wall` 边，Insert → Inflation，layers 5，growth rate 1.2，最大层厚不超过 1 mm。入口环缝只有一条边，加密它主要靠 x 向入口偏置；这正是项目里体会到的“入口面太少、局部网格隔不开”（GEO-04）。
5. 点 **Generate Mesh**。在 Mesh 面板查看：
   - Nodes / Elements 大致为 (101×41)=4,141 节点、4,000 个四边形（带偏置时数量相同、分布不同）；
   - 质量：右键 Mesh → Metric → 勾选 **Orthogonal Quality、Skewness、Aspect Ratio**。这套正交直网格期望 Orthogonal Quality 接近 1（偏置后仍 > 0.9），Skewness 接近 0，Aspect Ratio 受偏置影响但应远小于 50。
6. **导出到 Fluent**：Mesh 的工具栏 → File → Export → Fluent (.msh，选 2D 格式)；或从 Workbench 直接右键 Mesh → Update 后双击 Solution 打开 Fluent。导出到 `<WORKDIR>\minimal\mesh\minimal_axisym.msh`。

Fluent Meshing 2D 工作流（备选，未逐屏复验）：Fluent Launcher 选 Meshing 模式并启用 2D → 读入几何 → 走 “2D Meshing” 工作流（不是 Watertight 3D）。若菜单里出现的是 “Watertight Geometry”，说明当前不是 2D 模式，停手换回 Ansys Meshing。

### 5. 导入 Fluent 后的网格检查清单

打开 Fluent Launcher：**Dimension = 2D**，**Double Precision**，**Solver Processes = 1**（单进程，与后面 UDF 的前提一致）。读网格 `minimal_axisym.msh`。然后按顺序核对：

| 检查 | 在哪看 | 通过标准（本算例） | 不通过先查 |
|---|---|---|---|
| 域范围/单位 | General → Mesh → Scale / Info，或 Domain Extents | x ∈ [0, 0.2] m，y ∈ [0, 0.02] m | 导出单位是 mm 还是 m（GEO-03） |
| 网格检查 | General → Mesh → Check | Minimum Volume > 0；无 negative volume；正交质量高 | 网格类型、重复节点 |
| 单元数 | General → Mesh → Info → Size | 约 4,000 个四边形 | 对边划分数不一致 |
| 边界类型 | Setup → Boundary Conditions 列表 | `inlet`=mass-flow-inlet；`outlet`=pressure-outlet；`wall`、`wall_hub`=wall；`axis`=axis | Named Selection 没导出或类型被识别成 wall/interior（GEO-01） |
| 流体区 | Setup → Cell Zone Conditions | 1 个 fluid 区，材料 air | 导入成 solid（GEO-02） |
| 体积量级 | Reports → Volume Integrals → Volume | 约 2.51×10⁻⁴ m³（轴对称全周体积） | 是否误选 2D planar；2π 口径见 UDF-08 |

网格检查全部通过后再进入 Part 2。别把“网格读进来了”当作“网格没问题”。

### 6. 常见失败

- 左侧 `wall_hub` 没单独命名，入口变成贯穿全截面 → 入口面积 4 倍，速度变了但算例照样“能跑”。先回 Named Selection 查元素数。
- `axis` 被识别成 wall → 求解器把轴线当壁面，温度、速度分布全错，残差也不一定炸。
- 几何画在 3D 平面或导入成 3D 面 → Fluent 2D 读入报错或要求“Convert to 2D”。在 SpaceClaim 里确认只用 XY 草图。
- 网格偏置方向反了（入口/壁面反而更粗）→ 用 Mesh → Edge Sizing 的 Bias 方向预览，或在 Fluent 里看网格大小沿 x/y 的分布。

### 7. 自己改一个参数

**练习**：把 y 方向（竖直边）的划分数从 40 改成 20，其他不动，重新生成并读入 Fluent，记录：单元数变成多少？Δy(壁面近处) 变成多少？记下这组“粗网格”结果，Part 3用它做一次网格敏感性对比（对比出口温度与压降，看差异是否可接受）。

**预期**：单元数约减半（4,000 → 2,000）；Δy 翻倍。层流充分发展前，壁面附近若有强剪切或热量集中，粗网格会看出差别；本算例壁面绝热、物性不变，温度对网格较不敏感，但压降/速度场会更敏感。若结果“完全一模一样”，先怀疑是不是读错了文件或没有重新生成网格（CONV-05）。

---

## Part 2｜边界条件、材料与求解设置（Boundary + Solver）

> 状态：**设计值，未实机逐屏复验**。表中“为什么”来自 Fluent 2024 R2 的常规行为与本项目实机经验（会单独标出）。

本节沿用 Part 1 的网格：x ∈ [0, 0.200] m，y ∈ [0, 0.020] m，环缝入口在 x = 0、y ∈ [0.010, 0.020]。

### 1. 先算三个数，再打开 Fluent

| 量 | 公式 | 结果 | 用途 |
|---|---|---|---|
| 入口环缝面积 | A = π(0.020² − 0.010²) | 9.4248×10⁻⁴ m² | 核对入口不是全截面 |
| 入口平均速度 | u = ṁ/(ρA) = 1×10⁻⁴/(1.2×9.4248×10⁻⁴) | 0.0884 m/s | 量级判断 |
| 入口雷诺数（用水力直径 D_h = 2(R−r_in) = 0.02 m） | Re = ρuD_h/μ | ≈ 119 | < 2300，层流假设自洽 |

结论：这是一个很慢的层流内流，不需要湍流模型；能量方程的温升由 **ṁ·c_p** 决定：

ΔT_bulk = Q / (ṁ·c_p) = 50 / (1×10⁻⁴ × 1006.43) = **496.8 K**（壁面绝热时出口质量平均温度应为 ≈ 796.8 K）。

### 2. 通用设置（General）

| 面板 | 选项 | 本算例 | 为什么 / 改工况时注意 |
|---|---|---|---|
| General → Type | Pressure-Based / Density-Based | Pressure-Based | 低速内流，压力基；ICP 算例（Part 5）也是压力基定常 |
| General → Time | Steady / Transient | **Steady** | 先练定常；ICP 的“伪瞬态”是另一个概念（见 Part 5） |
| General → 2D Space | Planar / Axisymmetric / Axisymmetric Swirl | **Axisymmetric** | 选错成 Planar，y 方向就变成一块 20 mm 宽的平板，体积/流量全错。ICP 炬管用了带旋流选项但来流无预设旋流 |
| Gravity | 不开 | 关 | 浮力不是本节内容；开与不开结果应接近，但会多一个变量 |

菜单：左侧 Setup → General。设置完点 **Check** 旁边的 **Scale** 或看 Console 里读网格输出的 Domain Extents。

### 3. 模型与材料（Models / Materials）

| 项 | 位置 | 值 | 为什么 / 怎么读回 |
|---|---|---|---|
| Energy | Models → Energy | **On** | 有温度与热源。Fluent 读回时在 Models → Energy 对话框或 `models.energy` |
| Viscous | Models → Viscous | **Laminar** | Re ≈ 119；层流不收敛问题更少。**注意**：ICP 主线用 k–ε 设置（历史遗留），后来有层流试验失败（LON-03），层流不是“更简单所以一定更好” |
| Material | Materials → Fluid → air | 密度 1.2 kg/m³、c_p 1006.43 J/(kg·K)、k 0.0242 W/(m·K)、μ 1.7894×10⁻⁵ kg/(m·s) | 全部设成常数，先让能量账可手算。别用默认或 ideal-gas 后再来对账 |

材料面板在 Fluent 2024 R2：Setup → Materials → Fluid → 双击 air（或 Create/Edit）。改完在 material 列表里点开逐项看一遍——**“我改过”不算数，回读到的数才算数**。

### 4. 边界条件（Boundary Conditions）

| 边界 | 类型 | 设置 | 为什么 | 换工况改哪 | 怎么读回 |
|---|---|---|---|---|---|
| `inlet` | mass-flow-inlet | Mass Flow Rate = **1×10⁻⁴ kg/s**；Direction = Normal to Boundary；Supersonic/Initial Gauge Pressure = 0 Pa；Thermal → Total Temperature = **300 K** | 质量流量给总量，与密度解耦；单位是 kg/s（1×10⁻⁴ = 0.1 g/s）。项目里曾把 0.5–1.8 g/s 写成 0.5–1.8 kg/s 保存（差 1000 倍，见 BND-01） | 只改 Mass Flow Rate，表里去单位后写 0.0001 | Boundary Conditions → 点开 inlet 看 Mass Flow Rate；或用 Report Definition 读回实际质量流量 |
| `outlet` | pressure-outlet | Gauge Pressure = **0 Pa**；Operating Pressure = 101325 Pa（默认）；Backflow Total Temperature = 300 K；Backflow Direction = Normal to Boundary | 出口是环境压力。操作压力 + 表压 = 绝对压力：101325 + 0 = 1 atm。ICP 算例反过来用了 Operating = 0、出口 = 10000 Pa 绝对压力（BND-02） | 改表压或操作压力都行，但只能改一个 | 读 `boundary_conditions` 或 Check Case 输出 |
| `wall`、`wall_hub` | wall | Heat Flux = **0 W/m²**（绝热），Stationary Wall，No-Slip | 首跑用绝热壁，能量只剩入口/出口两项，最容易验收。Part 2练习改为固定 350 K | Thermal 页改 Temperature 或 Heat Flux | 读 Thermal 页；或用壁面总热流报告核对 |
| `axis` | axis | 无参数 | 旋转轴；Fluent 自动处理 | — | Boundary Conditions 列表里类型必须显示 axis |

**压力出口回流**：本算例出口平均速度很小且允许回流；若出口出现回流，Fluent 会用 Backflow Total Temperature（300 K）给回流气体。项目里出口净流出 1.8 g/s 但反向流入 9.58 g/s、约 69% 面积回流（BND-04），说明净质量平衡好不代表回流不存在。第一次跑时留意残差/通量报告里 outlet 的 Reverse Flow 提示，不要直接勾选 “Prevent Reverse Flow” 把它盖住。

### 5. 求解方法（Solution → Methods）

| 项 | 基线取值 | 说明 |
|---|---|---|
| Pressure-Velocity Coupling | **SIMPLE** 起步；稳定后对比 **Coupled** | SIMPLE：压力修正顺序求解，靠欠松弛稳住非线性，省内存，低速内流常用。SIMPLEC：压力-速度耦合更紧，通常收敛更快，但遇到强源项或强物性变化可能更脆。Coupled：动量与压力联立，鲁棒、适合强耦合（强热源、密度比大、燃烧/等离子体），每步内存与耗时更高。项目实机证据：同一控制器下 SIMPLE 跑 15000 步末窗波动仍不达标，换 Coupled 后达标；单纯换梯度格式无效——但这是带强热源闭环的 ICP 工况，**不是本节小算例的通用最优** |
| Gradient | Least Squares Cell Based | 默认，够用 |
| Pressure | Second Order | 比 Standard 略贵；先 Standard 也能跑 |
| Momentum | Second Order Upwind | 先用 First Order 看收敛，再切 Second Order 对比（Part 2 第 7 小节练习） |
| Energy | Second Order Upwind | 同上 |
| 松弛因子 | 保持默认（压力 0.3、动量 0.7、能量 1.0） | SIMPLE 下默认一般能收敛。若残差振荡，先把动量降到 0.5、能量降到 0.8 试。项目经验：Coupled + 能量欠松弛 0.5 把某次切换瞬时温升尖峰从 464 K 压到 278 K——欠松弛是“压晃”，不能把物理错误压对 |
| Pseudo Transient | 本节**不开** | 伪瞬态给每个单元加伪时间步，帮定常求解走大步，常用于可压缩/复杂流动；它不是时间精确瞬态。若你开了它，验收时最后几十步应关掉再确认定常结果不漂 |

### 6. 监视器、报告定义与初始化

#### 6.1 残差（Solution → Monitors → Residual）

- 勾选 continuity、x-velocity、y-velocity、energy；绝对值判据 continuity/x/y 设 1×10⁻⁵、energy 1×10⁻⁷（只是参考线）。
- **关掉自动停机**：把 “Check Convergence / Convergence Criteria” 的迭代停止条件去掉，或直接设定固定迭代步数（如 500 步）。项目里吃过亏：存档 case 带着旧收敛判据，请求 100 步只跑了 11 步就报 “solution is converged”（ENV-08）。

#### 6.2 报告定义（Solution → Report Definitions）

| 名称 | 类型 | 对象 | 期望读回 |
|---|---|---|---|
| `mdot_in` | Surface Report → Mass Flow Rate | inlet | +1.000×10⁻⁴ kg/s |
| `mdot_out` | Surface Report → Mass Flow Rate | outlet | 约 +1.000×10⁻⁴ kg/s（符号按 Fluent 约定） |
| `T_out_bulk` | Surface Report → Mass-Weighted Average → Temperature | outlet | 约 796.8 K（绝热、50 W 时） |
| `q_wall` | Surface Report → Total Heat Transfer Rate | wall、wall_hub | 约 0 W（绝热） |
| `T_max` | Volume Report → Maximum → Temperature | 整个流体 | 略高于 T_out_bulk 或接近，看流场分布 |

建好后到 Solution → Monitors → **Report Files** 里新建一个文件（如 `minimal_history.out`），把上面几个 Report Definition 都加进去，Frequency = 1。注意 PyFluent 里 Report Definitions 在 `solution.report_definitions`，而 Report File 在 `solution.monitor.report_files`（AUTO-05）。

#### 6.3 初始化（Solution → Initialization）

1. 选 **Standard Initialization**；Reference Frame 选 Relative to Cell Zone。
2. 点 **Compute from → inlet**：压力、温度、速度按入口给（T = 300 K）。
3. 点 **Initialize**。检查 Console 里没有负温/除零警告。
4. 也可以比较 **Hybrid Initialization**（先跑约 10 步势流解）；若报 hybrid_initialize 不可用会自动退化 STANDARD，日志里要看清楚。

#### 6.4 保存并跑第一段

- File → Write → Case & Data，命名 `minimal_simple.cas.h5` / `.dat.h5`。
- Solution → Run Calculation：Number of Iterations = **500**（先跑 200 也行），点 Calculate。

### 7. 一次只改一个变量

**基线（B0）**：SIMPLE + Second Order Upwind（压力用 Second Order 或 Standard 均可，记下来）+ 绝热壁 + 默认松弛 + 500 步。
记录：残差曲线最终量级、`mdot_in`/`mdot_out`、`T_out_bulk`、`q_wall`、迭代耗时、收敛所需步数。

**变体 1（V1）**：只把 Momentum/Energy 的离散格式改成 First Order Upwind，其余不动。预期：更容易收敛、残差更低，但数值扩散更大，出口温度分布更“糊”，总能量仍应守恒（T_bulk 差异通常很小）。如果 T_bulk 差很多，先查报告对象是不是同一个截面或温度口径（质量加权 vs 面积加权）。

**变体 2（V2）**：只把 Pressure-Velocity Coupling 改成 Coupled（保持二阶迎风）。预期：迭代更快或每步更贵，残差曲线形状变化；最终同一物理解应一致。

**变体 3（V3，练习在 Part 3 做）**：入口流量翻倍到 2×10⁻⁴ kg/s，其他不变；预期 ΔT 减半（≈ 248 K），出口 ≈ 548 K。

> 每次只改一项，并另存 case/data 文件名。不要在同一份 case 里改一堆参数然后“结果变了”——那时你分不清是谁的影响。

---

## Part 3｜首跑验收：残差、压降、质量与能量平衡（First-Run Check）

> 状态：**设计值，未实机逐屏复验**；验收指标的计算公式与量级已在 `scripts/units_energy.py` 里用解析方法核对。

跑完 500 步不叫“算好了”。这一段给你一张验收单：每一项都能在 Fluent 里读到一个数，并且知道它应该是多少。

### 1. 基线（B0）应看到的数

无 UDF、无热源、绝热壁、入口 300 K、ṁ = 1.0×10⁻⁴ kg/s：

| 检查项 | 在哪读 | 期望值（解析/量级） | 通过标准 |
|---|---|---|---|
| 质量平衡 | `mdot_in` 与 `mdot_out` 报告定义，或 Reports → Fluxes → Mass Flow Rate | 两者大小都 ≈ 1.000×10⁻⁴ kg/s，方向相反 | 相对不平衡 \|ṁ_in + ṁ_out\|/ṁ_in < 0.1%（层流定常通常在 10⁻⁸ 量级） |
| 能量：出口温度 | `T_out_bulk`（质量加权平均） | **300.0 K**（没有热源、绝热壁） | 与 300 K 差 < 0.1 K；差得多说明有源项/壁条件没设对 |
| 壁面热流 | `q_wall` | ≈ 0 W | \|q_wall\| 远小于 1 W（相对于后面 50 W 热源） |
| 残差 | Console / Residual 面板 | 连续性、x/y 速度、能量都降至 10⁻⁵～10⁻⁷ 并平稳 | 曲线平稳不振荡；若停在高位，先查边界/材料/单位 |
| 压降 | 入口与出口的面平均静压差 | 几十毫开帕量级（约 0.01–0.1 Pa；环缝射流+沿程摩擦，量级估算见 `units_energy.py`） | 为负（沿流向压力下降）或接近 0；数量级合理即可，不必追小数 |
| 流出温度均匀性 | `T_max` − `T_min`（Volume Maximum/Minimum） | 接近 0 K（无热源） | 若差很多，看是不是初始化温度没给 300 K 或材料物性单位错 |
| 通量报告 | Reports → Fluxes → Mass Flow Rate → 勾选 inlet、outlet | 净通量 ≈ 0 | 与报告定义一致 |

> 压降很小是因为速度只有 ~0.09 m/s。读数时把报告显示的有效数字调多，或者直接用 `minimal_history.out` 里的科学计数法，不要看到 “0” 就以为读出失败。

### 2. 怎么读、怎么导出

1. **Report Files**：Solution → Monitors → Report Files → 打开 `minimal_history.out`（默认在 Fluent 工作目录），每行一个迭代；Excel / Python 都能读。先看列名再读数值。
2. **Report Definitions 面板**：点某个定义 → 右键 → Print to Console，得到当前迭代的瞬时值。
3. **Plots**：Solution → Monitors → Report Plots 可按迭代画曲线，用来观察是否平稳。
4. **导出流场**：File → Export → Solution Data → ASCII，选 Surface（如 outlet、wall、axis 或一条径向/轴向线），选 Cell Center 或 Vertex，勾选要导出的变量（Temperature、Pressure、Velocity），得到 `.out` 文本，用 Python / Excel 画图。需要按截面做定量比较时，先核对坐标和单位（Fluent 导出默认是 m；项目里的 `c90.csv` 把位置乘 1000 存成了 mm）。
5. **脚本读回**：`scripts/pyfluent_readback_template.py` 演示了只读连接后列出边界、读报告定义与迭代状态；它在本仓库只做过语法检查，未在实机会话上执行（见 [自动化](../automation/04-用MCP核验会话-verify-with-mcp.md)）。

### 3. 用一条式子算能量账

绝热壁、单一流体区、无热源：

```text
E_in  = ṁ_in · c_p · T_in
E_out = ṁ_out · c_p · T_out_bulk
相对能量差 = |E_out − E_in| / (ṁ_in · c_p · T_in)
```

对带热源（Part 4）的算例：

```text
Q_expected = ṁ · c_p · (T_out_bulk − T_in) − Q_wall（壁面吸收为正）
```

基线里 T_in = T_out_bulk = 300 K → 能量差理论上为 0，比值看分母别用 0。用 `scripts/energy_balance.py` 可以直接算：

```powershell
python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 300 --q-wall 0
python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 796.8 --q-wall 0
```

第二条会告诉你：温升 496.8 K 对应 50.0 W 加热量。Part 4挂上 UDF 后，出口温度应该往这个数走。

### 4. 网格敏感性（练习 1）

用Part 1“竖直边 20 等分”的粗网格（约 2,000 单元）再跑一遍相同设置，对比：

| 对比量 | 细网格（40） | 粗网格（20） | 怎么判断 |
|---|---|---|---|
| `T_out_bulk` | 300.0 K | 300.0 K | 绝热无源，理论上都不变 |
| 入口/出口面平均静压差 | 记录 | 记录 | 两种网格差多少？若差 > 10–20%，说明轴向/径向分辨率对压降还不够，至少要把结果标成“网格未检验” |
| 残差与步数 | 记录 | 记录 | — |

### 5. 流量翻倍（练习 2）

只把入口 Mass Flow Rate 从 1×10⁻⁴ 改成 **2×10⁻⁴ kg/s**，其余不动，重跑 500 步。

- 预期：Re 翻倍（≈ 238，仍层流），ΔT 仍是 0（基线无热源），出口温度仍 ≈ 300 K，压降约变为 4 倍量级（u 翻倍 → 动压 ×4；层流摩擦系数 ∝ 1/Re 又减半，净效应约 ×2～×4 之间，记录你的数）。
- 这一步是在提醒：**本节基线没有热源，你改流量只会在Part 4挂上 UDF 后看到温度变化**。所以先做流量翻倍、记下基线流场，再进入Part 4。

### 6. 常见失败

| 现象 | 先查 | 对应卡片 |
|---|---|---|
| 残差停在 10⁻¹ 不降 | 是不是忘了 Initialize；入口温度/流量单位；axis 类型 | CONV-01、GEO-01 |
| `mdot_out` 与 `mdot_in` 差 10 倍/1000 倍 | 单位：g/s 写成了 kg/s | BND-01 |
| 残差降但 T_out 高达几千 K | 材料 c_p 或温度单位错；初始化温度没设 | BND-02 |
| 请求 500 步只跑了 11 步 | 存档 case 带了旧收敛判据 | ENV-08 |
| 出口报 Reverse Flow 警告 | 出口位置离回流区太近，或速度太低；检查回流温度设置 | BND-04 |
| 一切“完全一样” | 没点 Initialize / 没换文件 / 改了但没保存 | CONV-05 |

---

## Part 4｜在最小算例上挂第一个教学 UDF（UDF Source Term）

> 状态：**代码为设计示例，已做静态检查；未在 Fluent 里实际编译/迭代**。编译步骤来自 Fluent 2024 R2 界面与本项目实机踩坑记录。

实验 B 的目标：在 [Part 1–3](从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md) 的同一最小算例里，编译并挂上一个**常量体积热源** UDF，用能量平衡验证“源项真的是 50 W”，然后再看 `DEFINE_ADJUST` 怎么把每步的积分功率写进 CSV。

### 1. 先想清楚：在 Fluent 里加的是体积热源

Fluent 的能量源项 `DEFINE_SOURCE` 返回的是 **每单位体积的功率 W/m³**，不是总功率 W。

| 量 | 值 | 计算 |
|---|---|---|
| 流体域物理体积 | 2.51327×10⁻⁴ m³ | πR²L = π × 0.02² × 0.2 |
| 目标总功率 Q | **50 W** | 便于手算 |
| 体积热源 q‴ | **198943.6789 W/m³** | 50 / 2.51327×10⁻⁴ |
| 出口温度（绝热） | 300 + 50/(1×10⁻⁴×1006.43) = **796.8 K** | 质量平均温度 |

### 2. 编译与加载（Windows + Fluent 2024 R2）

文件在 [`examples/minimal-axisymmetric/udf/lesson_source.c`](../../examples/minimal-axisymmetric/udf/lesson_source.c)，只有 8 行有效代码：

```c
#include "udf.h"
#define HEAT_PER_VOLUME 198943.6789
DEFINE_SOURCE(lesson_heat_source, c, t, dS, eqn)
{
    dS[eqn] = 0.0;
    return HEAT_PER_VOLUME;
}
```

逐项解释：

| 行 | 含义 | 改错会怎样 |
|---|---|---|
| `#include "udf.h"` | Fluent UDF 头文件；不要改成 `stdio.h` 代替 | 编译报 `real`/`DEFINE_SOURCE` 未定义 |
| `#define HEAT_PER_VOLUME ...` | 唯一需要改的参数，单位 W/m³ | 写成 198.9 会少三个数量级，出口仍 300 K（“功率到了但温度几乎没变”的反面：功率根本没到） |
| `DEFINE_SOURCE(名字, c, t, dS, eqn)` | 注册一个源项宏；`c` 是单元、`t` 是线程、`dS` 是线性化数组、`eqn` 是方程号 | 名字要和 GUI 里选的一致；宏名不要和别的库重名 |
| `dS[eqn] = 0.0;` | 源项对求解变量的导数。常量热源导数为 0；若 `dS > 0` 会把隐式求解推向不稳定（UDF-01） | 不赋值时是未初始化内存，轻则收敛慢重则发散 |
| `return HEAT_PER_VOLUME;` | 返回体积热源 | 返回总功率 50 → 实际只加了 50/体积 的反比，温升极小 |

加载步骤（二选一）：

**A. 在一个已读好边界的最小算例里编译加载**

1. 把 `lesson_source.c` 复制到算例的**全英文工作目录**，与 `.cas.h5` 同目录；用记事本/VS Code 打开确认编码为 **UTF-8（无 BOM 的纯 ASCII）或 UTF-8 with BOM**，本例没有中文注释所以最安全。
2. Fluent 左侧 → User-Defined → Functions → **Compiled** → Add → 选中 `lesson_source.c` → **Build**（弹窗询问用哪个编译器时，选 Fluent 自带的 MSVC 配置；若本机没有 VS Build Tools 会失败，先装 Visual Studio Build Tools 的 C++ 组件）。
3. Build 成功后再点 **Load**。Console 会打印库名与函数清单。
4. **检查日志**：打开工作目录里的 `fluent-*.trn`，搜索 `udf_names`、`libudf`、`error`、`Lesson`。命令被接受不等于编译成功——C 错误只出现在 `.trn` 里（ENV-05）。确认 `libudf\win64\3ddp_node\libudf.dll` 之类文件的时间戳是刚才，而不是昨天（ENV-06）。
5. 若之前扫过 `libudf`：算例里记录的是旧库的路径，编译失败时 Fluent 可能悄悄载入旧 DLL；换目录时不要复制 `libudf/`，在新目录重新 Build（ENV-04）。

**B. 让 Fluent 读 case 时自动编译**

删掉算例目录里旧的 `libudf/`，把 `.c` 与 case 放一起，再 File → Read → Case。Fluent 会自动编译同目录的 UDF。项目里实机观察到：Build 时出现 “Visual Studio 未检测到” 的提示，但 Fluent 仍成功自动构建并加载（C90 报告）。所以提示归提示，**以 `.trn` 的函数清单和 DLL 时间戳为准**。

### 3. 挂到能量方程

1. Setup → Cell Zone Conditions → 选中流体区 → Edit。
2. 勾选 **Source Terms** → Edit → 找到 Energy 的源项数量，加 1 项 → 下拉里应出现 `lesson_heat_source::libudf`（若没有，回第 2 步检查 Load 是否成功）。
3. 确认选择，点 Apply/OK。读回：重新打开这个面板，确认源项名称还在——只点过一次不算挂上。
4. 检查其他源（动量、湍流等）都是 0；多个源同时存在时要在日志里分得清谁在起作用（UDF-05）。

### 4. 运行与验收

初始化（Standard → from inlet，T = 300 K）后迭代 500 步。期望：

| 检查项 | 期望 | 怎么读 |
|---|---|---|
| 出口质量平均温度 `T_out_bulk` | **≈ 796.8 K**（允许几十 K 的离散/未完全收敛偏差；首跑看趋势） | 报告定义 |
| 出口温度最大值/最小值 | 轴附近与近壁应接近，入口段有发展段 | Volume Max/Min 或导出 outlet 线 |
| 质量平衡 | 与Part 3相同，≈ 10⁻⁴ kg/s | `mdot_in`、`mdot_out` |
| 壁面热流 | ≈ 0 W | `q_wall` |
| 能量闭合 | \|ṁc_p(T_out − 300) − 50 W\| / 50 W < 1% | `python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out <你的读数> --q-wall 0 --q-source 50` |
| 残差 | 能量残差能降到 10⁻⁶ 量级 | Console |

**如果出口仍是 300 K**：先按顺序查——UDF 是否真的挂在 Energy 而不是 Momentum（UDF-06）；体热源宏是否被选到；单位是不是 W/m³；迭代是否只跑了 1 步；是否其实读的是另一个 case 文件。

### 5. 加一个 DEFINE_ADJUST：让 UDF 自己报告积分功率

文件：[`examples/minimal-axisymmetric/udf/lesson_power_monitor.c`](../../examples/minimal-axisymmetric/udf/lesson_power_monitor.c)。它做三件事：遍历流体单元 → 用 **2π·C_VOLUME** 还原物理体积并累加 q‴·dV → 每步把结果打印到 Console 并追加到 `lesson_power.csv`。

```c
#include "udf.h"
#include <stdio.h>
#define HEAT_PER_VOLUME 198943.6789
#define TWO_PI 6.283185307179586

DEFINE_ADJUST(lesson_integrate_power, d)
{
#if !RP_HOST
    Thread *t;
    cell_t c;
    real dv;
    double power = 0.0, vol = 0.0;
    static int call_count = 0;

    thread_loop_c(t, d)
    {
        if (!FLUID_THREAD_P(t)) continue;
        begin_c_loop_int(c, t)
        {
            dv = TWO_PI * C_VOLUME(c, t);
            vol += dv;
            power += HEAT_PER_VOLUME * dv;
        }
        end_c_loop_int(c, t)
    }
    call_count++;
    {
        FILE *fp = fopen("lesson_power.csv", "a");
        if (fp != NULL)
        {
            if (ftell(fp) == 0) fprintf(fp, "call,volume_m3,power_W\n");
            fprintf(fp, "%d,%.9e,%.6f\n", call_count, vol, power);
            fclose(fp);
        }
    }
    if (call_count == 1 || call_count % 50 == 0)
        Message0("[lesson] V=%.6e m3  P=%.6f W\n", vol, power);
#endif
}
```

要点（这些也正是 ICP 主 UDF 里踩过的坑）：

- **2π**：2D 轴对称里 UDF 拿到的 `C_VOLUME` 是全周体积除以 2π（每弧度量），自己积分时必须乘回 2π（UDF-08）。Fluent 求解器与原生报告会自动乘，不用你重复乘；但你在 UDF 里再乘一次就成了 2π 倍。
- **`begin_c_loop_int`**：并行时 `begin_c_loop` 会把 ghost 单元重复算进去，必须用 `_int`（UDF-09）；本算例单进程也照规范写。
- **`#if !RP_HOST`**：host 进程不做计算，不写文件（UDF-10）。
- **`fopen/fprintf/fclose` 每步开关**：常驻句柄不 flush 会看不到实时日志（UDF-11）。
- 挂载：User-Defined → Function Hooks → Adjust → 添加 `lesson_integrate_power::libudf`。它只是“读和记”，不修改任何场量。
- 验证：`lesson_power.csv` 第一行之后每行 power 应 ≈ **50.0 W**，volume ≈ **2.51327×10⁻⁴ m³**。这两个数不依赖流场，只依赖网格体积与常量——如果不对，立刻停，不要往下跑 ICP。

这个监控与主 UDF 的 `monitor90()` 是同一个思想：每步把原始热源（P7）、实际施加源（P20）、独立体积分都写出来，互相核对（CONV-06）。

### 6. 必知坑：首迭代读 `C_UDSI_G` 会野指针（SIGSEGV）

本例的常量热源和上面的监控都不读 UDS 梯度，所以不会遇到；但 Part 5 的 ICP 主 UDF 会在 `DEFINE_ADJUST` 里读 `C_UDSI_G(c,t,i)`，这里有一个**一跑就崩**的坑：

- **现象**：Fluent 刚点迭代/刚开始计算就闪退或进程崩溃（Windows 弹 `SIGSEGV`/异常退出），`.trn` 里没有像样的 C 编译错误，调用栈停在 `Flow_Iterate → solver_update`。很容易误以为是网格、UDF 编译或内存不够。
- **原因**：第一次进入 `DEFINE_ADJUST` 时，Fluent 还没有为 UDS 梯度分配求解器存储；此时 `C_UDSI_G(c,t,i)` 宏取到的是**未分配/野指针**，一解引用就崩。用 `if (ptr != NULL)` 或 `printf` 试探也救不了，因为问题发生在宏取存储那一步。
- **正确做法**：先用 `SV_UDSI_G(uds)` 拿到存储变量，再用 `SV_ALLOCATED_P(t, sv)` 判断该线程上是否已分配；未分配就返回 0，已分配再通过 `C_STORAGE_R_NV(c,t,sv)` 取梯度。v1.3.0 主 UDF 的 `safe_udsg()` 就是这样写的：

```c
static real safe_udsg(cell_t c, Thread *t, int uds, int dir)
{
#if !RP_HOST
    Svar sv;
    real *g;
    if (t == NULL) return 0.0;
    sv = SV_UDSI_G(uds);
    if (!SV_ALLOCATED_P(t, sv)) return 0.0;          /* 首迭代未分配：安全返回 0 */
    g = (real *)C_STORAGE_R_NV(c, t, sv);
    return (g != NULL) ? g[dir] : 0.0;
#else
    return 0.0;
#endif
}
```

- **为什么首迭代返回 0 可以接受**：`DEFINE_ADJUST` 在每个迭代步开始前调用；首步梯度还没算出来，本来就没有物理意义，先跳过/返回 0，等 Fluent 分配并算出梯度后自然取到真实值。**不要**直接写 `C_UDSI_G(c,t,i)`，也不要用“先跳过第一次”的临时补丁替代 `SV_ALLOCATED_P` 守卫——多 UDS、并行分区、重启等情况下分配时机可能不同。
- **验证**：挂上带 `safe_udsg()` 的 UDF 后，从 300 K 冷初始化短跑 2–5 步不崩溃、`.trn` 正常继续；再加日志确认后续步梯度已非零且数值合理。与普通 `dS[eqn]` 未初始化（只影响收敛/发散，不一定立刻崩）是两类不同的问题，排查时不要混为一谈。

### 7. 自己改参数

1. 把 `HEAT_PER_VOLUME` 改成 **397887.358**（总功率 100 W），重新 Build → Load → 重挂（**重新读回 Source Terms 面板**）→ 重跑。预期出口质量平均 ≈ 300 + 100/(0.100643) ≈ **1293.6 K**，`lesson_power.csv` 显示 ≈ 100 W。
2. 或者保持 50 W，把入口流量改成 2×10⁻⁴ kg/s。预期出口 ≈ **548.4 K**（ΔT 减半）。
3. 进阶：把壁面 `wall` 热条件从绝热改为固定 350 K，跑一遍，出口温度会比 796.8 K 略低——差值就是壁面带走的热。先别去拟合这个差值，只要观察到“温度降低且 `q_wall` 为正”即可。

改完记得：**每次 Build 后重新 Load，并在 GUI 里确认源项名称指向的是新库**；旧 DLL 不会自己更新（ENV-05）。

---

## Part 5｜ICP 参考工况与 Agent 接管（ICP Reference + Agent）

> 状态：C90 / v1.3.0 的参数与验收数字来自原项目**实机日志与存盘审计**（证据见 [历史证据表](../案例证据表-case-evidence.md)）；本仓库**不包含**它的 Case/Data，也不能声称仅凭本仓库就能复现原始结果。公开可重建的配方见 [examples/icp-reference](../../examples/icp-reference/README.md)。

Part 1–4你已经能自己建网格、设边界、挂热源并验收。现在看真实的 ICP 参考工况长什么样：它和最小算例的差别主要在**热源不是常量，而是电磁方程算出来再反馈给温度**，因此多了 UDS/UDM、C 代码求解器、强非线性和热启动限制。

### 1. 参考基准是什么

原科研库 `ICP-Plasma-Simulation-and-Power-Control-Toolkit` 的 `docs/CURRENT_STATUS.md`（截至 2026-12-18）给出的唯一推荐起点：

- **版本**：v1.3.0，试验 C90 / B01；带后腔体的 128 网格；Fluent 2024 R2，2ddp，**单计算进程**。
- **交付热态场**：1.8 g/s 热态起点（先读 `docs/C90_REPORT.md` 与 `cases/C90/README.md`）。
- **未验证**：冷启动、真实时间稳定性、并行、辐射、多温、化学。当前基线只用于简化模型的数值研究。

### 2. 工况与网格参数表

| 项 | 值 | 备注 |
|---|---|---|
| 气体 / 压力 | 空气，10 kPa | 操作压力 0 Pa，出口压力出口 10000 Pa（绝对） |
| 频率 | 1.76 MHz | UDF 里 `OM90 = 2π×1.76e6` |
| 名义功率 | 面板 90 kW × 1/3 = **30 kW** 沉积 | 论文 Yu 2014 用效率 0.30 即 27 kW，是**另一个工况**，不能混称 |
| 质量流量 | 1.8 g/s = **0.0018 kg/s** | 环缝入口，300 K |
| 几何 | 管半径 37.5 mm、管长 250 mm、腔半径 375 mm、总长 816 mm | 原报告核对过的尺寸；含后腔体 |
| 网格 | 128 带腔体网格，**12,222** 单元 | zone 10 线圈固体 97 单元；zone 11 外围绝缘固体 3,664 单元（10、11 固定 300 K）；zone 12 `zone_plasma` 流体 8,461 单元 |
| 边界 zone | 13 轴线；14/15 压力出口 / 质量入口；18/19 与 12 区相邻的流体侧壁面 | 见原 `cases/C90/README.md` |
| 初场要求 | 存盘场 Tmax ≈ 10,364 K；**不要初始化、不要 patch、不要开 UDS 输运、不要加额外热源** | UDF 硬性保护：峰值温度低于 4550 K 或高于 16000 K 直接 `[C90] STOP` |

> “30 kW”在本项目里至少可以指五种东西：90 kW 面板的 1/3、控制器报告功率 P7、实际施加的热源 P20、Fluent 原生 User Energy Source 报告、以及独立体积分/能量审计。它们必须分别核对（CONV-06）；不同版本里的“30 kW”也不是同一次运行。

### 3. UDF 在算什么（先看数据流，再看代码）

主 UDF（v1.3.0，313 行，两个 C 文件）把电磁求解器直接写进 `DEFINE_ADJUST`，每 8 步冻结一次电导率：

```text
温度 T → 查空气表 σ(T) → 组装轴对称复磁矢势 FEM（单位电流响应 A₁）
      → K = ½ω²∫σ|A₁|² dV → I_peak = √(30000 / K) → A = I_peak·A₁
      → Eθ = −iωA → q = ½σ|Eθ|² → 松弛 + 增幅限幅 → 实际热源 UDM20
      → 能量方程源项 energy_Joule；动量源项 z_potential_Vector / r_potential_Vector
```

- 两条 UDS 只存 A 的实部/虚部，**两个 UDS 输运方程都关闭**（否则 Fluent 会用自己的输运方程覆盖掉存进去的相量，见 UDF-12）。
- 23 个 UDM 的映射与逐函数解读见 [项目 UDF 逐函数讲解](../udf/02-项目UDF逐函数讲解-project-walkthrough.md)。
- 旧版 6 个 `source_uds*` 钩子保留只是为了能读入旧 case，全部返回 0。

### 4. 验收不能只看目标功率

C90 交付场的核对结果（原报告数字）：

| 检查 | 结果 |
|---|---|
| 末 1000 步漂移 | 峰值电流 531.036 → 530.854 A；Tmax 10,364.08 → 10,363.84 K；P7 与 P20 均为 30,000 W；局部热源差体积分最大 0.782 W |
| 场量复核 | 独立脚本用网格节点重建多边形体积，从存盘 σ、两条 UDS 重算焦耳热，与 UDM7、UDM20 三次积分均为 30,000 W |
| 线性系统复核 | SciPy 稀疏解重算 10,695 个内点，相量相对 L2 差 3.95×10⁻¹⁴ |
| 干净重启 | Restart01 重编译 500 步：末态 530.846 A、10,363.83 K，流体侧热量差 2.00 W |
| 暂停调功率 | Hold01：固定 530.8518 A 跑 400 步，P20 30,000.008–30,000.975 W；恢复自动 400 步回到 30,000 W、530.844 A，热量差 0.566 W |
| 流体域能量账 | 源 +30,000 W；出口 −15,225.31 W；入口 −685.08 W；壁/界面约 −14,082.05 W；净差 +7.554 W（约 0.0252%） |
| 回流 | 出口正向 11.379 g/s、反向 9.579 g/s、净流出 1.800 g/s；压力出口 28 个面、约 69.2% 面积回流 |
| 与文献 | 焦耳热峰位 x=63.82 mm、r=15.09 mm（距壁 22.41 mm），2019 实验热源峰距壁约 3.5 mm、2014 温度峰在轴上 x=84 mm；662 mm 轴温约 2411 K，实验约 5600 K——偏差未解决 |

### 5. 热启动、重启、冷启动是三件事

| 概念 | 做什么 | 证据 |
|---|---|---|
| 热启动（hot start） | 用已收敛的高温场（峰值 > 4550 K）接着算；C90 交付包就是这么用的 | B01 末态 Tmax 10,363.84 K |
| 重启/续算（restart） | 在新进程、新目录从存盘 case+data 继续迭代；重新编译 UDF，不初始化 | Restart01 独立重启 500 步通过 |
| 冷启动（cold start） | 从 300 K 标准初始化起算 | C01：300 K 空气电导率几乎为 0，程序又要求热态，首批 2 步即被保护拒绝；S01 用有限区域一次性 8000 K 种子回到基线附近，但初始化能量/密度记录不完整，不称物理点火成功 |

### 6. 用 Agent / MCP 接管：先只读，再动工作副本

推荐顺序（详细步骤、配置和模板见 [自动化三篇](../automation/04-用MCP核验会话-verify-with-mcp.md)）：

1. **认环境**：确认 `session_status` / `solver_status`；2D 还是 3D、Solver 还是 Meshing 会话、当前工作目录、已加载的 case。只控制自己启动或明确交给你的那个会话，不要去结束别的 Fluent。
2. **只读盘点**：读单元区条件与源项、UDS 数量与输运开关、UDF 钩子、材料、边界、报告定义、迭代数与残差。把这些读回值对照 Part 5 第 2 小节的表，任何一项不符就停。
3. **读交付场状态**：Tmax、I_peak、UDM20 积分、入口质量流量回读。注意“读回的成功”不代表“算对了”。
4. **在副本上做一个最小改动**：例如把目标功率从 30000 改成 27000（P01 做过），或只改一个报告定义。改完立刻读回。
5. **短跑一小段**（如 20–100 步）→ 导出 CSV → 核对 P7、P20、Tmax、入口流量与步数。确认源项没有归零、保护未触发后，才谈长跑。
6. **换网格前**先查 zone ID、单元计数、几何范围、输入哈希与 UDF 保护（GEO-02/03）。

### 7. 常见失败

- 打开 C90 却点了 Initialize → 温度变成 300 K → `[C90] STOP hot start required or overtemperature`。这不是点火失败，是保护逻辑在工作。
- 复制了旧 `libudf/` 或 case 里硬编码的旧源码路径 → 跑起来的是旧库。
- 开了 UDS 输运 → 存进去的相量被覆盖，功率看似“正常”但场不对。
- 只盯 P7=30,000 就宣布稳态 → 必须同时看 P20、原生能量源、独立积分与温度/电流漂移。
- 把 27 kW 论文工况与 30 kW 自有工况混着比较。

配置 Agent 与故障排查：[使用 Fluent MCP](../automation/02-配置FluentMCP-fluent-mcp-setup.md)；没有 MCP 时用 [PyFluent 模板](../../scripts/pyfluent_readback_template.py)。
