# UDF 编译成功，为什么没生效？（Compiled ≠ Loaded ≠ Hooked ≠ Fresh DLL）

> 适用：Windows + Fluent 2024 R2 + MSVC；所有 `DEFINE_SOURCE` / `DEFINE_ADJUST` 场景。  
> 相关：[踩坑全记录·总表](00-踩坑全记录-完整总结-ALL-MISTAKES.md)、故障卡 ENV-04、ENV-05、ENV-06、UDF-05、UDF-06、UDF-09 至 UDF-12。

## 一张排查链：编译 → 加载 → 挂接 → 新库 → 生效

任何一环断了，结果都是“**改了跟没改一样**”。按顺序查，不要跳步。

### 0. 编码：中文注释导致 C4819 / C2001

**现象**：MSVC 报 C4819/C2001，看起来像语法错误，实际是编码。  
**原因**：MSVC 默认按 GBK/CP936 解析**无 BOM** 文件；UTF-8 无 BOM + 中文注释会炸。  
**解法**：存成 **UTF-8 with BOM** 或 **GBK**（项目里两者都实际编译通过）。很多 Write/脚本默认输出 UTF-8 无 BOM，写完要补 BOM。不要删中文注释逃避；先查编码。  
**附加**：GBK 文件用 grep 可能被当 binary，先 `iconv -f GBK -t UTF-8` 转看；Python 生成 UDF 时中文注释显式 `encode('GBK')`，并加断言检查 `DEFINE_SOURCE` 数量与 `dS` 保护数量，防止模板替换静默失败。

### 1. 编译成功了吗？看 `.trn`，不要看弹窗

- Fluent 界面里点了 Build，有时只显示 “命令已接受”；真正的 C 错误只出现在工作目录的 `fluent-*.trn` 里。搜 `error`、`udf_names`、`libudf`。
- 检查 `libudf\win64\...\libudf.dll` 的时间戳是不是刚才；不是就是用了旧库，或编译到别处。
- 实机曾出现 “Visual Studio 未检测到” 的提示，但 Fluent 仍自动构建并成功加载了 `libudf`。**提示归提示，以 `.trn` 函数清单 + DLL 时间戳为准。**

### 2. 加载了吗？Build 之后必须 Load

Build 成功只是生成库；没 Load，下拉列表里不会出现函数。改源码后要重新 Build → Load；旧 DLL 不会自己更新。

### 3. 挂对了吗？Energy 还是 Momentum？

- `DEFINE_SOURCE` 挂在 Cell Zone Conditions → Source Terms；热源必须加到 **Energy**，不是 Momentum。
- 源项下拉应显示 `函数名::libudf`；选完 Apply 后**重新打开面板读回**，确认名称还在。
- 只挂了一次不算数；多个源同时存在时日志里要能分清谁在起作用。
- 若 `dS[eqn] = 0.0` 没赋值，它是未初始化内存，轻则收敛慢、重则发散；若 `dS > 0`，隐式求解不稳定，必须显式钳位（对角自导数通常应为负或 0）。`dS` 只能放本单元自导数，交叉耦合项写不进 `DEFINE_SOURCE`；它替代不了 UDS 缩放/松弛（项目实测：关 UDS 缩放照样热爆炸）。

### 4. 跑的是新库吗？旧 `libudf` 静默复用是惯犯

**现象**：换目录、换电脑或改源码后，结果与旧版一模一样。  
**原因**：case 里记录了 `libudf` 路径；复制 case 时若连同旧 `libudf` 一起搬，Fluent 会加载旧 DLL。换目录部署时 `libudf` 不在 cas 同目录或没重新编译，也会出问题。  
**修复**：
- 换目录/换机器：**不要复制 `libudf/`**；把 `.c` 放在 cas 同目录（全英文路径），删除旧 `libudf`，读 case 时 Fluent 会自动用 MSVC 编译同目录 `.c` 并加载（项目免显式编译实测有效）。
- 确认加载成功：读 case 日志里会列出所有 UDF 函数（项目实测 15 个逐一列出）。
- 交付时同时保留源码 SHA-256 与父场哈希；别让“跑的是哪份 C”说不清。

### 5. UDF 真生效了吗？读回 + 日志 + 诊断输出

- 对源项：读回 Cell Zone Source Terms；检查 `lesson_power.csv` 或主 UDF 的 `control_log.csv` 是否每步增长；看 `P7`/`P20`/温度是否对得上。
- 对配置：如果多组不同 config 结果**完全相同**，几乎一定是配置没生效（见下）。
- 对求解器设置：SIMPLE→Coupled 这类改动，必须用同一会话 settings API 读回 `flow_scheme` 确认；不能只看输入命令返回 ok。

## 配置改了白改：解析段的隐藏钳制与覆盖

项目里真实踩过：

1. **后处理钳制**：UDF 读完 config 后执行 `if (max_down_rate < max_rate) max_down_rate = max_rate;`。只写 `MAX_DOWN_RATE=0.10` 而不写 `MAX_RATE`，会被默认值悄悄提回去。
2. **自适应覆盖**：`BETA_MODE=1` 时 β 走公式 `1/(√(Pt/Pc)+1)`，`BETA_HIGH/BETA_LOW` 完全不被读取——改这两个键等于打空气。
3. **单位/拼写/空白**：key 名拼错、行注释、全角字符都可能静默不生效。

**通用规则**：改 config 参数前，读 UDF 的「config 解析段 + 后处理钳制段 + 该变量所有赋值点」，确认改动真的到达生效路径；然后跑一个最小实验验证生效（例如把目标功率改 27000，看 log 的 `P_set` 是否变）。

## 源项/UDS 层面的坑（主 UDF 相关）

- **UDS 数量/UDM 编号**：UDS 没开够或 UDM 编号错一行会静默算错。建议在任何物理计算前加启动自检：`if (n_uds < 2) Internal_Error(...)`、`if (n_udm < 21) Internal_Error(...)`；UDM 用 `enum` 代替裸数字（外部评审建议，属于防呆，不改变物理）。
- **UDS 输运开关**：v1.3.0 用两条 UDS 存 A 实部/虚部，两个 UDS 输运方程必须关闭；否则 Fluent 用自己的输运方程覆盖存进去的相量，功率看似正常但场不对。
- **首迭代 `C_UDSI_G` 野指针（SIGSEGV）**：第一次进 `DEFINE_ADJUST` 时 UDS 梯度存储还没分配，直接 `C_UDSI_G(c,t,i)` 会解引用野指针，Fluent 在 `Flow_Iterate → solver_update` 崩溃，`.trn` 里却没有编译错误。用 `sv = SV_UDSI_G(uds); if (!SV_ALLOCATED_P(t, sv)) return 0;` 守卫（v1.3.0 的 `safe_udsg()`），等分配后再用 `C_STORAGE_R_NV` 取梯度。详见教程 Part 4 第 6 节。
- **`begin_c_loop` vs `begin_c_loop_int`**：并行时 `begin_c_loop` 会遍历 ghost 单元，配合 `PRF_GRSUM1` 会重复计入分区边界；统计积分用 `begin_c_loop_int`。单进程也照规范写。
- **host 进程**：`#if !RP_HOST` 包住计算与写文件；host 不做网格循环。跨分区求和用 `PRF_GRSUM1`，再广播给 host 打印。
- **日志实时性**：常驻 `FILE*` 句柄不 flush，tail 会滞后；项目每步 `fopen → fprintf → fclose`，保证 `Get-Content -Wait` / `tail -f` 能看到实时行。
- **网格变了，zone ID 与单元数保护要同步**：项目吃过 zone 23→12 的亏；换网格前核对 zone ID、单元计数、几何范围，UDF 里最好有断言，发现不符直接停，别算 15000 步才发现。
- **算例里带旧收敛判据**：存档 case 若保留 “Check Convergence”，请求 100 步可能 11 步就报 solution is converged。做长跑前关掉自动停机，固定迭代步数，日志核对实际步数。

## 一个最短自检清单

1. `.c` 是 UTF-8 BOM 或 GBK 吗？
2. `.trn` 里有这次编译的函数清单吗？DLL 时间戳新吗？
3. Build 后 Load 了吗？Source Terms 面板读回有 `::libudf` 吗？
4. 挂在 Energy 了吗？
5. 换目录时删旧 `libudf` 了吗？
6. 目标变量/config 真的被读取且没有被后处理钳制覆盖吗？
7. 跑出来的日志步数、功率、温度是否符合解析预期？

**一句话**：UDF 问题不要靠感觉，“改了没变”先证明新库真的被加载且挂到了正确的方程上。