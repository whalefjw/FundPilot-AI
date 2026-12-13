# 从一句话生成持仓配置报告

用户直接在 FundPilot personal-report、start 或 allocation 后描述资产与持仓。由 Codex 将自然语言整理为结构化数据，不要求用户填写或运行脚本。把人名、卡号、账号、地址、证件号等身份信息从本次输入摘要中去掉，不向网页或行情接口发送客户资产。提醒客户本机 runs 中有报告和研究记录，研究和审核会通过已登录的 Codex 会话处理必要的财务摘要，不是纯离线推理。

1. 合并追问缺项。总资产含现金和此次纳入的基金市值，负债填全部未偿本金，现金填扣除本轮预留前的流动现金。应急金、需预留的到期本金和其他支出互不重叠，利息计入其他支出。确认剩余现金是否全部可用，如有上限填 cash_limit。问清持仓是人民币当前市值，不用份额或成本代替，代码保留六位。同一份额跨平台请合并并回显。不持有基金填空对象，零负债等要明示，不能猜。其他资产只展示，不纳入再配置。若只说总资产而未说现金，不能假定全是现金。
2. 期限按年，可用小数。风险偏好仅限 conservative、moderate、growth。至少给出一个亏损复核金额 account.loss_budget 或组合本金回撤比例 historical_drawdown_review_threshold，二者都有取严格者。若客户要求保证本金或绝对止损则先澄清。比例用小数。单只上限默认30%。如有场内权限、行业预算比例、单行业亏损比例，按 start 的字段另填。未经允许不卖出。要求卖出、强制只买名单、税费硬约束等不支持的需求写入 unsupported_constraints，先澄清。
若能提供实际组合亏损，在 account.observed_loss 填当前非负亏损元数，非亏损时填零，不清楚则省略。可选的 account.holding_days 按已有六位代码记录最短持有天数（整数）。缺少天数或费用时不估算赎回净额。不要把单只基金距近期高点的跌幅当作持有人亏损。

3. 以用户本次真实数据替换以下所有示例。只在指定工作区 W/runs 下创建新的私有输入文件 I，UTF-8 编码，无 BOM。另选一个尚未创建的运行目录 R。不要提交、推送或分享任何个人输入与报告。不要使用命令行拼接用户原文。真实请求 is_fictional 为 false。保留去除身份信息后的需求原意。个人模式不要重复填写 capital 或 liquidity_reserve_ratio。

```json
{
  "is_fictional": true,
  "account": {
    "total_assets": 350000, "liabilities": 80000, "cash": 135000,
    "emergency": 30000, "debt_due": 15000, "planned_spending": 10000,
    "holdings": {"110020": 8000, "000051": 5000, "006409": 4000, "050025": 3000},
    "loss_budget": 15000
  },
  "investment_horizon_years": 5, "risk_preference": "moderate",
  "original_request_text": "课程验证示例，保留持仓，扣除预留后剩余现金都参加配置。"
}
```

4. 以本技能所在插件根为 P。按 [真实工作流](live-workflow.md) 和 [start](../skills/start/SKILL.md) 的数据要求选择最新可用快照 D。第十二步检查 W/data/execution-inputs/快照名 下与 D 封存哈希匹配的当日公开交易状态。若缺少，在 W 中用 python scripts/check_plan_quotes.py --snapshot "D" --output "当日新的采集目录" --codes 加上 D/snapshot-request.json 的全部公开 fund_codes。仅发送公开池代码，不传个人持仓或账户信息。若未能核实，不得用旧日期凑数，暂停相关新增。先核对 profile 输出的资产净值、现金缺口、组合本金、持仓与风险预算，向用户简要回显。输入清楚且通过校验就继续 report，不需另行确认。金额矛盾、缺项或无法满足的约束先说明。不要在缺资料时退回纯本金模式。

```powershell
python "P/scripts/fundpilot_tools.py" profile --request "I"
python "P/scripts/fundpilot_tools.py" report --project-root "W" --run-dir "R" --snapshot "D" --request "I"
```

5. 跟踪到审核结束。只在 AWAITING_HUMAN 时链接 R/report.html 和 R/plan.json。回显 plan_id 和 strategy_id。前者标识个人方案，后者标识本次策略设置。固定课程账户回测仅作对照。先报告 client.execution 的 first 首笔、留现金、复核日期、加减仓与退出条件及到账资金去向，再讲 client.topups 的长期预算上限。两者不可相加，任何金额字段按分折元，行情里的净值仍按元。client.account 和 client.topups 的金额为整数分，输出人民币元需除以100。未覆盖持仓保留原金额，暂停新增并补核净值与分类。行业替代仅作独立研究，不能累加到补买金额。不得自动验收或交易。
