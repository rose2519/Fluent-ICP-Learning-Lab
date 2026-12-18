# 第 3 课：首跑验收——残差、压降、质量与能量平衡（实验 A 第 3 步）

> 状态：**设计值，未实机逐屏复验**；验收指标的计算公式与量级已在 `scripts/units_energy.py` 里用解析方法核对。

跑完 500 步不叫“算好了”。这一课给你一张验收单：每一项都能在 Fluent 里读到一个数，并且知道它应该是多少。

## 1. 基线（B0）应看到的数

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

## 2. 怎么读、怎么导出

1. **Report Files**：Solution → Monitors → Report Files → 打开 `minimal_history.out`（默认在 Fluent 工作目录），每行一个迭代；Excel / Python 都能读。先看列名再读数值。
2. **Report Definitions 面板**：点某个定义 → 右键 → Print to Console，得到当前迭代的瞬时值。
3. **Plots**：Solution → Monitors → Report Plots 可按迭代画曲线，用来观察是否平稳。
4. **导出流场**：File → Export → Solution Data → ASCII，选 Surface（如 outlet、wall、axis 或一条径向/轴向线），选 Cell Center 或 Vertex，勾选要导出的变量（Temperature、Pressure、Velocity），得到 `.out` 文本，用 Python / Excel 画图。需要按截面做定量比较时，先核对坐标和单位（Fluent 导出默认是 m；项目里的 `c90.csv` 把位置乘 1000 存成了 mm）。
5. **脚本读回**：`scripts/pyfluent_readback_template.py` 演示了只读连接后列出边界、读报告定义与迭代状态；它在本仓库只做过语法检查，未在实机会话上执行（见 [自动化](../automation/04-verify-with-mcp.md)）。

## 3. 用一条式子算能量账

绝热壁、单一流体区、无热源：

```text
E_in  = ṁ_in · c_p · T_in
E_out = ṁ_out · c_p · T_out_bulk
相对能量差 = |E_out − E_in| / (ṁ_in · c_p · T_in)
```

对带热源（第 4 课）的算例：

```text
Q_expected = ṁ · c_p · (T_out_bulk − T_in) − Q_wall（壁面吸收为正）
```

基线里 T_in = T_out_bulk = 300 K → 能量差理论上为 0，比值看分母别用 0。用 `scripts/energy_balance.py` 可以直接算：

```powershell
python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 300 --q-wall 0
python scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 796.8 --q-wall 0
```

第二条会告诉你：温升 496.8 K 对应 50.0 W 加热量。第 4 课挂上 UDF 后，出口温度应该往这个数走。

## 4. 网格敏感性（练习 1）

用第 1 课“竖直边 20 等分”的粗网格（约 2,000 单元）再跑一遍相同设置，对比：

| 对比量 | 细网格（40） | 粗网格（20） | 怎么判断 |
|---|---|---|---|
| `T_out_bulk` | 300.0 K | 300.0 K | 绝热无源，理论上都不变 |
| 入口/出口面平均静压差 | 记录 | 记录 | 两种网格差多少？若差 > 10–20%，说明轴向/径向分辨率对压降还不够，至少要把结果标成“网格未检验” |
| 残差与步数 | 记录 | 记录 | — |

## 5. 流量翻倍（练习 2）

只把入口 Mass Flow Rate 从 1×10⁻⁴ 改成 **2×10⁻⁴ kg/s**，其余不动，重跑 500 步。

- 预期：Re 翻倍（≈ 238，仍层流），ΔT 仍是 0（基线无热源），出口温度仍 ≈ 300 K，压降约变为 4 倍量级（u 翻倍 → 动压 ×4；层流摩擦系数 ∝ 1/Re 又减半，净效应约 ×2～×4 之间，记录你的数）。
- 这一步是在提醒：**本课基线没有热源，你改流量只会在第 4 课挂上 UDF 后看到温度变化**。所以先做流量翻倍、记下基线流场，再进入第 4 课。

## 6. 常见失败

| 现象 | 先查 | 对应卡片 |
|---|---|---|
| 残差停在 10⁻¹ 不降 | 是不是忘了 Initialize；入口温度/流量单位；axis 类型 | CONV-01、GEO-01 |
| `mdot_out` 与 `mdot_in` 差 10 倍/1000 倍 | 单位：g/s 写成了 kg/s | BND-01 |
| 残差降但 T_out 高达几千 K | 材料 c_p 或温度单位错；初始化温度没设 | BND-02 |
| 请求 500 步只跑了 11 步 | 存档 case 带了旧收敛判据 | ENV-08 |
| 出口报 Reverse Flow 警告 | 出口位置离回流区太近，或速度太低；检查回流温度设置 | BND-04 |
| 一切“完全一样” | 没点 Initialize / 没换文件 / 改了但没保存 | CONV-05 |

下一课：[第 4 课 在同一算例上挂第一个教学 UDF](04-udf-source-term.md)