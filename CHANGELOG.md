# 变更记录

格式参考 Keep a Changelog；版本号遵循语义化版本。

## [0.1.0] - 2026-12-19

### 新增

- 首发结构：README、学习路线、教程第 1–5 课、UDF 讲解四篇、故障手册六类证据卡与症状索引、自动化三篇、参考文献与历史证据表。
- 最小 2D 轴对称直管流动/传热教学算例的设计（尺寸、Named Selections、网格规则、边界与求解设置表、解析期望值）。
- 教学 UDF：`lesson_source.c`（`DEFINE_SOURCE` 常量体积热源）与 `lesson_power_monitor.c`（`DEFINE_ADJUST` 逐迭代积分并写 CSV）。
- 检查脚本：`check_repo.py`（链接/绝对路径/敏感信息/文件清单）、`units_energy.py`（单位与能量自检）、`check_udf.py`（UDF 静态检查）、`pyfluent_readback_template.py`（PyFluent 只读接管模板）。
- 图件生成脚本 `make_figures.py`，输出几何草图与 UDF 数据流示意 SVG。

### 说明

- 首发未在全新机器上从零逐屏复验 Fluent 网格与求解步骤；正文逐处标注“实机证据 / 静态检查 / 设计值”。
- 不含任何原始 Case/Data、DLL、论文原文、私有物性表或本机账号信息。