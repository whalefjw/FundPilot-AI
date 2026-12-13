# Codex 本地插件使用教程

本项目使用 `fundpilot@fundpilot-local`，当前版本0.16.0。插件包含Skills、角色合同、提示词和Python runtime。模型调用使用本机Codex已登录配置，完整研究输出report.html。选择 **personal-report** 直接输入中文需求，生成[整合报告与计划编号](step14-guide.md)。选择 **trade-ledger** 记录实际成交、回款或更正。[查看账本用法](step15-guide.md)。选择 **investment-review** 复盘资金、收益和计划执行。[复盘用法](step16-guide.md)。选择 backtest 可运行[第十三步历史检验](step13-guide.md)。查看[第十二步分批建仓与退出](step12-guide.md)区分首笔、后续批次、卖出复核和现金去向。查看[第十一步个人配置命令](step11-guide.md)了解已有持仓和现金预算计算。查看[第十步履历与同类取舍](step10-guide.md)了解经理任期、滚动对照和独立复算。查看[第九步数据准备与买入条件](step9-guide.md)了解市场、行业和产品的三层检查。

## 第一步：安装或刷新

以下命令在项目根目录执行：

```powershell
python scripts/build_plugin.py
codex plugin marketplace add D:\kimi-projects\FundPilot-AI --json
codex plugin add fundpilot@fundpilot-local --json
codex plugin list --marketplace fundpilot-local --json
```

marketplace已添加时只需刷新plugin。后续会话可在插件或技能选择器中选择FundPilot。

## 第二步：在入口后输入本次需求

CLI 输入 `/skills` 选择 FundPilot 的 **personal-report**、**start** 或 **allocation**，或通过 `$` 菜单提及 Skill；桌面使用插件/技能选择器。选择后写自然语言，不必编辑 JSON。例如：

> 课程示例。总资产46万元，负债6万元，现金18万元，另外有000051市值2万元和006409市值1万元。应急留4万元，预留还本2万元，其他支出3万元。这次最多再投7万元，期限4年，进取型，亏1.2万元时复核。请生成配置报告，列出首笔金额和加减仓、退出及到账后资金安排。

正式使用时写真实客户参数，不必沿用示例。回撤阈值用于历史风险复核，不能理解为保证未来最多亏损15%。只写“帮我选基金”时，入口会追问金额、期限、风险偏好、流动性和回撤复核阈值。

需要行业配置时，可在需求后加上“我能买场内ETF。行业仓位最多占本金5%，按行业基金自身历史最大回撤估算，这部分对本金造成的损失希望控制在1%以内。”也可以写“我只买场外基金”或“行业只观察”。系统按输入保留应急与核心资产预算，再计算可从境内股票转出的金额。缺少场内权限或正的行业额度时，行业新增金额为零。客户渠道费率和当前可买状态须另行核对。[行业研究导读](step7-guide.md)

官方入口说明见 [Codex Skills](https://learn.chatgpt.com/docs/build-skills)。本地没有注册 `/fundpilot` 原生 slash command；入口 Skill 实现的是选择命令后输入需求的体验。

## 第三步：观察一次完整运行

start Skill 提取需求，保存去除身份信息的输入摘要与结构化 intake 到项目 `runs/`，然后调用插件内的 Python 工具。参数不是拼接成 shell 代码。Controller 依次执行：

```mermaid
flowchart TD
    U[本次自然语言需求] --> I[start Skill 提取并补问]
    I --> D[校验真实封存快照与候选配置]
    D --> E[计算并冻结证据]
    E --> R[新的 Codex 研究上下文]
    R --> G[代码检查引用和版本]
    G --> C[新的独立 Critic 上下文]
    C --> V[代码检查审核与交付条件]
    V -->|必修问题| B[预算内生成修复包]
    B --> R
    V -->|通过| H[AWAITING_HUMAN 待人工验收]
```

研究与审核是两个实际模型调用；Data、Market & Rotation、Fund Research、Allocation 的专业合同由生成侧综合使用，不能把七个 Skill 名称理解成七个独立模型。

## 第四步：查看状态、暂停和恢复

在项目源码中执行的等价命令如下，模型侧可使用已安装插件的 `scripts/fundpilot_tools.py`：

```powershell
python scripts/run_workflow.py profile --request examples/requests/account-verification.json
python scripts/run_workflow.py start --run-dir runs/my-research --request examples/requests/account-verification.json
python scripts/run_workflow.py status --run-dir runs/my-research
python scripts/run_workflow.py pause --run-dir runs/my-research
python scripts/run_workflow.py resume --run-dir runs/my-research
python scripts/run_workflow.py cancel --run-dir runs/my-research
```

start 默认读取 `data/real/latest.json`；可用 `--snapshot` 明确指定快照。每次新研究使用新目录。暂停/取消在安全检查点生效，不会强制中断正在完成的模型调用。恢复保留有效的研究文件、已用预算和审核记录；输入或代码变更进入 `NEEDS_RECONCILIATION`，不能手改状态绕过。

主要报告为report.html，可以离线打开，切换配置/临时现金场景、查看历史风险与底层穿透，并筛选比较基金。HTML、Markdown和结构化证据共同冻结；网页被改动也会使人工接受检查失败。详见[第五步教程](step5-guide.md)。

默认最多3轮、6次模型调用、1800秒；每次模型限360秒。预算耗尽、失败或取消不能以恢复命令清零。报告到 `AWAITING_HUMAN` 后才向用户展示冻结版本。

## 第五步：由人决定接受

确认审核后的准确版本后，只有用户明确要求接受时，才可以执行：

```powershell
python scripts/run_workflow.py accept --run-dir runs/my-research --confirm-human-acceptance
```

模型不得自行调用。课程验证需求 `is_fictional=true` 永远不能变成真实客户验收。接受研究也不等于授权任何交易。

## 七个 Skills 与工具分工

| Skill | 职责 |
| --- | --- |
| start | 本次自然语言需求、缺项追问、启动 Controller |
| research | 组织研究并引用冻结 facts |
| data | 核对真实来源、口径、日期和缺口 |
| rotation | 先筛选行业，再核对候选代码、份额、跟踪标的及对应持仓 |
| selection | 同类基金费用、风险、经理和持仓比较 |
| allocation | 接收资产、持仓、期限与风险偏好，区分长期预算、首批金额和退出复核 |
| review | 独立审阅，列出必修问题与一般改进 |

角色合同见 `plugins/fundpilot/references/roles.md`；提示词在 `prompts/`；Skills 在 `skills/`；确定性工具在 `src/fundpilot/`。修改核心后必须重新 build 和刷新插件，不能假定缓存自动更新。

本地可信工作区的锁、只读模型 sandbox 和代码 Gate 并不等于多租户身份权限系统。完整数据范围、实际验证及当前未完成项见 [第四步教程](step4-guide.md)。第三步模拟运行记录仍保留在 [历史验证](step3-verification.md)；如复现旧模拟 prepare，需显式加 `--synthetic-demo`。
