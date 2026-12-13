# 第十六步 · 投资复盘

[打开课程复盘网页](../examples/outputs/step16/report.html)　[查看结构化复盘](../examples/outputs/step16/review.json)

在 Codex 选择 FundPilot 的 **investment-review**，输入账本、起止日期和要比较的原计划。CLI 的 `/skills` 可以找到该技能。比如：

> 帮我复盘 personal 账本，比较 11 月 2 日收盘至 12 月 10 日收盘的账户盈亏、原计划和沪深 300。请说明哪些基金贡献了收益或亏损，首批实际买了多少。原计划用我记账时关联的那一份。

报告会用有效账本记录复算。期初按当天收盘，次日起的交易算入复盘区间。若日期落在休市日或缺少单位净值，提供同日券商或基金对账单里的持仓市值和单位价格，或者改用有确切数据的估值日期。场内报价与货币基金优先使用对账单。缺少价格或份额时页面保留标记，能核实的交易和资金流仍会展示。复盘保存在 `runs/trade-ledger/<账户>/reviews/`，可离线查看。

| 区间对照 | 怎样读 |
| --- | --- |
| 账本账户 | 用已确认成交、分红、回款及同日估值，扣除入金和出金影响。费用按账本确认值计入 |
| 原计划首笔情景 | 保持同一期初持仓与外部资金变化，假设在首次复核日成交计划首笔。当前按零交易费估算；后续批次和条件卖出仍需人工判断 |
| 沪深300价格指数 | 同期指数涨跌，口径不含分红，可观察境内股票市场。它与多资产账户有不同的风险配置 |

资金到账前后只改变现金与待到账的分布。入金和出金按剩余日数加权，避免把转入资金算作投资盈利。计算采用[修正迪茨法](https://www.gipsstandards.org/wp-content/uploads/2021/03/gips_standards_handbook_for_asset_owners.pdf#page=71)。基金贡献是期末市值减期初市值，加赎回和分红、扣买入。卖出实现盈亏基于实际买入成本，可能含期初前的盈亏。出现份额折算时应对照回单确认，课程首笔情景暂不跨过公司行动。

## 课程示例说明

示例账本、成交及原计划为课程构造，估值取封存的同期公开单位净值和沪深300指数。2026 年 11 月 2 日至 12 月 10 日，期初资产 91,940.27 元，账本期末资产 96,690.54 元。期间有 5,000 元入金，扣除入金后投资亏损 249.73 元。账本区间收益约为 −0.26%，首笔情景为 +0.04%，沪深300价格指数约为 +0.0007%。

006409 计划首笔 8,000 元，分两次登记共 7,500 元，差 500 元。计划外买入的黄金基金 002610 贡献 −290 元，为示例中的最大亏损来源。两只其他基金的期间贡献为 +40.27 元。按首笔情景的盈亏差额用来解释组合差异，包含成交时点、金额、持仓及费用等因素。

## 在本机复算

```powershell
$tool = "plugins/fundpilot/scripts/fundpilot_tools.py"
$demo = "tmp/review16"
python -X utf8 $tool ledger init --project-root $demo --account course --demo --input examples/review/opening.json
python -X utf8 $tool ledger record --project-root $demo --account course --input examples/review/orders.json --plan examples/review/plan.json
python -X utf8 $tool ledger record --project-root $demo --account course --input examples/review/followup.json
python -X utf8 $tool review-period --project-root $demo --account course --start 2026-11-02 --end 2026-12-10 --plan examples/review/plan.json --snapshot data/real/2026-12-13-market
```

日终估值、对账单文件和参数说明见[期间复盘参考](../plugins/fundpilot/references/investment-review.md)。
