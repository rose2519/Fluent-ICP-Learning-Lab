# Agent Skills

本目录存放给 AI Agent 使用的 Skill（作业手册 + 参考卡 + 离线脚本），与教程、故障手册同仓维护。

## 命名约定

- 所有技能使用 `fluent-icp-` 前缀，给后续专项留空间。
- 当前：`fluent-icp-workbench`（通用入口，覆盖只读核验 / 故障定位 / UDF 静态审查 / MCP 与 PyFluent 连接 / 教学导航）。
- 规划中的专项：`fluent-icp-udf`、`fluent-icp-mcp`、`fluent-icp-chamber`、`fluent-icp-learning`。专项技能出现后，通用入口只负责分流与只读核验，细节放专项，避免重复。

## 安装与使用

- 通用做法：把整个 `skills/fluent-icp-workbench/` 目录复制到你所在 Agent 环境的 user skills 目录（路径以该环境为准，不要改目录名与 `SKILL.md` 文件名）。
- 目录结构：`SKILL.md`（入口）、`agents/`（显示名配置）、`references/`（按需读的细节）、`scripts/`（离线检查，不需要 Fluent）、`assets/`（报告模板）。
- 触发示例：“帮我只读核验这个 C90 算例的功率和能量平衡”“改了 UDF 为什么结果没变”“功率到了但温度不涨”“Fluent MCP 连不上怎么办”。
- 边界：默认只读，不修改科研原算例、不自动点火或无人值守长跑；不包含 `server-info`、令牌或本机绝对路径。

## 校验

```bash
python3 scripts/units_energy.py --self-test
python3 scripts/check_udf.py examples/minimal-axisymmetric/udf/lesson_source.c
python3 scripts/energy_balance.py --mdot-in 1e-4 --T-in 300 --mdot-out 1e-4 --T-out 796.8 --q-source 50
python3 scripts/check_repo.py
```

`scripts/check_repo.py` 会检查全库链接、卡片锚点、禁提交文件与绝对路径。
