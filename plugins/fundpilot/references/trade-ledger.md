# 交易账本命令与字段

插件根目录 P 是本技能目录上两级，工作区 W 是 FundPilot-AI 根目录。账本默认名 personal。同一个账户使用同一个名称。其他私人账户可用 --account 指定名称。课程演示固定为 course 并在 init 时给 --demo。

```powershell
python -X utf8 "P/scripts/fundpilot_tools.py" ledger init --project-root "W" --input "W/runs/期初.json"
python -X utf8 "P/scripts/fundpilot_tools.py" ledger preview --project-root "W" --input "W/runs/本次成交.json"
python -X utf8 "P/scripts/fundpilot_tools.py" ledger record --project-root "W" --input "W/runs/本次成交.json"
python -X utf8 "P/scripts/fundpilot_tools.py" ledger show --project-root "W"
python -X utf8 "P/scripts/fundpilot_tools.py" ledger report --project-root "W"
```

init 的 date 为期初日期，cash 为当日期初可用现金（元）。positions 按六位代码给 shares 与 cost（总成本元），两者均可为 null。使用前确认当天是否还有需补录的成交。report 输出本地 HTML 和 JSON。计算字段以分和亿分之一份保存，CLI JSON 不能直接读作元或份。

record 和 preview 接受含 events 数组的文件。每条 id 用 UUID 或稳定业务编号，一笔一号。重试同批沿用原文件。每条需填 kind、date 和 reason。输入金额使用元，份额使用份，建议用十进制字符串。

| kind | 字段和金额口径 |
| --- | --- |
| buy | code、cash 为含费实扣、fee 与 shares 可空。可选 stage 为 first，需同时给出计划 |
| sell | code、cash 为确认的费后应收、fee 与 shares 可空。有回单确认同日到账才给 settled=true，其他情况填 false |
| dividend | code、cash 为现金分红应收、fee 可空，按是否同日收到填 settled。红利再投资可登记相等的分红到账与买入，份额用回单数值 |
| settle | target 为原卖出或分红编号，date 为到账日，cash 为收款金额。金额有出入时先更正原记录，或在同一批先更正再登记到账 |
| deposit、withdrawal、fee | cash 分别为转入、转出和单独扣费金额。避免把已含在成交价款的费用再扣一遍 |
| correct | id、kind、target、reason，另有 replacement，含完整的新事项和真实日期，无需 id。支持批量更正相互关联的事项 |
| void | id、kind、target、reason，用于撤销误记。若相关到账也要撤销，在同批注明 |
| opening | id、kind、reason、replacement，用与 init 相同的账户快照字段更正期初，后续流水会重新对账 |

用 --plan 指向用户确认的原始 plan.json。同一批只能传一个计划。转入、转出和到账自动沿用自身记录逻辑，不受计划额度约束。更正同一产品时，未指定新计划则保留已有的链接。补记历史时按成交日期顺序重算，当日按登记顺序处理。若回款先于后续买入，请先登记回款。批量校验成功才写入，失败时保持原账。

期初份额或任一成交份额缺失时，会保留相关份额、成本和盈亏的未知状态。回单齐备后可更正缺失的成交。成本全部已知的卖出按先进先出计算账本盈亏。持仓显示账面份额和成本，当前市值需使用同日净值或券商对账单另行核对。
