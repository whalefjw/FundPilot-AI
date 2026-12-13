"""The account ledger is the primary personal view, separate from model portfolios."""
from .html_evidence import escape, percentage

TIERS = {"moderate":"中等", "growth":"进取", "conservative":"保守"}
ASSETS = {"domestic_equity": "境内股票", "overseas_equity": "海外股票", "bond":"债券",
          "cash":"货币基金", "gold":"黄金", "mixed":"混合基金", "unknown":"待核对"}
PURPOSE = {
    "domestic_equity":"用宽基参与境内股票市场，承担市场下跌风险。",
    "overseas_equity":"分散单一市场风险，仍有汇率与海外股市波动。",
    "gold":"分散股票与债券风险，黄金也可能大幅回撤。",
    "cash":"保留组合内流动性，货币基金有赎回限制，应急金已在组合外另留。",
    "bond":"降低对股票市场的依赖，仍受利率变化影响。",
}
CSS = """
#account .ledger{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:18px 0}
#account .ledger div{background:#eff5f7;padding:16px;border-radius:12px}
#account .ledger b{display:block;font-size:clamp(16px,1.85vw,24px);line-height:1.5;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
#account .ledger div:nth-child(2){color:white;background:#07665d}
#account .stack{display:flex;height:14px;border-radius:5px;overflow:hidden;background:#e5ebf0}
#account .stack i:first-child{background:#27486a}
#account .stack i:last-child{background:#0d897a}
#account .plan-row{padding:18px 0;border-bottom:1px solid #dce4eb}
#account .plan-line{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap}
#account .plan-line b{font-size:18px;color:#075e56}
#account .plan-line strong{overflow-wrap:anywhere}
#account p{margin:7px 0}
#account .numbers{font-variant-numeric:tabular-nums;color:#254c70}
#account .alert{border-left:4px solid #ae5c12;padding:10px 15px;background:#fff5e5;color:#733808}
@media(max-width:720px){#account .ledger{grid-template-columns:1fr}#account .ledger div{display:flex;justify-content:space-between;flex-wrap:wrap;padding:10px 12px}}
"""


def money(c):
    return f"¥{c/100:,.2f}"


def rationale(code, r, plan):
    asset = r["asset"]
    bucket = plan["buckets"][asset]
    parts = [PURPOSE.get(asset, "先核实投资范围与风险。")]
    if not r["target"]:
        parts.append("原有持仓未入选目标组合，本次不卖出，也不追加。")
    elif r["gap"] <= 0:
        parts.append("已有金额达到或超过目标，不再加仓。")
    else:
        parts.append(f'目标减已有市值，缺口 {money(r["gap"])}。')
        if r["category_room"] < r["gap"]:
            parts.append(f'该类已有 {money(bucket["current"])}，计入同类持仓和单只上限后分得 {money(r["category_room"])}。')
        if r["cash_share"] < r["category_room"]:
            parts.append(f'可用现金不足，按缺口比例分得 {money(r["cash_share"])}。')
        if r["status"] != "open":
            parts.append("暂停、限购或申购状态未确认。核实开放与渠道额度后再评估。")
            if not plan["pauses"]:
                parts.append(f'暂留现金 {money(r["cash_share"])}。')
        if plan["pauses"]:
            parts.append("账户触发复核，暂停全部新增。")
    return "".join(parts)


def ledger(facts):
    a, plan = facts["client.account"], facts["client.topups"]
    req = facts["client.request"]
    cards = []
    for code, r in plan["rows"].items():
        action = "预算上限" if r["buy"] else "暂不新增"
        link = f'<a href="#decision-{code}">查看选基依据</a>' if r["target"] else ""
        cards.append(f"""<article class="plan-row" id="plan-{code}">
        <div class="plan-line"><strong>{escape(r["name"])} · {code}</strong><b>{action} {money(r["buy"])}</b></div>
        <p class="numbers">已有 {money(r["current"])}　战略目标 {money(r["target"])}　调整后 {money(r["after"])}（{percentage(r["after"]/a["capital"])}）</p>
        <p>{rationale(code,r,plan)} {link}</p></article>""")
    trials = " → ".join(f'{TIERS[t["tier"]]}档 {percentage(t["drawdown"])}' for t in req["policy_trials"])
    pauses = "。".join(map(escape,plan["pauses"]))
    stop = f'<p class="alert"><strong>暂停全部新增</strong>　{pauses}。</p>' if pauses else ""
    return f"""<section class="section" id="account"><h2>我的配置清单 · 预算上限</h2>
    <p>以你填写的持仓市值为起点，只分配新增现金。现有基金全部保留，金额为择时前的申购预算上限，首笔和后续批次需单独核对。实际费用、起购额与当日额度仍需核对。</p>
    {stop}<div class="ledger"><div>原有持仓<b>{money(a["held"])}</b></div><div>预算上限合计<b>{money(plan["buy_total"])}</b></div>
    <div>组合内留现金<b>{money(plan["cash_left"])}</b></div></div>
    <div class="stack" role="img" aria-label="已有持仓、预算上限、余下现金"><i style="width:{a["held"]/a["capital"]:.6%}"></i><i style="width:{plan["buy_total"]/a["capital"]:.6%}"></i></div>
    <p class="small">深蓝为已有持仓，绿色为预算上限，灰色为未投入现金。三项合计 {money(a["capital"])}。</p>
    <h3>哪些钱不动用？</h3><p>现金 {money(a["cash"])}，留出应急金 {money(a["emergency"])}、到期债务本金 {money(a["debt_due"])}、计划支出 {money(a["planned_spending"])}。另有 {money(a["outside_cash"])} 不参加配置。可投入现金 <strong>{money(a["investable_cash"])}</strong>，预留缺口 {money(a["shortfall"])}。</p>
    <details><summary>核对家庭资产与计算方式</summary><p>总资产 {money(a["total_assets"])}，包含现金、上述持仓与其他资产 {money(a["other_assets"])}。扣除负债 {money(a["liabilities"])} 后净资产 {money(a["net_assets"])}。只从现金扣除需预留的还款，其他资产不变现。全部金额按人民币计算。</p></details>
    <h3>为什么采用{TIERS[req["effective_risk"]]}档？</h3>
    <p>你的偏好为{TIERS[req["risk_preference"]]}，期限 {req["investment_horizon_years"]:g} 年。项目规则将不足3年限制在保守档，3至不足5年最高中等档，5年以上按偏好。短于1年暂停新增。战略历史最大回撤依次检验 {trials}，超线才向下换档。</p>
    <p>亏损复核预算 <strong>{money(a["loss_budget"])}</strong>（{percentage(req["historical_drawdown_review_threshold"])}）。相同历史区间内，按现有持仓加可投现金重放，最大回撤为 {percentage(plan["before_drawdown"])}，按预算上限全部投入后重放为 <strong>{percentage(plan["after_drawdown"])}</strong>。未投现金按零收益计，未计渠道成本。历史回撤不限制未来亏损。</p>
    <h3>逐只核对补买上限</h3><p class="small">单只上限 {money(plan["cap"])}。先扣除同类已有持仓，再按缺口比例分配可投现金。申购受限的份额先保留现金。下方完整战略组合仅供对照。</p>
    {''.join(cards)}<p class="small">本表不包含行业替代情景，也不执行交易。核实渠道条件和个人适配后再决定。</p></section>"""


def markdown(facts):
    a, p = facts["client.account"], facts["client.topups"]
    lines = ["## 按已有持仓计算的择时前预算上限", "",
             f'可投现金 {money(a["investable_cash"])}，原有持仓 {money(a["held"])}，预算上限 {money(p["buy_total"])}，组合内留现金 {money(p["cash_left"])}。已有持仓不卖出。', "",
             *p["pauses"], "", "| 基金 | 已有 | 战略目标 | 预算上限 | 调整后 | 原因 |", "| --- | ---: | ---: | ---: | ---: | --- |"]
    for code, r in p["rows"].items():
        lines.append(f'| {code} {r["name"]} | {money(r["current"])} | {money(r["target"])} | {money(r["buy"])} | {money(r["after"])} | {rationale(code,r,p)} |')
    return lines + [""]
