# UDF 笔记：v1.3.0 约定、检查清单与加载确认

> 适用：Fluent 2024 R2，Windows；源码 `ICP-Plasma-Simulation-and-Power-Control-Toolkit` v1.3.0（tag `7fffa0c`）的 `src/udf/main_udf.c`（313 行，纯 ASCII）与 `air_property_0_1atm.c`。其它版本以下字段/阈值可能不同，改动前重新核对。  
> 本文件只做静态说明与检查，不替代 MSVC 编译和 `.trn` 日志。

## 目录

1. 这个 UDF 与常见教材的差别
2. v1.3.0 函数与钩子清单
3. `refresh90` 保护清单
4. UDS/UDM 映射
5. 单位、2π 与峰值相量
6. 编译、加载与确认“新库正在生效”
7. 常用脚本与静态检查

## 1. 这个 UDF 与常见教材的差别

- **A 不是 Fluent 解的**：v1.3.0 在 UDF 内部 FEM 网格（220×96 节点，x∈[−0.12, 0.96] m，r∈[0, 0.48] m，21120 单元）上解轴对称复磁矢势，把结果插值进两条 UDS 只作存储/云图。
- UDS0/1 **输运方程在 GUI 中关闭**；6 个 `source_uds*_plasma/air/coil` 钩子恒返回 0，只为兼容旧 case。若误开 UDS 输运（UDF-12），Fluent 自己会覆盖存盘相量。
- 每 8 步（`EVERY=8`）冻结一次 σ(T)，计算单位峰值电流响应 A₁ 与功率系数 K，再令 `I = sqrt(P90/K)`，所以 σ 不变时一步钉在 30 kW；实际施加热源还要经 `EM_RELAX=0.35`、`Q_GROWTH=1.12`（另有 +2×10⁵ W/m³ 绝对项）限幅得到 UDM20。

## 2. v1.3.0 函数与钩子清单

| 钩子/函数 | 作用 | 运行时机 |
|---|---|---|
| `DEFINE_ADJUST(my_adjust)` | 调度器：每步 `monitor90`；每 8 步 `refresh90`；记录步数与日志 | 每次迭代开始 |
| `DEFINE_SOURCE(energy_Joule)` | 能量方程热源，返回 UDM20（实际热源） | 每单元每步 |
| `DEFINE_SOURCE(z_potential_Vector)` | x 动量源，返回 UDM9（FAX，轴向力密度 N/m³）；名字带 potential 是历史遗留，不是电势 | 每单元每步 |
| `DEFINE_SOURCE(r_potential_Vector)` | r 动量源，返回 UDM8（FRAD，径向力密度 N/m³） | 每单元每步 |
| `DEFINE_SOURCE(source_uds0/1_plasma/air/coil)` ×6 | 旧挂名，恒返回 0，不走 `frozen90`；v1.3.0 共 9 个 `DEFINE_SOURCE`（3 物理 + 6 兼容） | 若旧 case 仍挂着 |
| `DEFINE_ON_DEMAND(icp_reset)` | 清空静态状态，便于同会话重启 | 手动/journal |
| `DEFINE_ON_DEMAND(icp_hold_current)` | `fixed90=1`，固定电流（目标仍算但不覆盖 `current90`） | 手动/journal；`c90.csv` 的 `fixed` 列=1 |
| `DEFINE_ON_DEMAND(icp_resume)` | `fixed90=0`，恢复自动调功率 | 手动/journal |
| `refresh90` | 保护检查 → 收集 σ 与线圈激励 → 解 FEM → 归一化 → K、I、q、洛伦兹力 → 填 UDM 0–19 | `my_adjust` 每 8 步 |
| `monitor90` | UDM7 原始 q → 松弛/限幅 → UDM20；积分 P7/P20、`dq_W`、峰温/最大轴速/峰位/份额、进出口质量流量与出流焓，写 `c90.csv` | 每步 |
| `frozen90` | 物理源项公共实现：`ds[eqn]=0`；仅当 `ready90 && !bad90 && THREAD_ID(t)==ZP` 时返回指定 UDM 槽位，否则 0 | 上述 3 个物理源 |

关键常量：`OM90 = 2π × 1.76×10⁶ rad/s`，`MU90 = 4π×10⁻⁷ H/m`，`P90 = 30000 W`，`EVERY = 8`，`EM_RELAX = 0.35`，`Q_GROWTH = 1.12`，`ZP/ZC/ZA = 12/10/11`（流体/线圈固体/绝缘固体 zone ID，硬编码）。  
`bad90` 置位后 `my_adjust` 直接返回、源项返回 0，但 **Fluent 不会自己停**（ENV-15）。

## 3. `refresh90` 保护清单（换网格/改设置必读）

任一条不满足就 `[C90] STOP`：

| 检查 | 判据 |
|---|---|
| 精度/维数/存储 | `sizeof(real)==8`、`ND_ND==2`、`n_uds>=2`、`n_udm>=23`（必须 2ddp） |
| 并行 | 计算节点数 `==1`（单计算进程） |
| zone 与存储 | zone 10/11 必须固体、zone 12 必须流体，且都有 UDM/UDS 存储 |
| 几何范围 | x∈[−1e-6, 0.83) m；r∈(0, 0.409) m；体积 > 0 |
| 单元计数 | 线圈 97、绝缘 3,664、流体 8,461（与原 128 带腔体网格一致） |
| 进气/线圈体积项 | 线圈体积项 `vol ∈ [1.45e-4, 1.55e-4]`（每弧度体积积分） |
| 电导率 | `0 <= σ < 1e6`（NaN/负立即停） |
| 温度窗口 | 4550 K ≤ max(T) ≤ 16000 K（冷启动会被 `hot start required` 拒绝；超 16000 K 报 overtemperature，不是物理熄火） |
| 负载范围 | `unit90 ∈ (7.5e-3, 1e5)`（30 kW/2000² ≈ 7.5e-3） |

换网格后要重审这些阈值，而不是直接套原 UDF（GEO-02、GEO-03）。原 UDF 的内部 FEM 网格是私有的，改 Fluent 网格不会自动改 FEM 网格。

## 4. UDS/UDM 映射（v1.3.0）

| 槽位 | 含义 | 写入 |
|---|---|---|
| UDS0 / UDS1 | A 实部 / 虚部（峰值相量，已乘 I_peak） | `sample90`、`refresh90` |
| UDM0 `SIG` | σ(T)（仅流体区，其它区 0） | `refresh90` |
| UDM1–4 `AX,AR,BX,BR` | A_re 的 ∂x、∂r；A_im 的 ∂x、∂r | `sample90` → `refresh90` |
| UDM5 `AMPS` | 峰值电流 I（A） | `refresh90` |
| UDM6 `ASQ` | \|A\|²（峰值平方） | `refresh90` |
| UDM7 `JOULE` | 原始焦耳热 `q = ½σω²(a²+b²)`（W/m³）→ 日志 `P7_W` | `refresh90` |
| UDM8 `FRAD` | 径向洛伦兹力密度（N/m³）→ `r_potential_Vector` | `refresh90` |
| UDM9 `FAX` | 轴向洛伦兹力密度（N/m³）→ `z_potential_Vector` | `refresh90` |
| UDM10–11 `AR2,BR2` | a/r²、b/r² | `refresh90` |
| UDM12–13 `ER,EI` | Eθ 实部/虚部（V/m）：`Eθ=−iωA` → 实部 ωb、虚部 −ωa | `refresh90` |
| UDM14–15 `JR,JI` | Jθ 实部/虚部（A/m²） | `refresh90` |
| UDM16–17 `BZR,BZI` | `B_z = ∂(rAθ)/(r∂r) = ∂Aθ/∂r + Aθ/r` 的实/虚部 | `refresh90` |
| UDM18–19 `BRR,BRI` | `B_r = −∂Aθ/∂x` 的实/虚部 | `refresh90` |
| UDM20 `USED` | 实际施加热源 q_use（W/m³），`energy_Joule` 返回它 → 日志 `P20_W` | `monitor90` |
| UDM21–22 | 预留未用 | — |

## 5. 单位、2π 与峰值相量

| 量 | 正确单位/写法 | 错写后果 |
|---|---|---|
| 长度、坐标 | m | 写成 mm（0.2 写成 200）→ 几何保护 STOP 或数量级错 1000 倍 |
| 质量流量 | kg/s（1.8 g/s = 0.0018） | 写成 1.8 → 大 1000 倍 |
| 体积热源 | W/m³（`DEFINE_SOURCE` 返回值） | 返回总功率 W → 加热量被体积除小 |
| 功率 | W（不是 kW） | 差 1000 倍 |
| 频率→角频率 | ω = 2πf（rad/s） | 直接把 Hz 当 ω → 焦耳热 ∝ ω² 差约 39 倍 |
| 相量 | v1.3.0 为峰值 A | 与 RMS 混用 → q 差 2 倍、K/I 差 √2 |
| 2D 轴对称积分 | `dV_full = 2π·C_VOLUME`，`P = Σ q·2π·C_VOLUME` | 漏乘 → 1/(2π)；多乘 → 2π 倍 |

- `DEFINE_SOURCE` 的返回值只写 W/m³，**不要再乘 2π**；Fluent 求解器与原生报告已按整圈处理。
- 面通量：`flux = 2π·F_FLUX`。`c90.csv` 的 `xq_mm/rq_mm` 是 ×1000 后的 mm，和 m 制坐标比较前先看表头。
- 自查：教学算例 `lesson_power.csv` 的 `volume_m3` 应为 2.51327×10⁻⁴ m³，而不是 4.0×10⁻⁵（=V/2π）。
- 能量/功率自检公式：`K = ½·ω²·∫σ|A₁|²dV_full`（W/A²），`I = sqrt(P90/K)`（峰值 A），`P = K·I²`（W）。

## 6. 编译、加载与确认“新库正在生效”

1. **编码**：MSVC 在中文 Windows 默认 CP936；UTF-8 无 BOM 的中文注释会报 C4819/C2001（ENV-01）。最省心是源码只用 ASCII（v1.3.0 与教学示例都是）；或 UTF-8 with BOM；或 GBK。`python3 scripts/check_udf.py <file.c>` 可先查。
2. **路径**：全英文、无空格的工作目录；不复制旧 `libudf/` 到新目录（ENV-04）。
3. **编译/加载**：`User-Defined → Functions → Compiled` → Add → Build → Load；或让 Fluent 读 case 时自动编译同目录 `.c`。没装 VS Build Tools 会失败（ENV-07）。
4. **确认新库真的在用**（至少三项互证）：
   - `.trn` 中有 `udf_names`/函数清单，无未解释的 `Error`/`C2`/`LNK`；Build 窗口说成功不算数（ENV-05）。
   - `libudf/...` 下 DLL 修改时间是刚才，不是昨天的；换目录后时间戳没变说明用了旧库（ENV-06）。
   - 运行日志/CSV 出现预期的新字段或行为（如 `lesson_power.csv` 增长、`c90.csv` 的 `fixed` 列变化）；GUI 重新打开 Source Terms 确认函数名仍挂着。
5. **并行**：`begin_c_loop` 会统计 ghost 单元导致重复计数，积分/统计用 `begin_c_loop_int`；写文件/打印用 `#if !RP_HOST` 保护，host 进程没有单元（UDF-09、UDF-10）。v1.3.0 要求单计算进程。
6. **UDF 修改后的常见症状**：结果完全一样 → 旧 DLL/未重挂（ENV-05、ENV-06）；改了 config 但多组结果相同 → 配置未生效/未被读取（UDF-02、ENV-10）；首迭代 `C_UDSI_G` 野指针（UDF-11）；UDS 输运误开（UDF-12）。

> `scripts/check_udf.py` 只做静态检查（编码、括号、`udf.h`、`DEFINE_*`、`dS[eqn]`、`begin_c_loop`、`RP_HOST`、绝对路径、`fopen/fclose`），不调用 MSVC，不能替代编译和 `.trn` 检查。

## 7. 常用脚本与静态检查

```bash
python3 scripts/check_udf.py <你的文件.c>
python3 scripts/units_energy.py --self-test
python3 scripts/units_energy.py --table
python3 scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 796.8 --q-source 50
```

在线逐函数讲解：https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/udf/02-project-udf-walkthrough.md  
在线 Windows 编译加载：https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/udf/03-compile-load-windows.md  
在线单位与轴对称：https://github.com/rose2519/Fluent-ICP-Learning-Lab/blob/main/docs/udf/04-units-and-axisymmetric.md