# FundPilot AI（基金领航）

面向个人投资者的公募基金选择与资产配置研究原型。用户在 Codex 插件入口后输入本次需求，系统检查真实公开数据、构建候选配置、研究基金和板块轮动，并交给另一个独立模型会话审核。报告由人最终决定是否接受；系统不执行交易。

本项目用于 AI Coding in Finance 期末作业。姓名、学号待学生填写。仓库：[whalefjw/FundPilot-AI](https://github.com/whalefjw/FundPilot-AI)。

## 当前可用功能

版本 **0.6.1**，运行宿主为 **Codex 本地 plugin**。Controller 已实现持久状态、锁、调用与时间预算、代码检查、有限修复、暂停恢复和显式人工验收。研究与 Critic 使用两个新的只读 Codex 会话，主要交付为可离线打开的HTML报告。

默认研究入口使用真实数据，不存在接口失败后切换模拟数据的路径。2026-12-10已取得30,751个公开基金/份额目录条目，将详细数据研究池扩展到50只，并封存90个同花顺行业、沪深300基准、宏观与公开披露。目录不是可买清单或全市场优选。基金有954个共同观测，2023-01-03至2026-12-08；行业历史截至2026-12-09。

配置研究包括费用、经理、相关性、证券重叠、行业强弱/趋势/宽度和申购限制。本轮核实26只联接基金与21只目标ETF的关系，并继续追溯已披露股票和黄金合约。网页显示真实已识别比例与未知部分，提供配置/现金情景切换、收益/回撤图、基金筛选与并排比较。完整实时穿透、日频行业估值/拥挤度和客户渠道费用仍有缺口。

## 先试插件入口

也可以直接打开[配置研究网页](examples/outputs/step5-preview/report.html)，输入六位基金代码。50只详细基金提供离线档案和可下载的总回报序列。目录内其他份额可打开对应的档案、净值、经理、费率、持仓和公告。网页逐只列出同组备选和不利证据，并演示改变权重时的收益与回撤、行业名次变化和披露持仓交集。示例使用课程输入，审核状态见报告页首。

在已安装插件的 Codex 中选择 FundPilot 的 **start** Skill，再输入需求，例如：

> 这是课程验证示例：10万元，投资5年，中等风险，保留5%应急现金，历史回撤达到15%时复核，单只基金最多30%。请生成真实数据研究报告。

实际使用时换成本次客户的需求。CLI 可通过 `/skills` 选择该 Skill，或通过 `$` 菜单提及；桌面使用技能/插件选择器。没有注册名为 `/fundpilot` 的原生命令。缺少关键需求时入口会合并追问，不套用示例参数，也不要求客户手填 JSON。

安装与完整步骤见[插件教程](docs/codex-plugin-guide.md)。2026-12-12 已完成新的真实研究和独立审核，研究报告仍待人工验收。之前的网络超时与计算预览作为历史记录保留。[查看完整报告和核验文件](examples/outputs/step6/)

## 环境与运行

已验证 Windows、Python 3.9.18。离线数学核心仅用标准库。实时采集依赖 `requirements-live.txt`；从保存的真实快照生成研究证据还需要原生 `pdftotext`，用于解析中证官网 PDF。模型研究需要已登录的 Codex CLI 和网络；本项目不另接付费数据 API。Codex 模型服务是否收费取决于用户自己的账户。

完整测试包含真实快照及PDF集成检查，也需要pdftotext；只运行标准库数学核心可用`python -m unittest discover -s tests -p test_core.py -v`。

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
| [第五步教程](docs/step5-guide.md) | 基金扩池、多层穿透、网页阅读与运行方式 |
| [HTML研究报告](examples/outputs/step6/report.html) | 按代码查档案、逐只同类取舍、权重情景、轮动与持仓交集 |
| [第五步验证](docs/step5-verification.md) | 实际独立审核、浏览器与测试证据 |
| [第四步教程](docs/step4-guide.md) | 本次 Controller、真实数据、恢复和改进过程 |
| [插件教程](docs/codex-plugin-guide.md) | 安装、按次输入需求、状态命令和七个 Skills |
| [数据来源与缺口](docs/data-sources.md) | 用户 report 的结论、替代源、口径和更新要求 |
| [第四步验证](docs/step4-verification.md) | 实际运行、测试、独立审核及恢复证据 |
| [真实报告](examples/outputs/step4/report.md) | 真实市场数据与课程验证需求生成的报告 |
| [首次真实报告](examples/outputs/step4-baseline/report.md) | 改进前的历史基线及 Critic 提示 |
| [公司设计](docs/company-design.md) / [作业对照](docs/assignment-map.md) | 客户、产品、角色及老师要求 |
| [开发计划](docs/development-plan.md) / [产品路线](docs/product-roadmap.md) | 已完成工作和后续验收条件 |
| [计算方法](docs/calculation-methods.md) | 指标、资产约束、资金舍入和历史路径 |

`src/fundpilot/`为通用核心；`plugins/fundpilot/`为插件、角色、提示词、Skills及runtime；`config/fund-universe.json`配置数据研究池；`data/real/`保存真实来源与SHA256；`evidence/step4/`和`evidence/step5/`保存验证记录。Node/Playwright仅用于开发时浏览器检查，打开报告不需要Node、服务器或CDN。历史模拟数据只保留作教学和数学测试。

## 开发与提交

关键变更保留有意义的 Git 提交。最终仍需真实新日期更新案例、最终人工验收、补全姓名和学号，以及干净目录复现和打包验证。历史风险不是未来亏损上限，战略模板不是最优组合证明。

最终压缩包命名为实际学号加 `-aic.zip`，必须包含完整隐藏 `.git/` 和历史，不能以 GitHub Download ZIP 或 `git archive` 代替。凭据、账户日志及私人客户需求不得进入文件或历史。
