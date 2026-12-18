# 第三方材料与排除清单

## 本仓库没有收录

| 类别 | 例子 | 处理 |
|---|---|---|
| 原始算例与场文件 | `*.cas.h5`、`*.dat.h5`、`*.msh`、检查点、`.npz` | 只讲参数、方法和结论，不提交 |
| 编译产物与临时目录 | `libudf/`、`*.dll`、`*.lib`、`*.exp`、`__pycache__/`、`.trn`、`.trn` 日志 | `.gitignore` 排除 |
| 论文与实验数据原件 | 期刊 PDF、数字化曲线、论文全文或大段翻译 | 只给 DOI / 链接与自己的核对笔记 |
| 他人代码与资料 | 同学交付的 UDF、参考项目、第三方求解器源码、旧网格 | 不收录；需要时给链接与改动说明 |
| 私有物性表 | 原 `air.xlsx` 衍生的完整 C 物性表 | 不收录；正文只引用公开数值做对比，并注明原表来源不明 |
| 本机环境信息 | 个人路径、账号、许可证、`serverinfo` / `server-info` 文件、日志中的主机名 | 一律用占位符或删去 |
| AI 生成的阶段报告 | 各版本汇报 PDF、HTML 汇总 | 仅作线索，不整份搬运；关键结论已回查源码/日志后重写 |

## 引用与链接的外部资料

- Ansys Fluent 文档（User's Guide、Customization Manual / UDF Manual）：链接到 Ansys 官方帮助，内容需自行用账号访问；本仓库不复制截图或正文。
- PyFluent：<https://github.com/ansys/pyfluent>（MIT），文档 <https://fluent.docs.pyansys.com/>。
- Ansys Fluent MCP（`ansys-fluent-mcp`）：Apache-2.0；本仓库只写配置方法与经验，不附带其代码。
- Cantera、Mutation++：仅作为物性交叉核对工具被提及，不附带源码或生成表。

## 关于旧项目

`ICP-Plasma-Simulation-and-Power-Control-Toolkit` 中的内容由项目作者自行决定许可与发布范围；本仓库不是它的镜像，也不对其中任何文件再授权。