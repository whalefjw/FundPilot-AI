# FundPilot AI（基金领航）

FundPilot 是面向个人投资者的 **Codex 本地公募基金研究插件**。你可以用中文描述资产和持仓，查看基金配置及分批买卖条件，将实际成交记入账本，再按期间复盘和检验策略。当前版本 **0.17.0**。

- **作者与产品负责人** Eva（GitHub [whalefjw](https://github.com/whalefjw)）
- **课程** AI Coding in Finance · Fall 2026 · 个人期末作业
- **GitHub 仓库** [whalefjw/FundPilot-AI](https://github.com/whalefjw/FundPilot-AI)

## 公司、客户与产品

**基金领航（FundPilot AI）** 服务研究时间有限、希望用公募基金配置资产的个人投资者。客户需要把期限、应急预留、已有持仓和可承受亏损转成一份可以理解、核对和持续复查的方案。产品将公开基金披露、市场和行业数据、确定性计算及独立审核汇总到离线 HTML 报告中。客户可以先核对应急金、本轮首笔和等待条件，再查看逐只基金的选择依据，成交后用记账和复盘核对执行结果。

**质量如何判断** 看资金和持仓能否对账、关键指标能否用冻结数据复算、配置信号是否遵守风险预算和已核实的申赎状态、审核是否对应当前报告版本，以及中断后的运行能否保留已验证成果。[公司设计与产品范围](docs/company-design.md)

## 团队与工作流

```mermaid
flowchart TD
    Client["客户提供期限、资产与风险约束"] --> Controller["Python Controller 校验输入和运行预算"]
    Controller --> Evidence["数据准备与确定性计算，冻结快照、指标和候选配置"]
    Evidence --> Research["Codex 研究会话负责市场、选基与配置解释"]
    Research --> Gate["代码检查引用、约束和版本"]
    Gate --> Critic["独立 Codex Critic 只读核对研究稿和证据"]
    Critic --> Decision{"当前版本有阻断问题？"}
    Decision -->|有，预算允许| Repair["Controller 冻结修订意见"]
    Repair --> Research
    Decision -->|有，预算耗尽| Stop["记录问题及终止状态"]
    Decision -->|无且通过交付检查| Report["生成 HTML、Markdown 和计划 JSON，待人工验收"]
    Report --> Owner{"产品负责人验收"}
    Owner -->|确认采用| Followup["客户确认实际成交后记账，再复盘与检验策略"]
```

研究侧将数据、市场、选基与配置职责合并在一个 Codex 会话里，独立 Critic 在新的只读会话中重新核对。Python 负责按顺序交接输入、计算结果、草稿和审核意见，并保存运行状态、文件摘要和调用预算。暂停后可以从安全检查点恢复，恢复前会重验输入、产物和版本。

| 角色 | 输入与知识来源 | 工具与 Skills | 输出、权限及交接 |
| --- | --- | --- | --- |
| 数据准备 | 公开基金披露、净值、行业指数与交易状态 | `data`、采集脚本、快照校验 | 生成可追溯的数据快照和缺口说明，交给计算与研究 |
| 市场与行业 | 宽基、行业收益、趋势、估值及产品映射 | `rotation`、Python 行业排序和择时计算 | 提交观察名单与入场条件，供选基与配置使用 |
| 基金研究 | 同类产品、经理任期、费率、持仓与风险指标 | `selection`、`research`、指标和穿透计算 | 在冻结证据上解释选择、备选与风险，交给配置 |
| 配置 | 客户约束、持仓、候选基金与预算 | `allocation`、账户和执行规则计算 | 提交配置解释及分批方案，遵守产品池、风险和资金约束 |
| 独立审核 | 冻结证据、研究稿与文件摘要 | `review`、独立 Critic 提示词与输出结构 | 在只读会话提出问题和严重程度，交 Controller 检查与分派 |
| Controller 与产品负责人 | 客户需求、计算约束、审核意见和运行状态 | `start`、Python 状态与验收命令 | Controller 执行检查、暂停、恢复和交付。负责人保留金融假设、风险政策、策略启用和最终验收决定 |

确定性计算由 [Python 核心](src/fundpilot/) 完成。入口包括 [账户和分配](src/fundpilot/account.py)、[组合与约束](src/fundpilot/portfolio.py)、[收益率和回撤](src/fundpilot/metrics.py)、[执行条件](src/fundpilot/execution.py)及[期间复盘](src/fundpilot/review_period.py)。模型负责解释证据、提出比较判断和审核问题。代码检查金额、权重、净值和证据版本，控制可交付状态。[完整角色合同](plugins/fundpilot/references/roles.md)

## 从哪一个 Skill 开始

| 我想做什么 | 在 Codex 里选 | 会得到什么 |
| --- | --- | --- |
| 第一次做基金配置，或已有基金想调整 | [personal-report](plugins/fundpilot/skills/personal-report/SKILL.md) | 本地 HTML、逐只基金计划、现金安排及独立审核 |
| 已经买入、赎回或收到款项 | [trade-ledger](plugins/fundpilot/skills/trade-ledger/SKILL.md) | 本地交易流水、剩余份额、可用现金和待到账款 |
| 想弄清这段时间到底赚亏多少 | [investment-review](plugins/fundpilot/skills/investment-review/SKILL.md) | 账户、计划首笔和指数的区间对照，逐只基金归因 |
| 想验证策略是否值得调整 | [strategy-evolution](plugins/fundpilot/skills/strategy-evolution/SKILL.md) | 冻结提案、历史和前瞻检验、独立审核及版本状态 |
| 先看看分批、定投和轮动的历史差别 | [backtest](plugins/fundpilot/skills/backtest/SKILL.md) | 固定课程账户回测，含交易明细和成本对比 |

打开 FundPilot-AI 工作区，在 Codex 桌面从插件或技能选择器进入，CLI 可通过 `/skills` 选择。选择后直接输入中文。入口会合并核对缺项。 [安装与操作教程](docs/codex-plugin-guide.md)

## 安装与运行环境

在能访问本仓库的情况下克隆或更新，接着在项目根目录执行。示例使用 PowerShell，命令和目录可按本机调整。

```powershell
git clone https://github.com/whalefjw/FundPilot-AI.git
Set-Location FundPilot-AI
python scripts/build_plugin.py
codex plugin marketplace add .
codex plugin add fundpilot@fundpilot-local --json
```

已添加市场的用户，拉取更新后重新 build，再刷新已安装插件。打开新 Codex 会话后选择技能。本项目使用本地仓库市场。[OpenAI 插件市场说明](https://developers.openai.com/plugins/build/plugins)

- **阅读已归档的 HTML**只需浏览器。**运行离线计算**需要 Python，已在 Windows 和 Python 3.9.18 验证，离线计算使用标准库。
- **生成经独立审核的配置报告**需要配套封存数据、`pdftotext`、已登录的 Codex CLI 和网络。研究与 Critic 分别使用新的只读会话。
- **更新行情**安装 `requirements-live.txt`。目前使用公开源，模型服务按自己的 Codex 账户使用。 [数据来源与更新方法](docs/data-sources.md)

### 复现一次课程配置报告

在已有完整项目目录的情况下，从项目根目录运行以下命令。每次启动使用新的运行目录名。课程输入是公开的示例账户。

```powershell
$tool = "plugins/fundpilot/scripts/fundpilot_tools.py"
$run = "runs/aic-demo-01"
python -X utf8 $tool profile --request examples/requests/account-verification.json
python -X utf8 $tool report --project-root . --run-dir $run --request examples/requests/account-verification.json
python -X utf8 $tool status --run-dir $run
```

新报告需要日期适用的封存数据。若本地行情快照已过期，按数据指南更新后再发起研究。完全离线评阅时，可以直接打开已归档的报告，并运行下面的测试。[已归档课程报告](examples/outputs/step14/report.html) · [数据更新指南](docs/data-sources.md)

## 功能与实际输入

### 个人配置和选基

例如选择 **personal-report** 后输入以下课程场景。实际使用时填写你的数据和约束。

> 总资产 35 万元，负债 8 万元，现金 13.5 万元。预留应急 3 万元、还本 1.5 万元和其他支出 1 万元。持有 110020 市值 8,000 元、000051 市值 5,000 元、006409 市值 4,000 元、050025 市值 3,000 元。保留已有持仓，其余现金可投入。期限 5 年，中等风险，组合亏损 1.5 万元时复核。请生成配置报告，列出首笔、后续加减仓和退出条件。

- **资产与现金**按期初现金、预留、负债和既有持仓核算。首屏把本轮首笔、等待条件及暂留资金分开，因此可以直接核对可用现金。
- **每只基金**给出配置理由、已有金额、拟补额度、分批与退出条件，并提示费率、申赎状态和回款安排。
- **同类对比与经理履历**展示同一期间的区间收益、年化收益和回撤，并列出可复算的历任产品表现与同类取舍。ETF 联接关系可继续查看已披露的底层股份、债券和合约。
- **行业与择时**先筛行业，再核对候选基金跟踪标的、申购资格、估值及追高风险。网页可搜基金代码、名称或行业。入围行业有对应的继续观察、等待或执行条件。
- **证据与风险**提供历史图、费用口径、原始证据和独立审核。最终人工验收前，报告状态为待人工验收。

课程数据快照收录了 **30,786 个基金及份额条目**，其中 **50 只核心基金**有 956 个共同净值观测，行业初筛覆盖 **90 个行业**。目录查询与有完整研究证据的基金覆盖范围不同。完整实时穿透、日频行业估值、渠道实际费用仍按可得数据在报告上标注。 [打开配置报告示例](examples/outputs/step14/report.html) · [个人配置指南](docs/step14-guide.md)

### 实际交易、复盘与策略改进

1. **trade-ledger** 可以说“我已按原计划买入 006409，实扣金额 8,000 元，费用 4 元、成交 7,300 份，请记账”。可记录部分成交、转入转出、分红、回款、更正和原计划编号。账本保留交易理由与更正历史。 [课程账本](examples/outputs/step15/ledger.html) · [记账指南](docs/step15-guide.md)
2. **investment-review** 可以说“复盘 personal 账本 11 月 2 日到 12 月 10 日，和原计划及沪深 300 比较”。复盘把外部入金出金与投资盈亏分别列示，核对卖出回款、费用、各基金贡献和金额差异。计划对照采用首次复核日成交、零交易费的首笔情景。 [课程复盘](examples/outputs/step16/report.html) · [复盘指南](docs/step16-guide.md)
3. **strategy-evolution** 可以说“用这份复盘生成并验证一个规则提案，解释执行偏差”。当前候选检验暂缓买入行业 ETF 的做法。历史切分用于回顾，启用需要规则冻结后 120 个交易日、两档成本下达标、同版本独立审核和用户确认。可按版本回退。 [课程提案](examples/outputs/step17/report.html) · [版本管理指南](docs/step17-guide.md)
4. **backtest** 可以说“比较课程组合一次买入、定投、分批、轮动、防追高和止盈止损，给我网页”。报告带区间和年化收益、回撤、不同市场阶段、交易成本和逐笔流水。 [打开回测](examples/outputs/step13/report.html) · [回测口径](docs/step13-guide.md)

## 全部 12 个 Skills

| Skill | 定位 | 输入 | 主要输出 |
| --- | --- | --- | --- |
| [personal-report](plugins/fundpilot/skills/personal-report/SKILL.md) | 个人配置主入口 | 资产负债、现金预留、持仓、期限和风险条件 | 整合 HTML、计划编号、策略编号、冻结证据 |
| [start](plugins/fundpilot/skills/start/SKILL.md) | 兼顾个人配置与独立新资金研究 | 本次自然语言需求和约束 | 规范化需求、运行状态和已审核研究 |
| [allocation](plugins/fundpilot/skills/allocation/SKILL.md) | 配置与执行安排 | 风险预算、已有仓位、候选基金 | 目标与缺口、首笔金额、加减仓和退出复核 |
| [data](plugins/fundpilot/skills/data/SKILL.md) | 数据准备与质量核对 | 行情、基金披露、份额、估值日期 | 可用样本、可追溯来源及缺失项 |
| [selection](plugins/fundpilot/skills/selection/SKILL.md) | 同类基金选择 | 产品、经理、费用、风险与持仓数据 | 同类比较、适用场景、入选与排除依据 |
| [rotation](plugins/fundpilot/skills/rotation/SKILL.md) | 行业研究 | 相对强弱、市场趋势、估值、可交易产品 | 行业观察名单、基金映射和入场条件 |
| [research](plugins/fundpilot/skills/research/SKILL.md) | 综合研究 | 客户约束和冻结计算证据 | 引用证据的研究稿及风险说明 |
| [review](plugins/fundpilot/skills/review/SKILL.md) | 独立 Critic | 冻结研究、证据及摘要 | 结构化审核、阻断问题和改进意见 |
| [backtest](plugins/fundpilot/skills/backtest/SKILL.md) | 可复现的课程回测 | 第十三步封存历史和固定策略 | 策略对照 HTML、收益路径、交易 CSV |
| [trade-ledger](plugins/fundpilot/skills/trade-ledger/SKILL.md) | 登记已确认成交和到账 | 日期、代码、金额、份额、费用、理由 | 本地 SQLite 账本、余额、持仓与 HTML |
| [investment-review](plugins/fundpilot/skills/investment-review/SKILL.md) | 按期间复盘 | 账本、起止日期、原计划、行情或同日对账单 | 账户收益、基准、逐只盈亏和执行差异 |
| [strategy-evolution](plugins/fundpilot/skills/strategy-evolution/SKILL.md) | 策略实验和版本管理 | 复盘 JSON、基准历史、后续真实行情 | 归因、前瞻门槛、独立审核、版本与回退记录 |

## 数据与文件

| 目录或文档 | 用途 |
| --- | --- |
| [插件源码](plugins/fundpilot/) | 清单、Skills、角色提示词、结构定义和随插件安装的运行代码 |
| [本地插件市场](.agents/plugins/marketplace.json) / [基金池配置](config/fund-universe.json) | 插件发现入口与默认研究基金池 |
| [角色提示词](plugins/fundpilot/prompts/) / [输出结构](plugins/fundpilot/schemas/) | 研究、独立审核及策略检验的交接格式 |
| [计算核心](src/fundpilot/) / [测试](tests/) | 可复算的 Python 核心、封存校验、控制流程 |
| [采集与构建脚本](scripts/) / [公开数据依赖](requirements-live.txt) | 更新真实数据、构建本地插件及复核报告 |
| [封存市场数据](data/real/) / [数据口径](docs/data-sources.md) | 基金、行业、指数及其公开来源 |
| [输入示例](examples/requests/account-verification.json) / [计划输出](examples/outputs/step14/plan.json) | 明确标记的模拟账户、首笔金额、触发条件和计划编号 |
| [课程输出](examples/outputs/) / [验证证据](evidence/) | 示例报告、研究证据及测试记录 |
| [计算方法](docs/calculation-methods.md) / [步骤计划](docs/development-plan.md) | 指标口径和每步验收条件 |
| [课程要求对照](docs/assignment-map.md) / [公司设计](docs/company-design.md) | 课程交付及角色设计 |

私人需求、交易账本、复盘和版本状态写入 Git 忽略的 `runs/`。已登录的 Codex 会话处理研究与审核所需的信息；直接打开 HTML 可离线阅读。GitHub 的账户和成交记录均为课程示例。策略研究与账本工具没有交易接口。

## 验证、更新与恢复证据

| 检查项 | 已保存的证据 |
| --- | --- |
| 配置、证据与审核可核对 | [配置流程记录](examples/outputs/step14/execution-record.json)保留两次模型交接及交付文件摘要。[资金复算](evidence/step14/execution-check.json)核对金额和交易状态。[页面验证](evidence/step14/browser-check.json)记录桌面和手机检查。 |
| 数据更新保留已验证版本 | [更新保护记录](evidence/step4/update-guard.json)说明一次真实采集返回了重复行业、被校验拒绝的经过。此前封存快照保留，官方估值 PDF 可从缓存按原字节复现。 |
| 中断后从检查点恢复 | [暂停与恢复记录](evidence/step4/recovery-record.json)记录暂停后从新进程恢复，复用同一份研究和证据，再完成独立审核。 |
| 审核意见推动改进 | [诊断改进记录](evidence/step4/evolution-record.json)记录补充相关性、持仓重叠及申赎限制的背景与验证。[策略候选审核](examples/outputs/step17/audit.json)记录历史回顾后的前瞻样本缺口和阻断结论。 |

### 运行测试

```powershell
python -m unittest discover -s tests -v
```

完整测试包含真实数据和 PDF 核对，需要 `pdftotext`。

## 课程提交清单

1. 在现有本地项目目录完成并提交最终改动，保留记录设计、实现、修复和验证的完整 Git 历史。用 `git rev-parse --is-shallow-repository` 检查，结果应为 `false`。
2. 将现有本地项目的全部交付物与完整隐藏目录 `.git/` 放进同一个 ZIP。用实际学号替换文件名中的 `studentID`，提交 `studentID-aic.zip`。GitHub 的 **Download ZIP** 和 `git archive` 都不包含课程要求的完整 Git 历史。
3. 从 ZIP 解压验证，在没有远端仓库访问权限的情况下仍能打开 README、代码、Skills、提示词、示例与证据，并查看完整提交历史。归档文件和 Git 历史都应排除凭据、私人客户数据及其他秘密。
