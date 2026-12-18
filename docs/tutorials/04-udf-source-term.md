# 第 4 课：在同一最小算例上挂第一个教学 UDF（实验 B）

> 状态：**代码为设计示例，已做静态检查；未在 Fluent 里实际编译/迭代**。编译步骤来自 Fluent 2024 R2 界面与本项目实机踩坑记录。

实验 B 的目标：在 [第 1–3 课](01-geometry-and-mesh.md) 的同一最小算例里，编译并挂上一个**常量体积热源** UDF，用能量平衡验证“源项真的是 50 W”，然后再看 `DEFINE_ADJUST` 怎么把每步的积分功率写进 CSV。

## 1. 先想清楚：在 Fluent 里加的是体积热源

Fluent 的能量源项 `DEFINE_SOURCE` 返回的是 **每单位体积的功率 W/m³**，不是总功率 W。

| 量 | 值 | 计算 |
|---|---|---|
| 流体域物理体积 | 2.51327×10⁻⁴ m³ | πR²L = π × 0.02² × 0.2 |
| 目标总功率 Q | **50 W** | 便于手算 |
| 体积热源 q‴ | **198943.6789 W/m³** | 50 / 2.51327×10⁻⁴ |
| 出口温度（绝热） | 300 + 50/(1×10⁻⁴×1006.43) = **796.8 K** | 质量平均温度 |

## 2. 编译与加载（Windows + Fluent 2024 R2）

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

## 3. 挂到能量方程

1. Setup → Cell Zone Conditions → 选中流体区 → Edit。
2. 勾选 **Source Terms** → Edit → 找到 Energy 的源项数量，加 1 项 → 下拉里应出现 `lesson_heat_source::libudf`（若没有，回第 2 步检查 Load 是否成功）。
3. 确认选择，点 Apply/OK。读回：重新打开这个面板，确认源项名称还在——只点过一次不算挂上。
4. 检查其他源（动量、湍流等）都是 0；多个源同时存在时要在日志里分得清谁在起作用（UDF-05）。

## 4. 运行与验收

初始化（Standard → from inlet，T = 300 K）后迭代 500 步。期望：

| 检查项 | 期望 | 怎么读 |
|---|---|---|
| 出口质量平均温度 `T_out_bulk` | **≈ 796.8 K**（允许几十 K 的离散/未完全收敛偏差；首跑看趋势） | 报告定义 |
| 出口温度最大值/最小值 | 轴附近与近壁应接近，入口段有发展段 | Volume Max/Min 或导出 outlet 线 |
| 质量平衡 | 与第 3 课相同，≈ 10⁻⁴ kg/s | `mdot_in`、`mdot_out` |
| 壁面热流 | ≈ 0 W | `q_wall` |
| 能量闭合 | \|ṁc_p(T_out − 300) − 50 W\| / 50 W < 1% | `python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out <你的读数> --q-wall 0 --q-source 50` |
| 残差 | 能量残差能降到 10⁻⁶ 量级 | Console |

**如果出口仍是 300 K**：先按顺序查——UDF 是否真的挂在 Energy 而不是 Momentum（UDF-06）；体热源宏是否被选到；单位是不是 W/m³；迭代是否只跑了 1 步；是否其实读的是另一个 case 文件。

## 5. 加一个 DEFINE_ADJUST：让 UDF 自己报告积分功率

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

## 6. 自己改参数

1. 把 `HEAT_PER_VOLUME` 改成 **397887.358**（总功率 100 W），重新 Build → Load → 重挂（**重新读回 Source Terms 面板**）→ 重跑。预期出口质量平均 ≈ 300 + 100/(0.100643) ≈ **1293.6 K**，`lesson_power.csv` 显示 ≈ 100 W。
2. 或者保持 50 W，把入口流量改成 2×10⁻⁴ kg/s。预期出口 ≈ **548.4 K**（ΔT 减半）。
3. 进阶：把壁面 `wall` 热条件从绝热改为固定 350 K，跑一遍，出口温度会比 796.8 K 略低——差值就是壁面带走的热。先别去拟合这个差值，只要观察到“温度降低且 `q_wall` 为正”即可。

改完记得：**每次 Build 后重新 Load，并在 GUI 里确认源项名称指向的是新库**；旧 DLL 不会自己更新（ENV-05）。

下一课：[第 5 课 进阶：ICP 参考工况与 Agent 接管](05-icp-reference-case.md)