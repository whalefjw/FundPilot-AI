# 第十五步 · 交易账本

在 Codex 选择 FundPilot 的 **trade-ledger**。CLI 可以在 `/skills` 里找到该技能。直接用中文说已经发生的买卖或回款，插件会核对日期、金额和原计划。首次登记前，先确认可用现金与已有持仓作为账本起点。以下为课程示例，真实记录使用自己的券商或基金回单。

> 帮我记账。12 月 14 日，我按上次计划买入 006409，实扣 3,000 元，费用 1.50 元，成交 2,800 份。这是债券配置首批的一部分。

> 12 月 16 日，我赎回了 000198 的 1,000 份，费用 0 元，确认应收 1,000 元，目前还没到账。我想把这笔钱留作流动性。

> 上面这笔赎回 12 月 17 日实收 1,000 元，请更新到账记录。

如果回单没给份额或费用，可以先记确认的实扣或费后应收，补齐后告诉插件“更正记录编号……”。有两次成交就记两笔。插件会按登记的首批成交累计与原计划比较。未关联计划的实际交易也能记录。

| 账本栏目 | 怎样理解 |
| --- | --- |
| 可用现金 | 期初现金，加实收款和转入，扣实扣款、转出和单独扣费 |
| 待到账 | 已确认费后应收的赎回款或分红，到账后自动从这里移到可用现金 |
| 持仓与成本 | 使用回单份额记录。已知成本按先进先出分摊，缺失时显示待核对 |
| 计划执行差异 | 可用原计划编号和策略编号对照实际成交。仅用户确认属于首批的记录参加首批比较 |
| 更正记录 | 每次更正或撤销有自己的编号和理由，原记录保留。更正后重算余额与持仓 |

账本只在本机项目的 `runs/trade-ledger/<账本名>/` 保存。不同账户可以用不同名称。网页可离线打开，结构化账本用 SQLite 保存，可用 `show` 导出。务必使用正确账户并按回单登记，账户实际转入、转出、红利和单独扣费也应录入。网页上的份额和成本以已录数据为基础，基金当前市值仍需核对同日净值或回单。若已有持仓只知道代码，可以先记录，之后凭对账单更正期初份额和成本。

[打开课程账本网页](../examples/outputs/step15/ledger.html) 展示 8 万元可投现金如何随买入、回款和分红变化。模拟首批一共支出 13,000 元，之后到账 1,000 元、现金分红 12.34 元，最终可用现金为 68,012.34 元。课程成交是为了测试软件而构造，金额和份额仅供演示。

## 复算课程示例

```powershell
$tool = "plugins/fundpilot/scripts/fundpilot_tools.py"
python -X utf8 $tool ledger init --project-root . --account course --demo --input examples/ledger/opening.json
python -X utf8 $tool ledger record --project-root . --account course --input examples/ledger/orders.json --plan examples/outputs/step14/plan.json
python -X utf8 $tool ledger record --project-root . --account course --input examples/ledger/followup.json
python -X utf8 $tool ledger report --project-root . --account course
```

重复提交相同编号和内容会复用原记录。批次有一条不合法则全批保持原账。对于多次成交、部分卖出、分红和同时更正相关记录，CLI 的字段详见[账本参考](../plugins/fundpilot/references/trade-ledger.md)。
