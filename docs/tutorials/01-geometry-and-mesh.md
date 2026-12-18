# 第 1 课：从空目录建一个 2D 轴对称直管（几何 + 网格）

> 实验 A · 第 1 步 / 共 3 步　·　状态：**设计值，未实机逐屏复验**（基于 Fluent 2024 R2 界面与项目里实际用过的 SpaceClaim / Ansys Meshing 经验整理）

目标：不用任何外部 Case，从一张白纸建出 2D 轴对称的“有环缝入口的直管”，拿到干净网格并能在 Fluent 里通过网格检查。它不包含 ICP，但几何习惯（环缝、轴线、局部加密）与后面第 5 课的 ICP 炬管一脉相承。

## 1. 先分清三个工具

| 工具 | 干什么 | 不干什么 |
|---|---|---|
| SpaceClaim（SCDM） | 画 2D 草图、切分边、起 Named Selection 名字 | 不生成网格 |
| Ansys Meshing / Fluent Meshing | 划网格、设尺寸与膨胀层、导出 `.msh` | 不改几何意图 |
| Fluent（Solver） | 读网格、设边界/求解/材料、迭代、后处理 | 不重新划网格（局部加密可用内置 Adapt，但见 GEO-02） |

本课主线用 **SpaceClaim → Ansys Meshing（2D）→ Fluent Solver**，因为 2D 结构化四边形网格在 Ansys Meshing 里最容易一次做对。Fluent Meshing 的 2D 工作流与 ICEM 见第 5 节。

## 2. 尺寸草图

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

## 3. 在 SpaceClaim 里画（约 5 分钟）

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

## 4. 在 Ansys Meshing 里划网格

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

## 5. 导入 Fluent 后的网格检查清单

打开 Fluent Launcher：**Dimension = 2D**，**Double Precision**，**Solver Processes = 1**（单进程，与后面 UDF 的前提一致）。读网格 `minimal_axisym.msh`。然后按顺序核对：

| 检查 | 在哪看 | 通过标准（本算例） | 不通过先查 |
|---|---|---|---|
| 域范围/单位 | General → Mesh → Scale / Info，或 Domain Extents | x ∈ [0, 0.2] m，y ∈ [0, 0.02] m | 导出单位是 mm 还是 m（GEO-03） |
| 网格检查 | General → Mesh → Check | Minimum Volume > 0；无 negative volume；正交质量高 | 网格类型、重复节点 |
| 单元数 | General → Mesh → Info → Size | 约 4,000 个四边形 | 对边划分数不一致 |
| 边界类型 | Setup → Boundary Conditions 列表 | `inlet`=mass-flow-inlet；`outlet`=pressure-outlet；`wall`、`wall_hub`=wall；`axis`=axis | Named Selection 没导出或类型被识别成 wall/interior（GEO-01） |
| 流体区 | Setup → Cell Zone Conditions | 1 个 fluid 区，材料 air | 导入成 solid（GEO-02） |
| 体积量级 | Reports → Volume Integrals → Volume | 约 2.51×10⁻⁴ m³（轴对称全周体积） | 是否误选 2D planar；2π 口径见 UDF-08 |

网格检查全部通过后再进入 [第 2 课](02-boundary-and-solver.md)。别把“网格读进来了”当作“网格没问题”。

## 6. 常见失败

- 左侧 `wall_hub` 没单独命名，入口变成贯穿全截面 → 入口面积 4 倍，速度变了但算例照样“能跑”。先回 Named Selection 查元素数。
- `axis` 被识别成 wall → 求解器把轴线当壁面，温度、速度分布全错，残差也不一定炸。
- 几何画在 3D 平面或导入成 3D 面 → Fluent 2D 读入报错或要求“Convert to 2D”。在 SpaceClaim 里确认只用 XY 草图。
- 网格偏置方向反了（入口/壁面反而更粗）→ 用 Mesh → Edge Sizing 的 Bias 方向预览，或在 Fluent 里看网格大小沿 x/y 的分布。

## 7. 自己改一个参数

**练习**：把 y 方向（竖直边）的划分数从 40 改成 20，其他不动，重新生成并读入 Fluent，记录：单元数变成多少？Δy(壁面近处) 变成多少？记下这组“粗网格”结果，第 3 课用它做一次网格敏感性对比（对比出口温度与压降，看差异是否可接受）。

**预期**：单元数约减半（4,000 → 2,000）；Δy 翻倍。层流充分发展前，壁面附近若有强剪切或热量集中，粗网格会看出差别；本算例壁面绝热、物性不变，温度对网格较不敏感，但压降/速度场会更敏感。若结果“完全一模一样”，先怀疑是不是读错了文件或没有重新生成网格（CONV-05）。

下一课：[第 2 课 边界条件与求解设置](02-boundary-and-solver.md)