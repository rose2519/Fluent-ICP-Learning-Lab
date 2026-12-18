# 第 2 课：边界条件、材料与求解设置（实验 A 第 2 步）

> 状态：**设计值，未实机逐屏复验**。表中“为什么”来自 Fluent 2024 R2 的常规行为与本项目实机经验（会单独标出）。

本课沿用 [第 1 课](01-geometry-and-mesh.md) 的网格：x ∈ [0, 0.200] m，y ∈ [0, 0.020] m，环缝入口在 x = 0、y ∈ [0.010, 0.020]。

## 1. 先算三个数，再打开 Fluent

| 量 | 公式 | 结果 | 用途 |
|---|---|---|---|
| 入口环缝面积 | A = π(0.020² − 0.010²) | 9.4248×10⁻⁴ m² | 核对入口不是全截面 |
| 入口平均速度 | u = ṁ/(ρA) = 1×10⁻⁴/(1.2×9.4248×10⁻⁴) | 0.0884 m/s | 量级判断 |
| 入口雷诺数（用水力直径 D_h = 2(R−r_in) = 0.02 m） | Re = ρuD_h/μ | ≈ 119 | < 2300，层流假设自洽 |

结论：这是一个很慢的层流内流，不需要湍流模型；能量方程的温升由 **ṁ·c_p** 决定：

ΔT_bulk = Q / (ṁ·c_p) = 50 / (1×10⁻⁴ × 1006.43) = **496.8 K**（壁面绝热时出口质量平均温度应为 ≈ 796.8 K）。

## 2. 通用设置（General）

| 面板 | 选项 | 本算例 | 为什么 / 改工况时注意 |
|---|---|---|---|
| General → Type | Pressure-Based / Density-Based | Pressure-Based | 低速内流，压力基；ICP 算例（第 5 课）也是压力基定常 |
| General → Time | Steady / Transient | **Steady** | 先练定常；ICP 的“伪瞬态”是另一个概念（见第 5 节） |
| General → 2D Space | Planar / Axisymmetric / Axisymmetric Swirl | **Axisymmetric** | 选错成 Planar，y 方向就变成一块 20 mm 宽的平板，体积/流量全错。ICP 炬管用了带旋流选项但来流无预设旋流 |
| Gravity | 不开 | 关 | 浮力不是本课内容；开与不开结果应接近，但会多一个变量 |

菜单：左侧 Setup → General。设置完点 **Check** 旁边的 **Scale** 或看 Console 里读网格输出的 Domain Extents。

## 3. 模型与材料（Models / Materials）

| 项 | 位置 | 值 | 为什么 / 怎么读回 |
|---|---|---|---|
| Energy | Models → Energy | **On** | 有温度与热源。Fluent 读回时在 Models → Energy 对话框或 `models.energy` |
| Viscous | Models → Viscous | **Laminar** | Re ≈ 119；层流不收敛问题更少。**注意**：ICP 主线用 k–ε 设置（历史遗留），后来有层流试验失败（LON-03），层流不是“更简单所以一定更好” |
| Material | Materials → Fluid → air | 密度 1.2 kg/m³、c_p 1006.43 J/(kg·K)、k 0.0242 W/(m·K)、μ 1.7894×10⁻⁵ kg/(m·s) | 全部设成常数，先让能量账可手算。别用默认或 ideal-gas 后再来对账 |

材料面板在 Fluent 2024 R2：Setup → Materials → Fluid → 双击 air（或 Create/Edit）。改完在 material 列表里点开逐项看一遍——**“我改过”不算数，回读到的数才算数**。

## 4. 边界条件（Boundary Conditions）

| 边界 | 类型 | 设置 | 为什么 | 换工况改哪 | 怎么读回 |
|---|---|---|---|---|---|
| `inlet` | mass-flow-inlet | Mass Flow Rate = **1×10⁻⁴ kg/s**；Direction = Normal to Boundary；Supersonic/Initial Gauge Pressure = 0 Pa；Thermal → Total Temperature = **300 K** | 质量流量给总量，与密度解耦；单位是 kg/s（1×10⁻⁴ = 0.1 g/s）。项目里曾把 0.5–1.8 g/s 写成 0.5–1.8 kg/s 保存（差 1000 倍，见 BND-01） | 只改 Mass Flow Rate，表里去单位后写 0.0001 | Boundary Conditions → 点开 inlet 看 Mass Flow Rate；或用 Report Definition 读回实际质量流量 |
| `outlet` | pressure-outlet | Gauge Pressure = **0 Pa**；Operating Pressure = 101325 Pa（默认）；Backflow Total Temperature = 300 K；Backflow Direction = Normal to Boundary | 出口是环境压力。操作压力 + 表压 = 绝对压力：101325 + 0 = 1 atm。ICP 算例反过来用了 Operating = 0、出口 = 10000 Pa 绝对压力（BND-02） | 改表压或操作压力都行，但只能改一个 | 读 `boundary_conditions` 或 Check Case 输出 |
| `wall`、`wall_hub` | wall | Heat Flux = **0 W/m²**（绝热），Stationary Wall，No-Slip | 首跑用绝热壁，能量只剩入口/出口两项，最容易验收。第 2 课练习改为固定 350 K | Thermal 页改 Temperature 或 Heat Flux | 读 Thermal 页；或用壁面总热流报告核对 |
| `axis` | axis | 无参数 | 旋转轴；Fluent 自动处理 | — | Boundary Conditions 列表里类型必须显示 axis |

**压力出口回流**：本算例出口平均速度很小且允许回流；若出口出现回流，Fluent 会用 Backflow Total Temperature（300 K）给回流气体。项目里出口净流出 1.8 g/s 但反向流入 9.58 g/s、约 69% 面积回流（BND-04），说明净质量平衡好不代表回流不存在。第一次跑时留意残差/通量报告里 outlet 的 Reverse Flow 提示，不要直接勾选 “Prevent Reverse Flow” 把它盖住。

## 5. 求解方法（Solution → Methods）

| 项 | 基线取值 | 说明 |
|---|---|---|
| Pressure-Velocity Coupling | **SIMPLE** 起步；稳定后对比 **Coupled** | SIMPLE：压力修正顺序求解，靠欠松弛稳住非线性，省内存，低速内流常用。SIMPLEC：压力-速度耦合更紧，通常收敛更快，但遇到强源项或强物性变化可能更脆。Coupled：动量与压力联立，鲁棒、适合强耦合（强热源、密度比大、燃烧/等离子体），每步内存与耗时更高。项目实机证据：同一控制器下 SIMPLE 跑 15000 步末窗波动仍不达标，换 Coupled 后达标；单纯换梯度格式无效——但这是带强热源闭环的 ICP 工况，**不是本课小算例的通用最优** |
| Gradient | Least Squares Cell Based | 默认，够用 |
| Pressure | Second Order | 比 Standard 略贵；先 Standard 也能跑 |
| Momentum | Second Order Upwind | 先用 First Order 看收敛，再切 Second Order 对比（第 7 节练习） |
| Energy | Second Order Upwind | 同上 |
| 松弛因子 | 保持默认（压力 0.3、动量 0.7、能量 1.0） | SIMPLE 下默认一般能收敛。若残差振荡，先把动量降到 0.5、能量降到 0.8 试。项目经验：Coupled + 能量欠松弛 0.5 把某次切换瞬时温升尖峰从 464 K 压到 278 K——欠松弛是“压晃”，不能把物理错误压对 |
| Pseudo Transient | 本课**不开** | 伪瞬态给每个单元加伪时间步，帮定常求解走大步，常用于可压缩/复杂流动；它不是时间精确瞬态。若你开了它，验收时最后几十步应关掉再确认定常结果不漂 |

## 6. 监视器、报告定义与初始化

### 6.1 残差（Solution → Monitors → Residual）

- 勾选 continuity、x-velocity、y-velocity、energy；绝对值判据 continuity/x/y 设 1×10⁻⁵、energy 1×10⁻⁷（只是参考线）。
- **关掉自动停机**：把 “Check Convergence / Convergence Criteria” 的迭代停止条件去掉，或直接设定固定迭代步数（如 500 步）。项目里吃过亏：存档 case 带着旧收敛判据，请求 100 步只跑了 11 步就报 “solution is converged”（ENV-08）。

### 6.2 报告定义（Solution → Report Definitions）

| 名称 | 类型 | 对象 | 期望读回 |
|---|---|---|---|
| `mdot_in` | Surface Report → Mass Flow Rate | inlet | +1.000×10⁻⁴ kg/s |
| `mdot_out` | Surface Report → Mass Flow Rate | outlet | 约 +1.000×10⁻⁴ kg/s（符号按 Fluent 约定） |
| `T_out_bulk` | Surface Report → Mass-Weighted Average → Temperature | outlet | 约 796.8 K（绝热、50 W 时） |
| `q_wall` | Surface Report → Total Heat Transfer Rate | wall、wall_hub | 约 0 W（绝热） |
| `T_max` | Volume Report → Maximum → Temperature | 整个流体 | 略高于 T_out_bulk 或接近，看流场分布 |

建好后到 Solution → Monitors → **Report Files** 里新建一个文件（如 `minimal_history.out`），把上面几个 Report Definition 都加进去，Frequency = 1。注意 PyFluent 里 Report Definitions 在 `solution.report_definitions`，而 Report File 在 `solution.monitor.report_files`（AUTO-05）。

### 6.3 初始化（Solution → Initialization）

1. 选 **Standard Initialization**；Reference Frame 选 Relative to Cell Zone。
2. 点 **Compute from → inlet**：压力、温度、速度按入口给（T = 300 K）。
3. 点 **Initialize**。检查 Console 里没有负温/除零警告。
4. 也可以比较 **Hybrid Initialization**（先跑约 10 步势流解）；若报 hybrid_initialize 不可用会自动退化 STANDARD，日志里要看清楚。

### 6.4 保存并跑第一段

- File → Write → Case & Data，命名 `minimal_simple.cas.h5` / `.dat.h5`。
- Solution → Run Calculation：Number of Iterations = **500**（先跑 200 也行），点 Calculate。

## 7. 一次只改一个变量

**基线（B0）**：SIMPLE + Second Order Upwind（压力用 Second Order 或 Standard 均可，记下来）+ 绝热壁 + 默认松弛 + 500 步。
记录：残差曲线最终量级、`mdot_in`/`mdot_out`、`T_out_bulk`、`q_wall`、迭代耗时、收敛所需步数。

**变体 1（V1）**：只把 Momentum/Energy 的离散格式改成 First Order Upwind，其余不动。预期：更容易收敛、残差更低，但数值扩散更大，出口温度分布更“糊”，总能量仍应守恒（T_bulk 差异通常很小）。如果 T_bulk 差很多，先查报告对象是不是同一个截面或温度口径（质量加权 vs 面积加权）。

**变体 2（V2）**：只把 Pressure-Velocity Coupling 改成 Coupled（保持二阶迎风）。预期：迭代更快或每步更贵，残差曲线形状变化；最终同一物理解应一致。

**变体 3（V3，练习在 [第 3 课](03-first-run-check.md) 做）**：入口流量翻倍到 2×10⁻⁴ kg/s，其他不变；预期 ΔT 减半（≈ 248 K），出口 ≈ 548 K。

> 每次只改一项，并另存 case/data 文件名。不要在同一份 case 里改一堆参数然后“结果变了”——那时你分不清是谁的影响。

下一课：[第 3 课 首跑验收：残差、压降、质量与能量平衡](03-first-run-check.md)