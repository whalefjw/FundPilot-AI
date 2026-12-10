# FundPilot AI（基金领航）

面向个人投资者的公募基金选择与资产配置研究原型。用户在 Codex 插件入口后输入本次需求，系统检查真实公开数据、构建候选配置、研究基金和板块轮动，并交给另一个独立模型会话审核。报告由人最终决定是否接受；系统不执行交易。

本项目用于 AI Coding in Finance 期末作业。姓名、学号待学生填写。仓库：[whalefjw/FundPilot-AI](https://github.com/whalefjw/FundPilot-AI)。

## 当前可用功能

版本 **0.4.1**，运行宿主为 **Codex 本地 plugin**。Controller 已实现持久状态、锁、调用与时间预算、代码检查、有限修复、暂停恢复和显式人工验收。研究与 Critic 使用两个新的只读 Codex 会话。

默认研究入口使用真实数据，不存在接口失败后切换模拟数据的路径。2026-12-10 已封存 13 只真实基金、90 个同花顺行业、沪深300基准、CPI/PMI/LPR、公开费用和持仓，以及中证官网月度估值资料。基金共有 954 个对齐观测，2023-01-03 至 2026-12-08；行业历史截至 2026-12-09。覆盖范围是这个小型基金池，尚非全市场选基。

配置研究包括实际费用、经理披露、净值收益相关性、部分公开直接持仓重叠、行业强弱/趋势/宽度和申购限制。行业信号用于观察，尚未获准据此自动调整战略权重。ETF 完整穿透、日频行业估值/拥挤度和客户渠道交易成本仍有缺口，不能由模型编造。

## 先试插件入口

在已安装插件的 Codex 中选择 FundPilot 的 **start** Skill，再输入需求，例如：

> 这是课程验证示例：10万元，投资5年，中等风险，保留5%应急现金，历史回撤达到15%时复核，单只基金最多30%。请生成真实数据研究报告。

实际使用时换成本次客户的需求。CLI 可通过 `/skills` 选择该 Skill，或通过 `$` 菜单提及；桌面使用技能/插件选择器。没有注册名为 `/fundpilot` 的原生命令。缺少关键需求时入口会合并追问，不套用示例参数，也不要求客户手填 JSON。

安装与完整步骤见 [插件教程](docs/codex-plugin-guide.md)，Controller 原理和验证见 [第四步教程](docs/step4-guide.md)。

## 环境与运行

已验证 Windows、Python 3.9.18。离线数学核心仅用标准库。实时采集依赖 `requirements-live.txt`；从保存的真实快照生成研究证据还需要原生 `pdftotext`，用于解析中证官网 PDF。模型研究需要已登录的 Codex CLI 和网络；本项目不另接付费数据 API。Codex 模型服务是否收费取决于用户自己的账户。

在项目根目录运行：

```powershell
python -m unittest discover -s tests -v
python scripts/run_workflow.py start --run-dir runs/my-research --request examples/requests/verification_request.json
python scripts/run_workflow.py status --run-dir runs/my-research
```

上述需求文件是明确标记的课程验证参数，不代表仓库作者或当前用户的财务情况。真实客户的 intake 与运行产物放在被忽略的 `runs/`，不要提交。输出目录必须是新目录。完整流程会调用真实模型；不运行模型也可直接查看已归档的输出和证据。

重新取数时选择新的快照目录：

```powershell
python -m pip install -r requirements-live.txt
python scripts/collect_real_data.py --output data/real/new-snapshot
```

采集入口先取得官方估值 PDF 与行业即时宽度，再收集基金和行业历史，成功后才会封存并更新 `data/real/latest.json`。封存后禁止覆盖，失败保留具体错误，基金数据过期会阻止研究。各来源观察期不同，不能把最新取得的月报称为当天估值。

## 文件入口

| 文件 | 用途 |
| --- | --- |
| [第四步教程](docs/step4-guide.md) | 本次 Controller、真实数据、恢复和改进过程 |
| [插件教程](docs/codex-plugin-guide.md) | 安装、按次输入需求、状态命令和七个 Skills |
| [数据来源与缺口](docs/data-sources.md) | 用户 report 的结论、替代源、口径和更新要求 |
| [第四步验证](docs/step4-verification.md) | 实际运行、测试、独立审核及恢复证据 |
| [真实报告](examples/outputs/step4/report.md) | 真实市场数据与课程验证需求生成的报告 |
| [首次真实报告](examples/outputs/step4-baseline/report.md) | 改进前的历史基线及 Critic 提示 |
| [公司设计](docs/company-design.md) / [作业对照](docs/assignment-map.md) | 客户、产品、角色及老师要求 |
| [开发计划](docs/development-plan.md) / [产品路线](docs/product-roadmap.md) | 已完成工作和后续验收条件 |
| [计算方法](docs/calculation-methods.md) | 指标、资产约束、资金舍入和历史路径 |

`src/fundpilot/` 为通用核心；`plugins/fundpilot/` 为插件、角色、提示词、Skills 和打包 runtime；`data/real/` 保存有 SHA256 的真实源文件；`evidence/step4/` 保存验证记录。`data/synthetic/`、第二/三步演示只保留作历史教学与数学测试；生产研究入口不会回退使用它们。

## 开发与提交

关键变更保留有意义的 Git 提交。最终仍需真实新日期更新案例、最终人工验收、补全姓名和学号，以及干净目录复现和打包验证。历史风险不是未来亏损上限，战略模板不是最优组合证明。

最终压缩包命名为实际学号加 `-aic.zip`，必须包含完整隐藏 `.git/` 和历史，不能以 GitHub Download ZIP 或 `git archive` 代替。凭据、账户日志及私人客户需求不得进入文件或历史。
