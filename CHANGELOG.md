# 变更记录

格式参考 Keep a Changelog；版本号遵循语义化版本。

## [0.3.1] - 2026-12-19

### 变更

- 教程 Part 4 新增第 6 节：首迭代读 `C_UDSI_G` 野指针（SIGSEGV）的现象、原因与 `SV_ALLOCATED_P` 守卫（`safe_udsg()`）；同步补进踩坑总表 U16 与专题 05。
- “我犯过的错”统一改为“踩坑全记录”：总表文件重命名为 `00-踩坑全记录-完整总结-ALL-MISTAKES.md`，全库链接同步。

## [0.3.0] - 2026-12-19

### 新增

- 单文档新手主线：`docs/tutorials/从零开始-2D轴对称ICP仿真-完整教程-StepByStep.md`，合并原分节教程为 Part 1–Part 5，按顺序一步步做到验收与 ICP 参考工况。
- 踩坑复盘新目录 `docs/mistakes/`：
  - `00-踩坑全记录-完整总结-ALL-MISTAKES.md`：按物理单位、UDF、控制数值、数据文献、自动化五类汇总 50+ 条真实错误与修复；
  - 7 篇专题（现象 → 原因 → 排查 → 解决 → 验证 → 教训）：30 kW 功率没进温度、电流缓降与多稳态、周期性熄火与全场缩放补丁、单位物性与 2π、UDF 编译成功却没生效、Chamber15 物性红灯与文献误读、自动化环境与文件管理。
- 多个文档改为“中文 + 英文”文件名，便于在 GitHub 文件列表里辨认；英文原词保留。

### 变更

- 原 `docs/tutorials/01`–`05` 五个文件合并为上方的单一 Step-by-Step 文档并删除旧文件；README、CONTRIBUTING 与全库链接同步更新。
- `scripts/check_repo.py` 更新必检文件清单、新目录与故障索引文件名。
- Skill 从本仓库迁出为独立公开仓库 **[Fluent-ICP-Skills](https://github.com/rose2519/Fluent-ICP-Skills)**（首个技能 `fluent-icp-workbench`）；本仓库删除 `skills/` 并把 README 的 Agent Skill 段改为指向独立仓库。

## [0.2.0] - 2026-12-19（Skill 已迁出）

### 新增

- 首个 Agent Skill：`fluent-icp-workbench`（`fluent-icp-*` 技能族的通用入口），含 `SKILL.md`、5 篇 references（功率与能量核验、65 张故障卡症状路由、v1.3.0 UDF 与保护笔记、Fluent MCP/PyFluent 连接、学习仓库地图）、3 个离线检查脚本与 1 个核验报告模板。
- `skills/README.md`：技能命名约定（`fluent-icp-<topic>`）与安装/调用说明。

### 说明

- Skill 内的脚本与规则来自本仓库已有脚本与故障卡，只读优先；未在 Fluent 中新增实机运行。
- 0.3.0 起 Skill 迁至独立仓库维护，本仓库不再包含 `skills/`。

## [0.1.0] - 2026-12-19

### 新增

- 首发结构：README、学习路线、教程第 1–5 课、UDF 讲解四篇、故障手册六类证据卡与症状索引、自动化四篇、参考文献与历史证据表。
- 最小 2D 轴对称直管流动/传热教学算例的设计（尺寸、Named Selections、网格规则、边界与求解设置表、解析期望值）。
- 教学 UDF：`lesson_source.c`（`DEFINE_SOURCE` 常量体积热源）与 `lesson_power_monitor.c`（`DEFINE_ADJUST` 逐迭代积分并写 CSV）。
- 检查脚本：`check_repo.py`（链接/绝对路径/敏感信息/文件清单）、`units_energy.py`（单位与能量自检）、`check_udf.py`（UDF 静态检查）、`pyfluent_readback_template.py`（PyFluent 只读接管模板）。
- 图件生成脚本 `make_figures.py`，输出几何草图与 UDF 数据流示意 SVG。

### 说明

- 首发未在全新机器上从零逐屏复验 Fluent 网格与求解步骤；正文逐处标注“实机证据 / 静态检查 / 设计值”。
- 不含任何原始 Case/Data、DLL、论文原文、私有物性表或本机账号信息。