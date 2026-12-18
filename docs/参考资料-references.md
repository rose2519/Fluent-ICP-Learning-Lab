# 精选参考资料

只列真正能回答具体问题、补步骤或提供可验证示例的来源。访问 Ansys 帮助需要账号；链接若随版本变化，请按标题在官网搜索。

## 1. 官方软件文档

| 资料 | 用途 | 适用版本与说明 |
|---|---|---|
| Ansys Fluent Customization Manual（UDF Manual），2024 R2 | `DEFINE_SOURCE`/`DEFINE_ADJUST` 签名、调用时机、轴对称 `C_VOLUME` 语义、并行 `RP_HOST`/`RP_NODE`、编译流程 | [Ansys Help 入口](https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/flu_udf/flu_udf.html)；项目 C90 报告引用过 `3.2.3.2` 节说明轴对称体积积分。新版本（如 2025 R1+）可能改章节 |
| Ansys Fluent User's Guide，2024 R2 | 边界条件、Operating Pressure、Solver Methods（SIMPLE/SIMPLEC/Coupled）、Pseudo Transient、Report Definitions | [Ansys Help 入口](https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/flu_ug/flu_ug.html)；菜单名以本机 2024 R2 为准 |
| PyFluent 文档 | `launch_fluent`、`connect_to_fluent`、`solver.settings` 树、报告定义和监视器 | <https://fluent.docs.pyansys.com/>；项目实测 `ansys-fluent-core` 0.43.1（另有 0.43.0） |
| PyFluent GitHub 示例 | 共轭传热案例里如何用 PyFluent 读/写设置与报告 | <https://github.com/ansys/pyfluent>，示例文件 <https://github.com/ansys/pyfluent/blob/main/examples/00-fluent/conjugate_heat_transfer.py>（C90 报告引用的通量报告参考） |
| `ansys-fluent-mcp` 包 | Fluent MCP 0.8.0 的安装与工具面 | <https://pypi.org/project/ansys-fluent-mcp/>（Apache-2.0）；本仓库只写配置经验，不复制代码 |

> 不要把 2025/2026 版本的菜单名、settings API 或工具名直接当成本机 2024 R2 已支持；项目里踩过 TUI 命令随版本变化（AUTO-06）。

## 2. 本项目对照的论文

| 文献 | 为什么值得看 |
|---|---|
| Yu 等，2014，*Plasma Science and Technology* 16(10)，DOI [10.1088/1009-0630/16/10/06](https://doi.org/10.1088/1009-0630/16/10/06) | 90 kW、1.8 g/s、10 kPa 风洞；指定热源模型与图 12/13/14/15 的正确读法（图 15 是平动温度云图，峰值 x=84 mm）；壁面 ε=0.3 辐射平衡、Tw≤1500 K；后腔体四温 11 组分 |
| Yu 等，2019，*物理学报* 68(19)，DOI [10.7498/aps.68.20190865](https://doi.org/10.7498/aps.68.20190865) | 距石英内壁约 3.5 mm 是**焦耳热源峰**；平动温度峰值约 8507 K 等。不要拿热源峰验收温度峰 |
| Fujita 等，2008，*Journal of Thermophysics and Heat Transfer*，DOI [10.2514/1.34032](https://doi.org/10.2514/1.34032) | 空气 1.8 g/s、90 kW 的截面测量（coil center 下游 592 mm → Yu2014 映射 x=662 mm）；试验焓约 14–18 MJ/kg |
| Fujita 等，2009，*Journal of Thermophysics and Heat Transfer*，DOI [10.2514/1.43275](https://doi.org/10.2514/1.43275) | 70/90/110 kW、2.0 g/s、10 kPa 的光谱温度与推导焓、误差棒；站位在名义试件驻点上游 5 mm（绝对 x 未知） |
| Fujita 等，2004，AIAA 2004-2681，DOI [10.2514/6.2004-2681](https://doi.org/10.2514/6.2004-2681) | 70/90 kW 空气 2.0 g/s 的 Te（电子激发温度）与 T1 转动/振动温度（约 5900–6000 K），不能与平动温度直接混比 |
| 公开 OpenFOAM ICP 块耦合论文（项目记录 PII S0045793020303777） | <https://www.sciencedirect.com/science/article/pii/S0045793020303777>；实虚部块耦合处理强耦合的思路来源之一（仅按项目交接记录收录，未复制其内容） |

## 3. 物性与交叉核对工具

| 资料 | 用途 | 注意 |
|---|---|---|
| Cantera `airNASA9.yaml` | 平衡空气焓/密度的独立核对（项目 Chamber15 用 Cantera 3.2.0、11 组分、10 kPa、300 K 参考） | <https://github.com/Cantera/cantera/blob/main/data/airNASA9.yaml>；Cantera 文档 <https://cantera.org/>。`cp_mass` 是固定组成比热，不能直接当平衡空气 Cp |
| Mutation++ | 生成 300–16000 K、50 K 间隔的 LTE 输运表（项目提交 `40267651f7057609f8b1e9fb9de9b0764befc9a1`） | <https://github.com/mutationpp/Mutationpp>；项目在本地 MSVC 移植时只把 4 个文件的变长数组改为堆数组并补一个迭代器头，未改公式；第三方代码不入仓库 |
| NIST / 公开空气物性手册 | 核对 300 K 密度、黏度等基础量级 | 用作独立对照，不作为本项目原表来源的证明 |

## 4. 阅读顺序建议

1. 先读官方 UDF Manual 的 `DEFINE_SOURCE`、`DEFINE_ADJUST`、并行与编译章节；
2. 再看本仓库 [教程Part 2](../docs/tutorials/从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md) 的求解方法表与 [故障卡 CONV-03](../docs/troubleshooting/CONV-收敛与物理-convergence-physics.md#conv-03)；
3. 想复现文献对比，先读 [历史证据表](案例证据表-case-evidence.md) 第 3 节，确认工况/站位/温度定义再动手。