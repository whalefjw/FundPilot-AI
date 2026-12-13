"""Readable decision notes rendered directly from frozen fund and portfolio evidence."""

from html import escape as html_escape
from urllib.parse import urlsplit


def escape(value):
    return html_escape(str(value), quote=True)


def percentage(value):
    return "未取得" if value is None else f"{value:.2%}"


def source_link(url, title):
    parsed = urlsplit(str(url))
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return escape(title)
    return f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(title)}</a>'


def pp(value, digits=2):
    return f"{value * 100:+.{digits}f} 个百分点"


ROLES = {
    "domestic_equity": ("境内股票", "用沪深300宽基承担境内股票风险。行业领涨时，另买行业基金会改变集中度。"),
    "bond": ("债券", "用政策性银行债承接固收份额。期限越长，对利率变化通常越敏感；两只相似指数基金可能持有同一批债券。"),
    "overseas_equity": ("海外股票", "以人民币计价的标普500联接提供美国大盘股敞口，承担美股与汇率波动。纳指100的成分和集中度不同。"),
    "gold": ("黄金", "用黄金联接引入与股债不同的价格来源。黄金本身没有票息，金价回落时同样会拖累组合。"),
    "cash": ("流动性储备", "用货币基金对应日常流动性需求。需要即时用钱时，先核实到账时间和快速赎回上限。"),
}


def table(headers, rows):
    headings = "".join("<th scope='col'>" + escape(item) + "</th>" for item in headers)
    body = "".join("<tr>" + "".join("<td>" + cell + "</td>" for cell in row) + "</tr>" for row in rows)
    return '<div class="table-wrap"><table><thead><tr>' + headings + "</tr></thead><tbody>" + body + "</tbody></table></div>"


def managers_note(record):
    if not record:
        return "缺少可核对的现任团队记录，暂缓判断。"
    first = f'{escape(record["team"])}自{escape(record["since"])}起共同或单独管理。平台披露该任期回报{escape(record.get("reported_return") or "未知")}。'
    m = record.get("overlap_metrics")
    if m:
        first += (f'在可复算的任期交集 {m["start_date"]} 至 {m["end_date"]}，共{m["observations"]}个观测，'
                  f'累计{percentage(m["cumulative_return"])}、最大回撤{percentage(m["max_drawdown"])}。')
        if record["other_peers"]:
            first += f'同期对其他{record["other_peers"]}只同组产品的收益中位数，差值为{record["vs_other_peer_median"]*100:+.2f}个百分点。'
    return first


def fund_anchor(fund):
    code = escape(fund["fund_id"])
    return f'<a href="#fund-{code}">{escape(fund["name"])} <small>{code}</small></a>'


def fund_sources(fund):
    code = fund["fund_id"]
    urls = [(fund["source_url"], "资料与业绩基准"),
            (f"https://fundf10.eastmoney.com/jjjz_{code}.html", "净值历史"),
            (f"https://fundf10.eastmoney.com/jjfl_{code}.html", "费用与申赎")]
    source = fund["file"]["report_source"]
    if source.get("source_url"):
        urls.append((source["source_url"], "管理人季报 " + source.get("as_of_date", "")))
    return " · ".join(source_link(url, label) for url, label in urls)


def allocation_note(evidence):
    facts, request = evidence["facts"], evidence["request"]
    p = evidence["presentation"]
    target = p["paths"]["strategy"]["metrics"]
    cap = request["constraints"]["max_single_fund_weight"]
    threshold = request["historical_drawdown_review_threshold"]
    scenario = facts.get("portfolio.equity_to_bonds_scenario")
    risk = {"moderate": "中等", "conservative": "保守", "growth": "进取"}[request.get("effective_risk", request["risk_preference"])]
    rows = []
    for kind, (name, role) in ROLES.items():
        members = [f for f in p["allocations"]["strategy"] if f["asset_class"] == kind]
        if not members:
            continue
        weight = sum(f["weight"] for f in members)
        contribution = sum(facts[f'fund.{f["fund_id"]}.selection_comparison']["return_contribution"] for f in members)
        split = f" 单只上限{cap:.0%}，该类等分给{len(members)}只，每只{members[0]['weight']:.1%}。" if len(members) > 1 else ""
        rows.append([name, percentage(weight), role + split, pp(contribution)])
    status = "超过复核线，需要重新核对风险承受能力" if target["max_drawdown"] > threshold else "低于复核线，未来仍可能突破"
    note = (f'<h3>权重从哪里来</h3><p>本次输入期限{request["investment_horizon_years"]:g}年、采用{risk}档、'
            f'组合内额外预留比例{request["liquidity_reserve_ratio"]:.0%}。各类预算来自对应风险档的预设模板，'
            f'再考虑流动性需求、排除项和单只上限。样本最大回撤{target["max_drawdown"]:.2%}，相对输入的{threshold:.2%}复核线，{status}。</p>')
    note += table(["资金用途", "期初权重", "承担的任务与风险", "对区间组合收益的贡献"], rows)
    note += f'<p class="small">贡献等于期初权重乘以该基金区间总回报，加总为组合收益{target["cumulative_return"]:.2%}。净值区间 {target["start_date"]} 至 {target["end_date"]}，期初买入并持有。</p>'
    if scenario:
        other = scenario["metrics"]
        note += (f'<div class="callout"><strong>如果少配一些境内股票</strong><p>保持基金名单、海外、黄金与现金权重，'
                 f'把{scenario["shift"]*100:g}个百分点从境内股票转入原有债券，组内按原比例分配。'
                 f'同一段历史里，累计收益从{target["cumulative_return"]:.2%}变为{other["cumulative_return"]:.2%}，'
                 f'年化波动从{target["annualized_volatility"]:.2%}变为{other["annualized_volatility"]:.2%}，'
                 f'最大回撤从{target["max_drawdown"]:.2%}变为{other["max_drawdown"]:.2%}。'
                 '若原配置的跌幅影响资金用途，应重新确认风险档。该比较只改变期初权重。</p></div>')
    bonds = [r["fund_id"] for r in p["allocations"]["strategy"] if r["asset_class"] == "bond"]
    if len(bonds) == 2:
        a, b = bonds
        corr = facts["portfolio.observed_return_correlations"]["matrix"][a][b]
        pairs = facts["portfolio.disclosed_holding_overlap"]["pairs"]
        overlap = next((r["disclosed_direct_overlap_nav"] for r in pairs if {r["left"], r["right"]} == {a, b}), None)
        if corr is not None and overlap is not None:
            note += (f'<p><strong>两只债基分散了多少？</strong>{escape(a)} 和 {escape(b)} 的同窗总回报变动相关系数为{corr:.3f}，'
                     f'同一披露期可核对的直接持仓重叠为{overlap:.2%}（每只共同证券取两者净值权重较小值，再加总）。'
                     '拆分满足单只权重上限，利率与发债机构风险仍有重合。</p>')
    return note


def quarterly_comparison(code, group, facts):
    report = facts.get("scope.published_peer_comparisons", {})
    rows = report.get("groups", {}).get(group, [])
    chosen = next((row for row in rows if row["code"] == code), None)
    if not chosen or len(rows) < 2:
        return ""
    result = table(["人民币份额", "该季净值收益", "该季合同基准", "原始资料"], [
        [escape(row["name"]) + " " + escape(row["code"]), f'{row["return"]:.4%}', f'{row["benchmark_return"]:.4%}',
         source_link(row["url"], "管理人季报 §3.2.1")] for row in rows])
    other = next(row for row in rows if row["code"] != code)
    implication = ("同一标普500联接的A、C份额还需结合前端费用、服务费和预计持有期限比较；A份额暂停时，也要单独核实C的可买条件。"
                   if group == "sp500" else "该季有备选收益更高。" if other["return"] > chosen["return"] else "")
    if group == "money_market":
        implication += "要决定应急储备用哪只，仍需比较客户渠道到账时效、额度和同窗万份收益。"
    return (f'<h4>管理人同期披露的另一只份额</h4><p>{escape(report["period_start"])} 至 {escape(report["period_end"])}，'
            f'{escape(chosen["code"])}比{escape(other["code"])}的季度收益差为{pp(chosen["return"]-other["return"],4)}。'
            f'{implication}</p>{result}<p class="small">季报比较仅涵盖这个季度；池外份额没有参加全区间排序。</p>')


def fund_decisions(evidence, assessments=None):
    p, facts = evidence["presentation"], evidence["facts"]
    funds = {f["fund_id"]: f for f in p["funds"]}
    selected = facts["portfolio.weights"]
    notes = []
    for code, weight in selected.items():
        fund = funds[code]
        case = facts[f"fund.{code}.selection_comparison"]
        peers = case["same_peer"]
        tech = case["technical"]
        ranked = case["eligible_by_rule"]
        other = next((funds[i] for i in ranked if i in peers and i not in selected), None)
        parts = [f'<article class="decision" id="decision-{code}"><h3>{fund_anchor(fund)} <span>{weight:.0%}</span></h3>']
        if assessments and code in assessments:
            parts.append('<p>' + escape(assessments[code]).replace("\n", "<br>") + '</p>')
        if len(peers) == 1:
            parts.append('<p><strong>选择依据有限。</strong>完整净值池中，该目标分组只有这一只。入围来自模板的资产用途；单靠池内排名无法证明它优于同类。</p>')
        else:
            parts.append(f'<p>这只在符合本次规则的{len(ranked)}只该资产候选中排第{case["rank_in_eligible_asset_bucket"]}。先比较披露的管理、托管与销售服务费率之和，同费率再比较全样本年化波动，完全相同按代码排序。</p>')
        if other:
            fee_delta = fund["annual_recurring_fee"] - other["annual_recurring_fee"]
            vol_delta = fund["metrics"]["annualized_volatility"] - other["metrics"]["annualized_volatility"]
            why = "两者年费率相同，样本波动是本次取舍的依据" if abs(fee_delta) < 1e-12 else f"年费率相差{pp(fee_delta)}，费用顺序决定本次取舍"
            parts.append(f'<p><strong>与备选{fund_anchor(other)}相比，</strong>{why}。入选份额的年化波动较它相差{pp(vol_delta)}，全区间回报相差{pp(fund["metrics"]["cumulative_return"]-other["metrics"]["cumulative_return"])}。若渠道费用或下一窗口的波动顺序变化，需要重排。</p>')
        comparison = [funds[i] for i in ranked if i in peers] + [funds[i] for i in peers if i not in ranked]
        parts.append(table(["同组基金 / 份额", "年费率合计", "区间收益率", "年化收益率", "年化波动", "最大回撤", "最近63期", "资料"], [
            [fund_anchor(f), percentage(f["annual_recurring_fee"]), percentage(f["metrics"]["cumulative_return"]), percentage(f["metrics"].get("annualized_return")),
             percentage(f["metrics"]["annualized_volatility"]), percentage(f["metrics"]["max_drawdown"]),
             percentage(f["file"]["technical"]["windows"].get("63", {}).get("return")), source_link(f["source_url"], "档案")]
            for f in comparison]))
        lower_vol = [f for f in comparison if f["annual_recurring_fee"] is not None and
                     f["annual_recurring_fee"] > fund["annual_recurring_fee"] and
                     f["metrics"]["annualized_volatility"] < fund["metrics"]["annualized_volatility"]]
        if lower_vol:
            counter = min(lower_vol, key=lambda f: f["metrics"]["annualized_volatility"])
            parts.append(f'<p><strong>有一项指标备选更好。</strong>{fund_anchor(counter)}的年化波动为'
                         f'{counter["metrics"]["annualized_volatility"]:.4%}，低于入选份额的{fund["metrics"]["annualized_volatility"]:.4%}。'
                         f'但它的披露年费为{counter["annual_recurring_fee"]:.2%}，入选份额为{fund["annual_recurring_fee"]:.2%}。'
                         '本次规则优先考虑费用，两者的实际持有成本还取决于持有期和渠道申赎费。</p>')
        different = next((funds[i] for i in ranked if funds[i]["peer_group"] != fund["peer_group"]), None)
        if different:
            parts.append(f'<p>同一预算也考察了{fund_anchor(different)}。它的跟踪标的是{escape(different["file"]["profile"].get("跟踪标的","未披露"))}，年化波动{different["metrics"]["annualized_volatility"]:.2%}。换入会改变期限或市场暴露。</p>')
        parts.append(quarterly_comparison(code, fund["peer_group"], facts))
        manager = facts.get("investor.manager_records",{}).get(code)
        if manager:
            parts.append('<p><strong>谁在管理这只基金。</strong>'+managers_note(manager)
                         +' 任职起点各异，需同时看观察期、回撤及投资风格。 '+source_link(
                         f"https://fundf10.eastmoney.com/jjjl_{code}.html","核对历任经理")+'</p>')
        tracking = fund["file"]["tracking_quarter"]
        if tracking:
            parts.append(f'<p><strong>跟踪表现。</strong>截至{escape(tracking["end_date"])}的季度，管理人披露份额收益{tracking["return"]:.2%}，同期合同基准{tracking["benchmark"]:.2%}，相差{pp(tracking["excess"])}。单季差值衡量该季偏离；要估计跟踪误差，还需要连续的合同基准收益序列。</p>')
        values = tech["windows"]
        if all(str(n) in values for n in (21, 63, 126)):
            gains = [values[str(n)]["return"] for n in (21, 63, 126)]
            insight = ("货币基金按万份收益复利，曲线平滑主要反映计价方式；申赎到账时间更直接影响应急用途。" if fund["asset_class"] == "cash" else
                       "短期与中期方向相反，需观察接下来一个窗口能否延续。" if gains[0]*gains[1] < 0 else
                       "近两个窗口都在回落，继续持有需能承受这段下行。" if gains[0] < 0 else
                       "近两个窗口同向走高。观察后续净值能否维持中期趋势。")
            parts.append(f'<p><strong>净值技术面。</strong>截至{tech["end_date"]}，近21、63、126个共同观测期总回报依次为{gains[0]:.2%}、{gains[1]:.2%}、{gains[2]:.2%}，最新总回报指数相对126期均线偏离{pp(tech["ma126_gap"]).replace(" 个百分点","%")}。{insight}</p>')
        securities = fund["lookthrough"]["securities"]
        if securities:
            sec = securities[0]
            parts.append(f'<p><strong>主要风险敞口。</strong>{escape(sec["as_of_date"])}披露的可识别资产中，{escape(sec["name"])}占原基金净值{sec["nav_weight"]:.2%}；本次穿透覆盖{fund["lookthrough"]["resolved_nav_weight"]:.2%}。下一期报告若显示目标或持仓结构变化，需复核该基金承担的任务。</p>')
        parts.append(f'<p><strong>申赎条件。</strong>{escape(fund["subscription"]["source_text"])}。' +
                     ('受限的新增资金单列为客户现金，重新开放或复核可行替代后再决策。' if fund["subscription"]["subscription_status"] != "open"
                      else '实际下单前核实渠道费用、额度与到账时间。') + '</p>')
        parts.append('<p class="small">核对资料　' + fund_sources(fund) + '</p></article>')
        notes.append("".join(parts))
    return "".join(notes)


def rotation_note(evidence):
    rotation = evidence["rotation"]
    rows = rotation["sectors"]
    prior = rotation.get("prior_rank_date")
    selected = rows[:3] + [r for r in rows[-3:] if r not in rows[:3]]
    note = f'<p>以沪深300价格指数为基准，{len(rows)}个行业中有{sum(r["watchlist_eligible"] for r in rows)}个同时高于126期均线且近63期跑赢基准。'
    if prior:
        note += f'上期排名取{prior}收盘，两次排名间隔21个共同观测期。'
    note += '</p>' + table(["行业", "上期 → 本期名次", "21期超额", "63期超额", "126期超额", "63期自身涨跌", "126期均线"], [
        [escape(r["name"]), f'{r.get("prior_rank") or "—"} → {r["rank"]}', pp(r["relative_momentum_21"]),
         pp(r["relative_momentum_63"]), pp(r["relative_momentum_126"]), percentage(r["momentum_63"]),
         "线上" if r["above_ma_126"] else "线下"] for r in selected])
    for r in (rows[0], rows[-1]):
        note += f'<p><strong>{escape(r["name"])}。</strong>近63期自身涨跌{r["momentum_63"]:.2%}，相对沪深300为{pp(r["relative_momentum_63"])}。'
        if r.get("prior_rank"):
            change = r["prior_rank"] - r["rank"]
            note += f'综合名次较上期{"上升" if change>0 else "下降"}{abs(change)}位。' if change else '综合名次与上期相同。'
        note += '下一次收盘复核时，只要相对收益或均线条件不再满足，就移出观察名单。</p>' if r["watchlist_eligible"] else '需重新站上均线且63期跑赢基准才进入观察名单。</p>'
    for match in evidence["facts"].get("market.sector_fund_connections", []):
        sec = max(match["common"], key=lambda x: x["core_nav"])
        note += (f'<p><strong>{escape(match["sector"])}与本组合的联系。</strong>截至{escape(sec["date"])}，'
                 f'{escape(match["core"])}和跟踪{escape(match["index"])}的{escape(match["reference"])}都披露了'
                 f'{escape(sec["name"])}。这只证券占前者净值{sec["core_nav"]:.2%}、后者{sec["reference_nav"]:.2%}，'
                 f'折合本组合期初目标的{sec["portfolio_nav"]:.2%}。再买主题基金会叠加这只证券的暴露。'
                 f'持仓披露与行业价格信号日期不同；交集仅包含已披露证券。 {source_link("https://fundf10.eastmoney.com/jbgk_"+match["reference"]+".html","核对主题基金标的")}</p>')
    detailed = set(evidence["facts"]["scope.coverage"]["detailed_review_fund_ids"])
    losses = sorted((f for f in evidence["presentation"]["funds"] if f["fund_id"] in detailed
                     and f["fund_id"] not in evidence["facts"]["portfolio.weights"] and f["metrics"]["cumulative_return"] < 0),
                    key=lambda f: f["metrics"]["cumulative_return"])[:3]
    if losses:
        note += '<h3>近期行业走强时，也要看基金长期经历了什么</h3><p>下表选取详细研究池中未入选、全区间累计亏损最大的三只。行业排名观察最近几个窗口，基金回报涵盖整个共同样本。两者可能指向不同方向。</p>'
        note += table(["基金", "全样本起止", "区间累计回报", "年化收益率", "历史最大回撤"], [
            [fund_anchor(f), f['metrics']['start_date'] + ' 至 ' + f['metrics']['end_date'],
             percentage(f['metrics']['cumulative_return']), percentage(f['metrics'].get('annualized_return')), percentage(f['metrics']['max_drawdown'])] for f in losses])
    return note + '<p class="small">行业价格未计股息。行业排名用于筛选观察方向；具体场内产品和风险预算按本报告可取得的独立证据判断。 ' + source_link("https://q.10jqka.com.cn/thshy/", "同花顺行业行情") + ' · ' + source_link("https://finance.sina.com.cn/realstock/company/sh000300/nc.shtml", "沪深300行情") + '</p>'
