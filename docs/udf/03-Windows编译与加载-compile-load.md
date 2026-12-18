# Windows 下编译与加载 UDF（Fluent 2024 R2）

> 证据来源：原项目 v1.0 报告、v1.3.0/C90 交接说明、`PITFALLS.md` 与实机日志。步骤以 2024 R2 界面为准；新版本的菜单名或函数名不要想当然。

## 1. 先准备什么

| 项 | 要求 | 检查 |
|---|---|---|
| Fluent | 2024 R2，2D、Double Precision（2ddp） | Launcher 里勾 **Double Precision**；UDF 里 `sizeof(real)==8` 才过 |
| C 编译器 | Visual Studio Build Tools 的 MSVC（C++ 桌面生成工具） | Fluent 的 UDF 编译默认调用本机已装的 MSVC；没有就 Build 失败 |
| 路径 | 全英文、短、无空格更稳；与 case 同目录 | 中文路径/中文用户名下的工程曾导致打开失败（ENV-04） |
| 源文件 | 无 BOM 的纯 ASCII 或 UTF-8 **with BOM** / GBK | 见第 3 节；本仓库示例都是纯 ASCII |
| 算例目录 | 新目录，不复制 `libudf/` | 换电脑/换目录时让 Fluent 重新编译 |

安装位置的环境变量因机器而异。下面的命令只是检查你的安装（路径用占位符）：

```powershell
$env:FLUENT_ROOT = "<FLUENT_ROOT>"   # 例如 ...\ANSYS Inc\v242\fluent，依本机安装而定
Test-Path (Join-Path $env:FLUENT_ROOT "ntbin\win64\fluent.exe")
```

> 项目实机记录过一个 Windows 特例：`fluent.exe` 被系统兼容性标记要求以管理员运行，非提权的程序化调用报 **WinError 740**。当时通过一个指向同版本安装目录的联接副本（`v242_plain`）绕过，不改注册表。你在自己机器遇到同一报错时先看事件/属性里的“以管理员身份运行此程序”是否被勾上。

## 2. 两条加载路径

### 路径 A：先读 case，再编译加载

1. File → Read → Case（需要初场就连 Data 一起读）。
2. 左侧 **User-Defined → Functions → Compiled** → Add → 选 `.c` 文件 → **Build** → **Load**。
3. 读回 Console 与 `.trn`（见第 4 节）。

### 路径 B：让 Fluent 读 case 时自动编译

前提：case 记录或同目录能找到源文件，且目录里没有旧的 `libudf/`。Fluent 读 case 时会自动编译并加载。原项目 B01 的编译输出里有“未检测到 Visual Studio”的提示，但 `libudf` 实际自动构建并加载成功了——所以**不要只看那一行提示，要看最终函数清单和库文件时间**。

## 3. 编码：中文注释导致的“假语法错误”

MSVC 在中文 Windows 上默认按 GBK（CP936）解析源文件：

- `UTF-8 无 BOM + 中文注释` → 典型报错 **C4819 / C2001**，看起来像语法错，真凶是编码（ENV-01）。
- 可用三种安全写法：① 纯 ASCII（本仓库示例与 v1.3.0 的做法，最省心）；② UTF-8 **with BOM**；③ GBK。
- 写完文件用 `python scripts/check_udf.py <file.c>`，它会报告 BOM、非 ASCII 字符和行号，方便你判断。

## 4. 怎么确认“当前 case 真的在用新库”

这是最容易踩的坑：命令被接受 ≠ 编译成功 ≠ 加载了你的库。

1. 打开工作目录下最新的 `fluent-*.trn`，搜索 `libudf`、`udf_names`、`Error`、`C2`、`LNK`。真正的编译错误只在这里出现。
2. 确认 `libudf/` 下对应 2ddp 的 DLL 时间戳是刚才生成的、大小合理（项目里把“DLL 存在且 >150 KB + 函数清单”当经验检查，不是官方判据）。
3. 读 case 的日志里，Fluent 会把加载的函数逐个列出来。对照你源码里的 `DEFINE_*` 名称，一个都不能少；多了旧名字（例如库里残留旧版本函数）说明拿到的是旧库。
4. GUI 里读回：Cell Zone Conditions 的 Source Terms 下拉里是否出现 `你的函数名::libudf`；User-Defined → Function Hooks 里绑定的是不是当前库。
5. 最硬的一条：在函数里加一行 `Message0("[MYTAG] v2 loaded\n");`，重开会话看到它才算换了库。**只看“Build 成功”三个字不算。**

原项目 v1.0 的实测（ENV-04）：case 中记录了旧 UDF 源码的绝对路径；读 case 时 Fluent 按旧路径自动重编译，旧源码是 GBK，scons 生成 `udf_names.c` 时报 `UnicodeDecodeError`，编译失败后**不报错回退**，直接载入了旧路径下 `libudf` 的旧 DLL——你在工作目录里放什么新源码都没用。规避：读 case 后在本会话里重编译目标源码，或 GUI 的 UDF 面板 Build 一次。

## 5. 并行 host / node 与编译目标

- Fluent 并行时有 **host**（只做 I/O、界面、同步，不做单元计算）和 **compute node(s)**（真正算）两种进程。2ddp 串行时只有计算进程。
- UDF 编译会为 host 与 node 各生成库；**host 上不能做单元循环**。所以全局循环、写文件、积分一定要 `#if !RP_HOST` 包起来；节点专属代码用 `#if RP_NODE`。
- v1.3.0 的选择是**只允许一个计算进程**：`refresh90` 检查 `compute_node_count!=1` 就停。多进程下它没有做跨节点归约（半带宽矩阵求解也是全局的）。
- 历史教训：即使不用电磁，做并行统计也必须用 `begin_c_loop_int` 只遍历内部单元；`begin_c_loop` 会把 ghost 单元重复算，功率虚高、闭环按错功率调电流（UDF-09）。v1.0 做了这项并行安全修改，串行结果逐位一致。

## 6. 常见失败速查

| 现象 | 先看 |
|---|---|
| Build 报 C4819/C2001 | 编码（ENV-01） |
| Build 窗口一闪“success”，运行还是旧行为 | `.trn` 里的真实错误、DLL 时间戳、case 里记录的旧路径（ENV-04/05） |
| 换机器后读 case 自动编译失败 | 源文件没和 case 放一起，或把旧 `libudf/` 也拷过来了 |
| 多进程下功率是单进程的几倍 | ghost 单元重复计数（UDF-09） |
| 并行时 host 报空指针/崩溃 | 单元循环没包 `#if !RP_HOST`（UDF-10） |

继续读：[单位与轴对称](04-单位与轴对称-units-axisymmetric.md)。