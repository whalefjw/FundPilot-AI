# 第十七步 · 策略进化

[打开课程提案网页](../examples/outputs/step17/report.html)　[冻结提案](../examples/outputs/step17/proposal.json)　[验证结果](../examples/outputs/step17/evaluation.json)　[独立审核](../examples/outputs/step17/audit.json)

在 Codex 中选择 FundPilot 的 **strategy-evolution**，指定账户与投资复盘。插件会检查计划首笔金额、计划关联、费用与盈亏来源，再冻结候选规则和匹配的数据版本。接着运行回顾检验、更新前瞻样本状态并发起独立审核。

> 用这份投资复盘生成策略候选，先解释是否确实照计划执行，再比较收益和回撤。请给我提案编号和审核结论。

## 课程提案

使用第十六步课程复盘。006409 首笔少执行 500 元，有两笔买卖未关联原计划。黄金基金的期间贡献为 −290 元。该课程账户的单期亏损无法归因到原规则。

当前预先登记一个假设。课程样本中，行业轮动金额从核心宽基拨出 5%。候选 `cash5` 将这笔资金留为现金，`full` 使用行业轮动。核心配置、择时与退出规则一致。假设及通过条件在运行前固定，结果按基础和双倍费用分别计算。

| 回顾区间 | 基础费用下轮动收益 / 最大回撤 | 基础费用下留现金收益 / 最大回撤 |
| --- | --- | --- |
| 2023 年至 2024 年 | 13.74% / 4.16% | 13.79% / 3.89% |
| 2025 年至 2026 年快照期末 | 8.45% / 6.13% | 8.24% / 5.70% |

候选回撤较小，收益表现随区间变化。两个区间都在提案冻结前，本次前瞻进度为 **0 / 120**。独立审核已出具阻断结论。课程示例在可验证范围内保持原版本。

## 前瞻验证和版本管理

- 提案保存复盘摘要、冻结日、基准面板、规则和引擎摘要。历史回顾用固定区间。前瞻检验用冻结日及已知行情结束日之后的第一批 120 个共同交易日。
- 对照保持同一批交易日、核心配置和费用档。按基础和双倍成本计算，每档都要求候选费后收益不低于轮动，最大回撤不高于轮动。门槛是项目首次候选的验证约定。
- 独立审核使用新的只读 Codex 会话，只接收固定规则和课程回测摘要。独立 Critic 会复核历史及前瞻边界、样本、成本、披露和结论。评估摘要变更后，需要对新版本重做审核。
- 用户明确启用合格提案后，相应账户的新个人报告会采用版本编号，并将行业 ETF 新增上限收紧为零。已有行业持仓继续列在账本上，核心基金沿用报告原有配置逻辑。课程实验中 5% 留现金与真实配置上限的影响并不完全相同。
- 回退恢复前一可用版本。用户可通过历史报告、账本和 SQLite 版本记录核对各次变更。策略日志、复盘与模型交接资料都放在本机运行目录。

## 复算与追加行情

从工作区根目录运行。首条命令返回提案编号；后续命令里的示例编号按实际输出替换。

```powershell
$tool = "plugins/fundpilot/scripts/fundpilot_tools.py"
python -X utf8 $tool strategy propose --project-root . --account course --review examples/outputs/step16/review.json
python -X utf8 $tool strategy evaluate --project-root . --account course --id 提案编号
python -X utf8 $tool strategy audit --project-root . --account course --id 提案编号
```

未来有新数据时，以新目录收集指定截止日期的公开基金净值、交易状态、ETF 行情和行业数据。基准、份额池与行业范围需连续。用更新的基础快照和补充行情生成增量面板。

```powershell
$end = "共同交易日截止日期"
$snapshot = "data/real/新快照"
$supplement = "data/decision-inputs/新快照/采集日期"
$panel = "runs/forward-panel"
python -X utf8 scripts/collect_backtest_products.py trading --out $panel --supplement $supplement --end $end
python -X utf8 scripts/collect_backtest_products.py etfs --out $panel --supplement $supplement --end $end
python -X utf8 scripts/seal_backtest.py --snapshot $snapshot --supplement $supplement --out $panel --end $end --prior-panel data/backtest/2026-12-13/panel.json
python -X utf8 $tool strategy evaluate --project-root . --account course --id 提案编号 --panel $panel --snapshot $snapshot
```

采集原始行情的步骤见[回测说明](step13-guide.md)与[数据来源](data-sources.md)。增量面板保留已冻结历史数值，并检查新交易日与共同净值日、基准和可用行业。该路径等待未来真实日期的数据。本次历史回放、审核和版本门槛已测试，真实前瞻样本尚待补足。个人启用及回退命令见[技能参考](../plugins/fundpilot/references/strategy-evolution.md)。
