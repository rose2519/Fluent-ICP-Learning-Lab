# UDF 宏速查：哪些项目里真挂了，哪些只是演示

> 版本：Fluent 2024 R2（2ddp）。标注“实机”的来自原项目 v1.3.0 源码与日志；“演示”是本仓库教学示例。

## 1. 调用时机（先理解这个，再背函数名）

Fluent 每迭代的大致顺序（简化）：

```text
DEFINE_ADJUST（每次迭代开始，求解之前）
   ↓
求解动量/压力/能量/湍流…（期间反复调用 DEFINE_SOURCE、DEFINE_PROPERTY、
DEFINE_SPECIFIC_HEAT 等，按单元或按线程）
   ↓
DEFINE_EXECUTE_AT_END（每次迭代结束）
   ↓
写 report file / 检查收敛 / 下一步
```

- `DEFINE_INIT` 只在初始化时调用一次。
- `DEFINE_ON_DEMAND` 不自动运行，只在 Console / TUI / GUI 里手动触发（例如 `icp_hold_current::libudf`）。
- 所有“每个单元调一次”的宏（SOURCE、PROPERTY）必须便宜、快、无阻塞文件 I/O；积分、写日志、调电流这类全局操作放到 `ADJUST` 或 `EXECUTE_AT_END`。

## 2. 宏对照表

| 宏 | 典型签名 | 何时调用 | 返回/单位 | v1.3.0 是否使用（实机） | 本项目历史/演示 |
|---|---|---|---|---|---|
| `DEFINE_SOURCE` | `(name, c, t, dS, eqn)` → `real` | 每个单元、每个方程、每次迭代多次 | 源项 **W/m³**（能量）或 N/m³（动量），是**体积密度**；`dS[eqn]=∂S/∂φ` | **是**：`energy_Joule`、`z_potential_Vector`、`r_potential_Vector`；旧 6 个 `source_uds*` 返回 0 | 教学：`lesson_heat_source` |
| `DEFINE_ADJUST` | `(name, domain)` → void | 每次迭代开始、求解前 | 无返回值；可读/写 UDS、UDM、场，可做全局循环 | **是**：`my_adjust` —— 每 8 步刷新电磁，再写 `c90.csv` | 教学：`lesson_integrate_power`；历史 v0.7 曾把控制并入 ADJUST 避免与 EXECUTE_AT_END 抢顺序 |
| `DEFINE_INIT` | `(name, domain)` → void | 初始化时一次 | 设初值 | 否 | 历史 v0.7 用过 `initialize_power_control` 后被并入 ADJUST；适合给 UDM 置初值，不适合放迭代逻辑 |
| `DEFINE_EXECUTE_AT_END` | `(name)` → void | 每次迭代结束 | 无 | 否 | 历史 v0.7.1 与 ADJUST 并用导致场更新顺序冲突；适合纯监控/收尾 |
| `DEFINE_ON_DEMAND` | `(name)` → void | 手动调用 | 无 | **是**：`icp_reset`、`icp_hold_current`、`icp_resume` | 适合开关、诊断；TUI 调用时函数名要带引号（ENV-14） |
| `DEFINE_PROPERTY` | `(name, c, t)` → `real` | 每单元需要物性时 | 对应物性单位 | **是**（另一文件）：`air_viscosity_0_1atm`、`air_thermal_conductivity_0_1atm`、`air_density_0_1atm`、`air_electrical_conductivity_property_0_1atm` | 教学可用来演示“常量密度 1.2”；注意 `air_density` 原表 300 K 值 0.1788 有疑点（CONV-08） |
| `DEFINE_SPECIFIC_HEAT` | `(name, T, Tref, h, yi)` → `real`，写 `*h=` | 每单元需要 Cp/H 时 | 返回 `real` 的 **Cp J/(kg·K)**，同时写 `*h`（J/kg） | **是**：`air_cp_0_1atm`（原表 Cp/H） | 原表 H 与 NASA9 差很多；T01/D01 教程见旧项目 Chamber15 记录 |
| `Message0` | `Message0("…%g", x)` | 任意 UDF | 打印到 Console（仅 compute node 0） | **是** | 实时看数最省事的办法；别在每单元 PROPERTY 里调 |

## 3. 每个宏的关键约束

### DEFINE_SOURCE
- `dS[eqn]` 是源项对求解变量的偏导。**正值会让隐式求解更不稳定**，经验做法是 `dS[eqn] <= 0`；不确定就设 0（显式源项）。项目实测对角 dS 生效但替代不了 UDS 缩放/松弛（UDF-01）。
- 源项是**每单元**标量，交叉耦合项（如磁场导数项）不能硬塞进张量接口。v1.3.0 把洛伦兹力拆成轴向动量 `z_potential_Vector` 与径向动量 `r_potential_Vector` 两个标量源。
- 只在目标区返回非零：v1.3.0 用 `THREAD_ID(t)==ZP` 限制在流体区 12；其他区返回 0。

### DEFINE_ADJUST
- 只应在一个计算进程里做全局积分/写文件；用 `#if !RP_HOST` 包住计算节点代码（UDF-10）。
- 并行归约：单进程自不必说；多进程时各计算节点只看到局部单元，要么用节点 0 汇总（`#if RP_NODE` + `PRF_GRSUM1` 之类），要么就坚持单进程。v1.3.0 直接保护：`compute_node_count != 1` 就 `[C90] STOP`。
- 想“每个迭代只执行一次”：用 `last90 == N_ITER` 去重，防止 Fluent 在同步/重启时重复调用（v1.3.0 `my_adjust` 的做法）。

### DEFINE_ON_DEMAND
- 函数内不能假设 `ready90` 等静态状态还在——新进程读 case 后状态是初始值；v1.3.0 的 `icp_hold_current` 只有在 `ready90` 为真时才生效。
- TUI/journal 调用写 `icp_hold_current::libudf` 时要用双引号包住（原项目第一次漏引号，Fluent 报 invalid function name 后退出，见 ENV-14）。

### DEFINE_PROPERTY / DEFINE_SPECIFIC_HEAT
- 物性函数会被极其频繁地调用，禁止在里面积分、写文件、`Message0` 每单元刷屏。
- 表查值的边界：`T` 低于表下限或高于上限时的截断/外推要写清，并且 `!(x==x)` 的 NaN 检查不能省；v1.3.0 在 ADJUST 里检查 `sig>=0 && sig<1e6`，否则 STOP。
- 返回类型用 `real`，不要漏 `extern real ...(real);` 原型：C 默认当返回 `int`，double 被截成垃圾（UDF-07）。

## 4. 本项目实际用到的钩子清单（v1.3.0）

| 钩子 | 类型 | 挂在哪 |
|---|---|---|
| `my_adjust::libudf` | Adjust | 全局；Console/日志里打印 `[C90 v1.3] step …` |
| `energy_Joule::libudf` | Fluid Energy Source | zone 12 流体能量源 |
| `z_potential_Vector::libudf` | Fluid Momentum Source（x 方向） | 轴向动量 |
| `r_potential_Vector::libudf` | Fluid Momentum Source（径向） | 径向动量 |
| `source_uds0/1_plasma/air/coil::libudf` | 6 个 UDS 源 | 兼容旧 case，恒返回 0 |
| `icp_reset` / `icp_hold_current` / `icp_resume` | On demand | 手动 / journal |
| `air_cp_0_1atm`、`air_*_0_1atm`、`air_electrical_conductivity_property_0_1atm` | 物性钩子 | 材料面板（另一文件） |

挂载后的核对：Cell Zone Conditions 的 Source Terms 页面、Function Hooks 面板、以及读 case 时 Console 打印的函数清单三者要对得上（ENV-05）。

继续读：[项目 UDF 逐函数讲解](02-项目UDF逐函数讲解-project-walkthrough.md)。