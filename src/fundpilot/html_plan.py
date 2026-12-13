"""Personal decision summary, distinct from strategic and course simulations."""

import base64
from .html_account import ASSETS, PURPOSE, TIERS, money
from .html_evidence import escape, percentage
from .html_execution import status
from .personal_plan import build_plan


def rail(careers):
    sections = [
        ("overview", "我的计划"),
        ("actions", "逐只看金额"),
        ("execution", "买卖条件"),
        ("account", "持仓与缺口"),
        ("lookup", "搜索基金"),
        ("allocation", "目标与比例"),
        ("decisions", "选基理由"),
        ("peers", "同类与经理"),
        ("history", "组合历史"),
        ("strategy-lab", "策略回测"),
        ("exposure", "底层资产"),
        ("funds", "并排比较"),
        ("market-map", "行业与择时"),
        ("evidence", "证据与审核"),
    ]
    return "".join(
        f'<a href="#{key}">{name}</a>' for key, name in sections if key != "peers" or careers
    )


def cash_line(a, x):
    parts = [
        ("原有基金", a["held"], "#1e4665"),
        ("本轮首笔", x["first_total"], "#00806c"),
        ("等信号或下一批", x["deferred"], "#d8a555"),
        ("其他留存现金", x["unallocated"], "#a0b9cb"),
    ]
    bars = "".join(
        f'<i style="width:{n/a["capital"]:.8%};background:{color}"></i>' for _, n, color in parts
    )
    key = "".join(
        f'<div><dt><i style="background:{color}"></i>{name}</dt><dd>{money(n)}</dd></div>'
        for name, n, color in parts
    )
    return (
        f'<div class="money-strip" aria-hidden="true">{bars}</div><dl class="money-key">{key}</dl>'
    )


def overview(evidence, study):
    plan = build_plan(evidence, study)
    req = evidence["request"]
    f = evidence["facts"]
    a, x = f["client.account"], f["client.execution"]
    risk = TIERS[req["risk_preference"]]
    effective = TIERS[req["effective_risk"]]
    if effective != risk:
        risk += f"（本次按{effective}测算）"
    rows = sorted(
        x["rows"].items(),
        key=lambda kv: (not kv[1]["sale_review"], -kv[1]["first"], -kv[1]["quota"], kv[0]),
    )
    buys = [
        f'<a href="#order-{code}">{escape(r["name"])} {money(r["first"])}</a>'
        for code, r in rows
        if r["first"]
    ]
    decision = "首笔合计最多 " + money(x["first_total"]) if buys else "本轮先不追加资金"
    reason = (
        "、".join(buys)
        if buys
        else escape("。".join(x["pauses"]))
        or "暂时没有同时满足额度和买入条件的产品。请核对下方各项原因。"
    )
    protected = (
        f'已留出 {money(a["protected"])} 应急、还款和开支资金。'
        if not a["shortfall"]
        else f'现金不足以覆盖预留需求，尚缺 {money(a["shortfall"])}，先补足缺口。'
    )
    identity = (
        "课程示例，使用公开行情与假设账户。"
        if req["is_fictional"]
        else "私人报告，含资产与持仓信息，请妥善保管。"
    )
    first = x["first_risk"]
    stress = (
        f'按首笔后的持仓回看，历史上从高点到低点最多回落约 {money(first["drawdown_cents"])}。'
        if first
        else "持仓资料不足，无法估计历史跌幅。"
    )
    checklist = []
    for code, r in rows:
        label, note = status(r, x["pauses"])
        if r["first"]:
            note = PURPOSE.get(r["asset"], note)
        if not r["first"] and r["quota"] and not r["available"] and not x["pauses"]:
            note = "目前不能安排申购，先核对开放状态和渠道限额。"
        links = [(f"order-{code}", "买卖条件"), (f"plan-{code}", "金额依据")]
        if f"fund.{code}.selection_comparison" in f and plan["funds"][code]["target"]:
            links.append((f"decision-{code}", "选基理由"))
        if code in evidence["presentation"].get("careers", {}).get("cases", {}):
            links.append((f"peer-{code}", "同类对比"))
        anchors = "".join(f'<a href="#{k}">{text}</a>' for k, text in links)
        category = "review" if r["sale_review"] else "first" if r["first"] else "wait"
        checklist.append(
            f"""<li data-action="{category}"><div class="product"><b>{escape(r['name'])}</b>
        <small>{code}　{ASSETS.get(r['asset'],'待核对')}</small></div>
        <div class="position"><small>已持有</small>{money(r['current'])}</div>
        <div class="position"><small>首笔上限</small><b>{money(r['first'])}</b></div>
        <div class="why"><strong>{label}</strong>　{escape(note)}<div>{anchors}</div></div></li>"""
        )
    adopted = req.get("strategy_adoption")
    policy_note = (f'<p class="boundary">采用本地策略版本 {escape(adopted["id"])}。本轮行业 ETF 新增上限为零。</p>' if adopted else "")
    return f"""<header id="overview">
    <div class="plan-title"><h1>我的基金配置计划</h1><span>{req['investment_horizon_years']:g} 年　{risk}风险</span></div>
    <p class="small">{identity} <span class="version">计划编号 {plan['plan_id']}</span>　<span class="version">策略编号 {escape(plan['strategy_id'])}</span></p>
    {policy_note}
    <div class="lead-plan"><h2>{decision}</h2><p>{reason}</p>
    <p>{x['check_date']} 先核对开放状态、费率和最新行情，{x['next_review']} 再复核。遇休市顺延。本页不会下单。</p></div>
    <h2 class="money-title">这笔 {money(a['capital'])} 怎么分？</h2>
    <p>现有基金 {money(a['held'])} 加上可投现金 {money(a['investable_cash'])}。{protected}</p>
    {cash_line(a,x)}
    <p>若首笔全部成交，组合内仍留现金 <b>{money(x['remaining_cash'])}</b>。后续批次要等条件满足，不能重复买入首笔。</p>
    <p class="boundary"><strong>什么时候要停？</strong>　实际组合亏损达到 {money(x['loss_budget'])} 时先暂停新增、重新评估。{stress}未来可能亏得更多。</p>
    </header>
    <section class="section" id="actions"><div class="section-header"><h2>逐只看，这次怎么做？</h2>
    <label>筛选 <select id="action-filter"><option value="all">全部基金</option><option value="first">有首笔额度</option>
    <option value="wait">等待或保留</option><option value="review">减持复核</option></select></label></div>
    <ul class="action-list">{''.join(checklist)}</ul><p id="empty-list" hidden>这一组没有基金。</p>
    <p class="small">“首笔上限”是当前通过筛查的金额。若已提交过申请，请先更新持仓与在途金额。赎回到账前不把回款算作可用资金。</p>
    <details><summary>第一次投资？先读懂这几个词</summary>
    <p>净值是一份基金的价值。均线是过去一段时间的平均水平，用来观察走势。回撤是从之前最高点跌下来的幅度，比如从 100 元跌到 90 元就是回撤 10%。</p>
    <p>区间收益看整个期间涨跌多少。年化收益把不同持有时间换算到一年，方便比较。ETF 是可以在交易所买卖的基金，联接基金主要通过持有目标 ETF 跟踪指数，交易渠道和费率可能不同。</p></details></section>"""


def industries(evidence, links):
    rotation = evidence["presentation"]["rotation"]
    rows = rotation["sectors"]
    watch = sum(r["watchlist_eligible"] for r in rows)
    body = []
    for r in rows:
        why = []
        if r["relative_momentum_63"] <= 0:
            why.append("未跑赢沪深300")
        if not r["above_ma_126"]:
            why.append("未站上126期均线")
        body.append(
            f'<tr><td>{r["rank"]}</td><td>{escape(r["name"])}</td><td>{r["relative_momentum_63"]*100:+.2f}</td><td>{"、".join(why) or "进入观察"}</td></tr>'
        )
    return f"""<section class="section" id="market-map"><h2>哪些行业值得关注？</h2>
    <p>{escape(rotation["as_of_date"])} 共有 {len(rows)} 个行业参加排名，{watch} 个通过初筛。先看近 63 期是否跑赢沪深 300，再看是否站上 126 期均线。入围后还要核对大盘、行业风险和具体产品。</p>
    <p>本次行业 ETF 首笔为 0 元。下方的替代情景不加到首笔预算中。</p>
    <div class="anchor-menu">{"".join(f'<a href="#{key}">{label}</a>' for key,label in (("timing","行业买入条件"),("entry","指数与估值"),("discovery","入围行业与基金"),("industry-etfs","行业 ETF 对比"),("rotation","强弱排名")) if links.get(key))}</div>
    <label>查行业或落选原因　<input type="search" id="screen-filter" placeholder="如半导体、保险或科技"></label>
    <details id="screen-all"><summary>查看完整行业排名和初筛结果</summary><p id="screen-count" aria-live="polite"></p>
    <div class="table-wrap"><table><thead><tr><th>排名</th><th>行业</th><th>63 期超额（百分点）</th><th>筛选说明</th></tr></thead>
    <tbody id="screen-list">{''.join(body)}</tbody></table></div></details></section>"""


def historical(study):
    if not study:
        return '<section id="strategy-lab" class="section"><h2>策略回测</h2><p>当前工作区缺少第十三步的冻结对照数据。上方静态组合历史没有计入交易规则。</p></section>'
    from .backtest_page import PAGE
    import json

    frozen = json.dumps(study, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = PAGE.replace("__DATA__", frozen)
    # Standalone download has no adjacent CSV files. Only retain the methodology link.
    page = (
        page[: page.index('<a href="wealth.csv"')]
        + page[page.index('<a href="https://github.com/whalefjw/') :]
    )
    page = page.replace("下载表格时请保留同目录配套文件。", "")
    payload = base64.b64encode(page.encode()).decode("ascii")
    runs = study["runs"]
    labels = study["labels"]
    rows = []
    for k in (
        "full",
        "hold",
        "dca",
        "split",
        "base",
        "cash5",
        "noheat",
        "nostop",
        "notrim",
        "profit",
    ):
        s = runs[k]["stats"]
        rows.append(
            f'<tr><td>{escape(labels[k])}</td><td>{percentage(s["gain"])}</td><td>{percentage(s["annual"])}</td><td>{percentage(s["dd"])}</td><td>{s["fee"]:,.2f}</td></tr>'
        )
    return f"""<section class="section" id="strategy-lab"><h2>分批和止损，过去有用吗？</h2>
    <p>这里单独使用第十三步的固定 10 万元课程账户。2023-01-03 至 2026-12-10 共 954 个交易日，计入估算申赎费、佣金及滑点。账户与本次个人配置不同，不能用这些收益推算个人回报。</p>
    <div class="switch"><button id="lab-wealth" aria-pressed="true">累计收益</button><button id="lab-fall" aria-pressed="false">历史回撤</button></div>
    <div id="lab-key"></div><svg id="lab-chart" viewBox="0 0 840 256" role="img" aria-label="课程策略和一次买入、定投的走势对照"></svg>
    <div class="table-wrap"><table><thead><tr><th>课程策略</th><th>区间收益</th><th>年化</th><th>最大回撤</th><th>成本（元）</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div>
    <p class="boundary">回撤减仓和超配减持降低了波动，也错过了部分上涨。全期出现 14 次回撤减仓、0 次全部退出，无法判断清仓后再入场的效果。行业轮动只有 6 次往返，样本太少。历史行业数据不齐，产品池也有幸存偏差。</p>
    <a download="FundPilot-course-backtest.html" href="data:text/html;base64,{payload}">保存完整回测网页，查看 14 组策略、行情分段与模拟成交</a></section>"""
