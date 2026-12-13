# FundPilot AI（基金领航）

FundPilot 是面向个人投资者的 **Codex 本地公募基金研究插件**。你可以用中文描述资产和持仓，查看基金配置及分批买卖条件，将实际成交记入账本，再按期间复盘和检验策略。当前版本 **0.17.0**。项目用于 AI Coding in Finance 期末作业。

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

- **阅读网页与本地计算**需要浏览器和 Python。Windows 和 Python 3.9.18 已在项目中验证，离线计算使用标准库。
- **生成经独立审核的配置报告**需要配套封存数据、`pdftotext`、已登录的 Codex CLI 和网络。研究与 Critic 分别使用新的只读会话。
- **更新行情**安装 `requirements-live.txt`。目前使用公开源，模型服务按自己的 Codex 账户使用。 [数据来源与更新方法](docs/data-sources.md)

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
| [计算核心](src/fundpilot/) / [测试](tests/) | 可复算的 Python 核心、封存校验、控制流程 |
| [封存市场数据](data/real/) / [数据口径](docs/data-sources.md) | 基金、行业、指数及其公开来源 |
| [课程输出](examples/outputs/) / [验证证据](evidence/) | 示例报告、研究证据及测试记录 |
| [计算方法](docs/calculation-methods.md) / [步骤计划](docs/development-plan.md) | 指标口径和每步验收条件 |
| [课程要求对照](docs/assignment-map.md) / [公司设计](docs/company-design.md) | 课程交付及角色设计 |

私人需求、交易账本、复盘和版本状态写入 Git 忽略的 `runs/`。已登录的 Codex 会话处理研究与审核所需的信息；直接打开 HTML 可离线阅读。GitHub 的账户和成交记录均为课程示例。策略研究与账本工具没有交易接口。

### 重新验证

```powershell
python -m unittest discover -s tests -v
```

完整测试包含真实数据与 PDF 核对。数据刷新及课程提交规则见[数据指南](docs/data-sources.md)和[作业对照](docs/assignment-map.md)。正式打包时使用真实学号命名 `学号-aic.zip` 并保留完整 Git 历史。
