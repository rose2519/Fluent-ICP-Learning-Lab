# 项目 UDF 逐函数讲解（v1.3.0 · C90）

> 对应源码：`ICP-Plasma-Simulation-and-Power-Control-Toolkit` 仓库 tag **v1.3.0** 的 `src/udf/main_udf.c`（313 行）与 `src/udf/air_property_0_1atm.c`。本仓库不复制这两份文件；下面按函数讲“解决什么问题、输入输出与单位、何时被谁调用、读写什么、怎么核对、改错会怎样”。源码如有更新，以旧仓库为准。

## 1. 它和传统 UDF 不一样的地方

大多数教材里的 ICP UDF 是“查表电导率 → 算 q=½σω²|A|² → 返回源项”，磁矢势 A 由 Fluent 的 UDS 输运方程解。v1.3.0 反过来：

- **A 不是 Fluent 解的**。UDF 自己在内部 FEM 网格上解复磁矢势方程，把结果插值写进两条 UDS（仅作为存储/云图）。
- 两个 UDS 输运方程在 GUI 里**关闭**，6 个 `source_uds*` 钩子恒返回 0。
- 每 8 步冻结一次 σ(T)，用单位峰值电流响应 A₁ 算功率系数 K，再直接令 I = √(P_target/K)，所以只要 σ 不变，一步就把功率钉在 30 kW。

数据流（图由 `scripts/make_figures.py` 生成）：

![UDF 数据流](../assets/udf_dataflow.svg)

## 2. 全局常量与状态

| 名称 | 值 | 含义 / 单位 |
|---|---|---|
| `OM90` | 2π×1.76×10⁶ rad/s | 角频率 ω |
| `MU90` | 4π×10⁻⁷ H/m | 真空磁导率 μ₀ |
| `P90` | 30000.0 W | 目标沉积功率 |
| `EVERY` | 8 | 每隔几步刷新一次电磁 |
| `EM_RELAX` | 0.35 | 实际热源向原始 q 的松弛权重 |
| `Q_GROWTH` | 1.12 | 单步热源增幅上限系数（另有绝对项 +2×10⁵ W/m³） |
| `ZP/ZC/ZA` | 12/10/11 | 流体 / 线圈固体 / 绝缘固体 zone ID（硬编码，换网格即失效） |
| `NX/NR/NN` | 220/96/21120 | 内部 FEM 网格节点与单元数（与 Fluent 网格无关） |
| `mat/vec` | 复对称带状矩阵与右端项 | 高斯消元用的静态数组，约 `NN×NR×16 B` ≈ 32 MB |

## 3. 逐函数表

| 函数（行号） | 解决什么问题 | 输入 → 输出 | 谁在何时调用 | 读写 | 改错/出错的症状 |
|---|---|---|---|---|---|
| `fail90`（32） | 统一故障出口：打印 `[C90] STOP …` 并置 `bad90=1` | 字符串 → 无 | 各处保护检查 | `bad90` | 置 `bad90` 后 `my_adjust` 直接返回、源项返回 0；**Fluent 不会自己停**，要人看日志/CSV（ENV-15） |
| `span`（35） | 在网格向量里塞一段均匀节点 | 起点、终点、段数 | `grid90` | `xx[]`、`rr[]` | 段数错会越界写静态数组 |
| `grid90`（40） | 生成内部 FEM 网格：x ∈ [−0.12, 0.96] m（线圈外区+后腔体），r ∈ [0, 0.48] m，局部加密 | 无 | 每次 `refresh90` 仅第一次（`ready90==0`） | `xx`、`rr`、`nx`、`nr`、`nb`、`n` | 改 NX/NR 要与 `NN` 同步；网格边界必须包住 Fluent 域（x 0–0.816 m、r≤0.405 m），否则插值越界被当 0 |
| `idx`/`locate90`/`weights90`（51–63） | 把 Fluent 单元中心 (x,r) 映射到 FEM 网格单元，算双线性权重 | 坐标 → 4 个权重 | `deposit90`、`sample90` | 只读网格 | `x[0]`、`x[1]` 单位是米；把 mm 当 m 会全部落在第一个单元 |
| `deposit90`（64） | 把质量（体积 dV 或 σ·dV）按双线性权重分摊到 4 个 FEM 节点；r=0 节点丢弃（乘以 r 的弱式在轴线上自然为 0） | `x`、`mass` → `dst[]` | `refresh90` | 累加 `drive[]`/`shield[]` | 不做这一步，线圈激励/电导率分布进不了 FEM |
| `solve90`（71） | 组装并求解轴对称复磁矢势弱式：`−div(r∇A) + A/r + i μ₀ ω r σ A = μ₀ r J₁`（质量集中、轴与远边界 A=0），带主元求逆的复对称带状消元，不取共轭 | 无 → 成功 1 / 奇异 0 | `refresh90` | 读 `shield[]`、`drive[]`；写 `vec[]` | `unit` 与实验/独立 SciPy 解对不上先查边界；相量是**峰值**不是有效值（差 √2，功率差 2 倍）；奇异时 `[C90] STOP EM linear solve` |
| `get90`（119） | 取 FEM 解，越界返回 0 | 节点下标 → 复数 | `sample90` | 只读 `vec` | 无 |
| `sample90`（124） | 把 FEM 节的 (a,b) 及 ∂/∂x、∂/∂r 导数双线性插值到 Fluent 单元，写入 UDS 与 UDM | 单元 `c`、线程 `t` | `refresh90` 的节点循环 | 写 `C_UDSI(c,t,0/1)`、UDM1–4 | 导数在轴线上用 `A/r` 的极限处理；导数错会让洛伦兹力方向反或爆炸 |
| `refresh90`（144） | 电磁“大刷新”：保护检查 → 收集 σ 与线圈激励 → 解 FEM → 归一化到单位电流 → 算 K、I、q、洛伦兹力 → 填满所有 UDM | `Domain *d` → 成功 1/失败 0 | `DEFINE_ADJUST` 每 8 步 | 读写 UDS、UDM 0–19、`current90`、`unit90`、`ready90`、`bad90` | 见第 4 节保护清单 |
| `monitor90`（217） | 每步：对原始 q 做 0.35 松弛 + 1.12 增幅限幅得到实际热源（写 UDM20），同时积分 P7/P20/误差、统计峰温/最大正向轴速/热源位置/温度>4550 K 份额/前 150 mm 份额，循环进/出口面算质量流量与出流焓，追加 `c90.csv` | `Domain*, it` → 无 | `DEFINE_ADJUST` 每步 | 读写 UDM7、UDM20、`c90.csv` | `fopen` 失败 → `[C90] STOP log file`；`dv=2π·C_VOLUME` 少乘 2π 功率差 6.28 倍 |
| `my_adjust`（259） | 迭代入口调度器：`bad90`/数据未就绪/同一迭代号重复调用时直接返回；每 8 步刷新；步数自增并记日志 | Fluent 回调 | 每次迭代开始 | `last90`、`step90` | 把 `step90++` 放到刷新失败分支外会记录无效步；每个迭代应该只执行一次 |
| `icp_reset`（269） | 清空静态状态，便于同一会话内重启计算 | 无 | 手动 `icp_reset::libudf` | 静态变量 | 换 case 不重置会带着上一份 case 的 `ready90`/场 |
| `icp_hold_current`（275） | 固定电流模式：目标仍计算但不覆盖 `current90` | 无 | 手动/journal | `fixed90=1` | 只在 `ready90` 后生效；`c90.csv` 的 `fixed` 列变 1 可核对 |
| `icp_resume`（281） | 恢复自动调功率 | 无 | 手动/journal | `fixed90=0` | 恢复后看功率是否回到 30,000 W |
| `frozen90`（287） | 源项公共实现：`dS=0`；仅当正常就绪且线程是 ZP 时返回指定 UDM 槽位，否则 0 | `c,t,slot` → W/m³ 或 N/m³ | 3 个物理 `DEFINE_SOURCE`（`energy_Joule`、`z/r_potential_Vector`） | 只读 UDM | 非流体区返回 0；`bad90` 后返回 0（源项“归零”而 Fluent 继续跑） |
| `energy_Joule`（294） | 能量方程热源，返回 **UDM20**（实际施加热源，非原始 q） | 同上 | 能量方程每单元 | 读 UDM20 | P7 正常但温度不升？先看 UDM20 是否被限幅到很小 |
| `z_potential_Vector`（296） | x 动量源，返回 UDM9（FAX，轴向洛伦兹力密度 N/m³） | 同上 | x 动量方程 | 读 UDM9 | 名字里带“potential”是历史遗留，别误以为是电势 |
| `r_potential_Vector`（298） | 径向动量源，返回 UDM8（FRAD） | 同上 | 径向动量方程 | 读 UDM8 | 轴对称径向动量源单位为 N/m³ |
| `source_uds0/1_plasma/air/coil`（302–313，共 6 个） | 仅为兼容旧 case 的挂接名，恒返回 0（不走 `frozen90`） | — | 若旧 case 还挂着 | 无 | 如果你在 GUI 里打开 UDS 输运，这两个返回 0 但 Fluent 自己的输运方程会覆盖存盘相量，等于白算（UDF-12） |

## 4. `refresh90` 的保护清单（换网格/改设置必读）

任一条不满足就 `[C90] STOP`：

| 检查 | 判据 | 说明 |
|---|---|---|
| 精度/维数/存储 | `sizeof(real)==8`、`ND_ND==2`、`n_uds>=2`、`n_udm>=23` | 必须 2ddp；UDS/UDM 数量不能少 |
| 并行 | 计算节点数 `==1` | 只允许单计算进程 |
| zone 与存储 | zone 10/11 必须是固体、zone 12 必须是流体，且都有 UDM/UDS 存储 | 换网格后 zone 类型被重命名/改编号就会停 |
| 几何范围 | x∈[−1e-6, 0.83) m，r∈(0, 0.409) m，体积>0 | 按 128 带腔体网格硬编码；直接读裸网格（边界类型未改）也会停 |
| 单元计数 | 线圈 97、绝缘 3664、流体 8461 | 与原 128 网格完全一致；网格加密后要同步改动或重新评估 |
| 进气量 | 线圈体积项 `vol ∈ [1.45e-4, 1.55e-4]` | 单位是每弧度体积积分 |
| 电导率 | `0<=σ<1e6` | 查表返回值异常（NaN/负）直接停 |
| 温度窗口 | 4550 K ≤ max(T) ≤ 16000 K | 冷启动会被“hot start required”拒绝；超过 16000 K 触发“overtemperature”，不是物理熄火 |
| 负载范围 | 单位电流负载 `unit90 ∈ (7.5e-3, 1e5)` | 30 kW/2000² ≈ 7.5e-3；范围外说明 σ 或场不对 |

## 5. UDS 与 UDM 映射（下标含义，v1.3.0）

| 槽位 | 含义 | 写入位置 |
|---:|---|---|
| UDS0 / UDS1 | A 的实部 / 虚部（峰值相量，已乘 I_peak） | `sample90`、`refresh90` |
| UDM0 `SIG` | 电导率 σ(T)（仅流体区；其他区 0） | `refresh90` |
| UDM1–4 `AX,AR,BX,BR` | A_re 的 ∂x、∂r；A_im 的 ∂x、∂r | `sample90` → `refresh90` 缩放 |
| UDM5 `AMPS` | 峰值电流 I（A） | `refresh90` |
| UDM6 `ASQ` | \|A\|²（峰值平方） | `refresh90` |
| UDM7 `JOULE` | 原始焦耳热 q = ½σω²(a²+b²)（W/m³） | `refresh90` → 日志 `P7_W` |
| UDM8 `FRAD` | 径向洛伦兹力密度（N/m³） | `refresh90` → `r_potential_Vector` |
| UDM9 `FAX` | 轴向洛伦兹力密度（N/m³） | `refresh90` → `z_potential_Vector` |
| UDM10–11 `AR2,BR2` | a/r²、b/r² | `refresh90` |
| UDM12–13 `ER,EI` | Eθ 实部、虚部（V/m）：`Eθ = −iωA` → 实部 ωb、虚部 −ωa | `refresh90` |
| UDM14–15 `JR,JI` | Jθ 实部、虚部（A/m²） | `refresh90` |
| UDM16–17 `BZR,BZI` | B_z 复分量（T）：∂(rAθ)/r∂r | `refresh90` |
| UDM18–19 `BRR,BRI` | B_r 复分量（T）：−∂Aθ/∂x | `refresh90` |
| UDM20 `USED` | 实际施加热源 q_use（W/m³），能量源项返回它 | `monitor90` → 日志 `P20_W` |
| UDM21–22 | 预留未用 | — |

完整推导与量纲核对见 [单位与轴对称](04-单位与轴对称-units-axisymmetric.md)。

## 6. 怎么核对它真的在按预期工作

1. **读回 UDM 映射**：云图/Report Definition 查 UDM0（σ）、UDM7（原始 q）、UDM20（实际 q）、UDM5（I）。
2. **四个功率一起看**：`c90.csv` 的 `P7_W`（控制器/原始积分）、`P20_W`（实际施加热源积分）、Fluent 原生 User Energy Source 报告、独立体积分（`audit.py` 或自己的脚本）。
3. **比空间分布不只看总量**：`dq_W` 列是 `∫|q−q_use|dV`，总量一样但峰位挪了也会非零。
4. **读步数与迭代号**：CSV 的 `step` 是 UDF 自己的计数，`iter` 是 Fluent 全局迭代；重启后 `step` 从 1 重计而 `iter` 沿用（CONV-04）。
5. **看保护**：日志出现 `[C90] STOP …` 立即停算保留现场；不要用“还能继续出图”当作没停。

继续读：[Windows 编译与加载](03-Windows编译与加载-compile-load.md)、[单位与轴对称](04-单位与轴对称-units-axisymmetric.md)。