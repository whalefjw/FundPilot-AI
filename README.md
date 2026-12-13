# FundPilot AI（基金领航）

面向个人投资者的公募基金选择与资产配置研究原型。用户在 Codex 插件入口后输入本次需求，系统检查真实公开数据、构建候选配置、研究基金和板块轮动，并交给另一个独立模型会话审核。报告由人最终决定是否接受；系统不执行交易。

本项目用于 AI Coding in Finance 期末作业。姓名、学号待学生填写。仓库：[whalefjw/FundPilot-AI](https://github.com/whalefjw/FundPilot-AI)。

## 直接生成个人报告

在 Codex 打开本项目，选择 FundPilot 的 **personal-report**，用中文说明总资产、现金、负债、应急及近期预留、持仓代码和市值、投资期限、风险偏好与亏损复核预算。插件会核对缺项，通过研究与独立审核后返回本地报告。已安装的 start 和 allocation 也支持同一套个人入口。

[查看第十四步使用说明与示例输入](docs/step14-guide.md) · [下载单文件 HTML 示例](examples/outputs/step14/report.html) · [计划明细](examples/outputs/step14/plan.json)

已成交后可选择 FundPilot 的 **trade-ledger** 技能，直接用中文登记买卖、到账、分红或更正，并生成本地账本网页。[查看第十五步教程](docs/step15-guide.md) · [查看课程账本](examples/outputs/step15/ledger.html)

用 **investment-review** 选择期间，查看账本的实际盈亏、原计划首笔对照、执行差异与同期沪深300表现。[使用说明](docs/step16-guide.md) · [课程复盘](examples/outputs/step16/report.html)

## 当前可用功能

版本 **0.16.0**，运行宿主为 **Codex 本地 plugin**。Controller 已实现持久状态、锁、调用与时间预算、代码检查、有限修复、暂停恢复和显式人工验收。研究与 Critic 使用两个新的只读 Codex 会话，主要交付为可离线打开的 HTML 报告。

默认研究入口使用真实数据，接口失败时保留缺口。2026年12月13日取得30,786个公开基金及份额目录条目，50只核心基金有956个共同净值观测，覆盖2023年1月3日至2026年12月10日。90个同花顺行业、上证综指和沪深300收盘行情截至12月11日。目录包括多个份额与非开放产品，可交易性需另核。

配置研究包括费用、经理、相关性、证券重叠、行业强弱/趋势/宽度和申购限制。本轮核实26只联接基金与21只目标ETF的关系，并继续追溯已披露股票和黄金合约。网页显示真实已识别比例与未知部分，提供配置/现金情景切换、收益/回撤图、基金筛选与并排比较。完整实时穿透、日频行业估值/拥挤度和客户渠道费用仍有缺口。

## 先试插件入口

[第十三步 · 历史回测](examples/outputs/step13/report.html) 可下载后离线查看。用固定的课程组合比较分批、轮动、防追高与多种退出规则。覆盖真实基金和交易限制，选基与部分风控只能近似复现。[查看结果、局限与复算命令](docs/step13-guide.md)

下载后[打开第十二步分批买入和退出报告](examples/outputs/step12/report.html)。示例沿用第十一步课程持仓。8万元可用现金中，首笔筛查通过1.3万元，5.5万元等待择时或后续批次，1.2万元因暂停申购暂留。展开基金可查看首笔、追加、减持、退出和赎回资金安排。[查看规则与复算](docs/step12-guide.md)

回看[第十一步个人配置报告](examples/outputs/step11/report.html)。首屏按你的资产、预留、已有基金市值、期限与风险预算展示每只还要补买多少。示例原有基金2万元，可投现金8万元，拟补买6.8万元，申购受限的1.2万元留现金。[个人配置用法与口径](docs/step11-guide.md)

也可[打开第十步研究报告](examples/outputs/step10/report.html)。在“经理历任业绩”中输入 110020，查看两位经理管理过的其他基金。打开“为什么选这只”，对照费用、同一时期的收益与回撤，查看备选胜出的情形。已核对80位经理的3,025条份额任职记录，其中45段有独立净值复算。详见[选基案例与复算说明](docs/step10-guide.md)。

也可回看[第九步研究网页](examples/outputs/step9/investor.html)，在“现在值得买吗”逐个展开11个入围行业。示例行情更新至2026年12月11日，基金目录30,786条，完成28只场内ETF比较。行业与大盘条件未满足时，新增行业额度为零。可查看[买入条件、口径与复算方法](docs/step9-guide.md)及[上一版动态选基报告](examples/outputs/step8/report.html)。搜索167301可核对保险持仓，搜索516310可查看银行ETF。

在已安装插件的 Codex 中选择 **FundPilot start** 或 **FundPilot allocation**，再输入需求，例如：

> 课程示例。总资产35万元，负债8万元，现金13.5万元。应急预留3万元，近期还本1.5万元，其他计划支出1万元。基金市值110020有8000元，000051有5000元，006409有4000元，050025有3000元。剩余现金都可投入，期限5年，中等风险，亏损1.5万元时复核，保留持仓，请生成分批买入、减仓及退出预案，说明赎回后资金去向。

实际使用时换成本次客户的需求。CLI 可通过 `/skills` 选择该 Skill，或通过 `$` 菜单提及；桌面使用技能/插件选择器。没有注册名为 `/fundpilot` 的原生命令。缺少关键需求时入口会合并追问，不套用示例参数，也不要求客户手填 JSON。

安装与完整步骤见[插件教程](docs/codex-plugin-guide.md)。[本次报告及证据](examples/outputs/step12/)、[旧版固定候选池](examples/outputs/step7/)和[此前宽基配置报告](examples/outputs/step6/)分别归档。每份报告的模型审核与人工验收状态见页首。

## 环境与运行

已验证 Windows、Python 3.9.18。离线数学核心仅用标准库。实时采集依赖 `requirements-live.txt`；从保存的真实快照生成研究证据还需要原生 `pdftotext`，用于解析中证官网 PDF。模型研究需要已登录的 Codex CLI 和网络；本项目不另接付费数据 API。Codex 模型服务是否收费取决于用户自己的账户。

完整测试包含真实快照及PDF集成检查，也需要pdftotext；只运行标准库数学核心可用`python -m unittest discover -s tests -p test_core.py -v`。

在项目根目录运行：

```powershell
python -m unittest discover -s tests -v
python scripts/run_workflow.py start --run-dir runs/my-research --snapshot data/real/2026-12-13-market --request examples/requests/sector-verification.json
python scripts/run_workflow.py status --run-dir runs/my-research
```

上述需求文件是明确标记的课程验证参数，不代表仓库作者或当前用户的财务情况。真实客户的 intake 与运行产物放在被忽略的 `runs/`，不要提交。输出目录必须是新目录。完整流程会调用真实模型；不运行模型也可直接查看已归档的输出和证据。

重新取数时选择新的快照目录：

```powershell
python -m pip install -r requirements-live.txt
python scripts/collect_real_data.py --output data/real/new-snapshot
python scripts/collect_investor_inputs.py --snapshot data/real/new-snapshot --output data/decision-inputs/new-snapshot/YYYY-MM-DD
```

采集入口先取得官方估值 PDF 与行业即时宽度，再收集基金和行业历史，成功后才会封存并更新 `data/real/latest.json`。封存后禁止覆盖，失败保留具体错误，基金数据过期会阻止研究。各来源观察期不同，不能把最新取得的月报称为当天估值。

## 文件入口

| 文件 | 用途 |
| --- | --- |
| [第五步教程](docs/step5-guide.md) | 基金扩池、多层穿透、网页阅读与运行方式 |
| [HTML研究报告](examples/outputs/step8/report.html) | 行业筛选、基金查询、同指数ETF选择、买入位置、风险金额与宽基替代情景 |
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
