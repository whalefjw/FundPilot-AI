"""Deterministic, self-contained and escaped HTML delivery of reviewed research."""

import base64
import hashlib
import json
from .html_evidence import allocation_note, escape, fund_decisions, percentage, rotation_note, source_link

from . import html_account, html_execution, html_plan, plan_assets
from .html_assets import CSS, JS
from .html_investor import investor_sections
from .html_discovery import discovery_section
from .html_timing import timing_section
from .html_career import career_section
from .reporting import render as render_markdown

LABELS = {"domestic_equity": "境内股票", "bond": "债券", "overseas_equity": "海外股票", "gold": "黄金", "cash": "货币基金", "mixed": "混合基金"}
COLORS = {"domestic_equity": "#167d9a", "bond": "#163f6b", "overseas_equity": "#7364a5", "gold": "#ad781c", "cash": "#5b8c82"}


def paragraphs(value):
    return '<p class="research-text">' + escape(value).replace("\n", "<br>") + '</p>'


def safe_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def initial_svg(values, dates):
    low, high = min(values), max(values)
    span = high-low or 1
    points = " ".join(f"{64+i/(len(values)-1)*818:.2f},{225-(value-low)/span*190:.2f}" for i, value in enumerate(values))
    return f'<svg id="history-chart" class="chart" viewBox="0 0 900 270" role="img" aria-label="历史组合路径，可切换财富指数与回撤"><polyline points="{points}" class="curve"/><text x="64" y="261">{escape(dates[0])}</text><text x="882" y="261" text-anchor="end">{escape(dates[-1])}</text></svg>'


def render_html(evidence, research, review, *, study=None):
    if "presentation" not in evidence:
        return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FundPilot 历史报告</title><style>'+CSS+'</style><main><p>此历史报告尚未附带本版交互图表数据。</p><pre style="white-space:pre-wrap">'+escape(render_markdown(evidence,research,review))+'</pre></main></html>'
    p = evidence["presentation"]
    request = evidence["request"]
    facts = evidence["facts"]
    rows = p["allocations"]["strategy"]
    funds = {row["fund_id"]: row for row in p["funds"]}
    barrier = facts["portfolio.execution_conditions"]
    approved = review.get("verdict") == "no_blocking_findings"
    state = "已独立审核 · 待人工验收" if approved else "页面预览 · 未完成独立审核"
    fictional = "本页使用明确标记的课程验证需求；市场数据来自真实公开资料。" if request["is_fictional"] else "本页依据本次输入需求生成，最终配置取舍仍需人工确认。"
    risk = {"moderate": "中等", "conservative": "保守", "growth": "进取"}.get(request["risk_preference"], request["risk_preference"])
    metric = p["paths"]["strategy"]["metrics"]
    allocation_html = ''.join(f'<tr><td>{escape(row["name"])}<span class="small">{escape(row["fund_id"])}</span></td><td class="numeric">{percentage(row["weight"])}</td><td class="numeric">¥{row["budget_cents"]/100:,.2f}</td></tr>' for row in rows)
    allocation_bar = ''.join(f'<div class="allocation-segment" style="width:{row["weight"]*100:.6f}%;background:{COLORS.get(row["asset_class"],"#aab8c7")}"></div>' for row in rows)
    warning = ''
    if barrier["barriers"]:
        names = '、'.join(funds[code]["name"] for code in barrier["barriers"])
        warning = f'<aside class="callout"><strong>{percentage(barrier["affected_target_weight"])}目标资金需要等待条件确认</strong>{escape(names)}在采集时存在申购限制或状态未知。先保留这部分客户现金，核对渠道或重新审核替代方案。点击“当前资金安排”可查看相应历史情景。</aside>'
    execution = html_execution.section(facts)
    personal = "client.topups" in facts
    ledger = html_account.ledger(facts) if personal else ""
    if personal:
        warning = '<p class="callout">以下两种情景均假设从零建仓，用于比较历史表现。持仓与预算上限见<a href="#account">我的配置清单</a>为准。</p>'
    enhanced = all(f"fund.{r['fund_id']}.selection_comparison" in facts for r in rows)
    evidence_blocks = {}
    def references(ids):
        links = []
        for key in ids:
            if key not in facts:
                continue
            label = f"证据 {len(evidence_blocks)+1}"
            anchor, number = evidence_blocks.setdefault(key, (f"fact-{len(evidence_blocks)+1}", label))
            links.append(f'<a href="#{anchor}">{number}</a>')
        return " · ".join(links)
    comments = []
    for item in research.get("fund_selection", []):
        code = item["fund_id"]
        comments.append('<p><strong>' + escape(funds.get(code, {}).get("name", code)) + '</strong></p>' +
                        paragraphs(item["assessment"]) + references(item["evidence_ids"]))
    for item in research.get("claims", []):
        comments.append(paragraphs(item.get("text", item.get("statement",""))) + references(item["evidence_ids"]))
    appendix = "".join('<details id="' + anchor + '"><summary>' + number + ' · ' + escape(key)
                       + '</summary><pre class="fact-value">' + escape(json.dumps(facts[key], ensure_ascii=False, indent=2))
                       + '</pre></details>' for key, (anchor, number) in evidence_blocks.items())
    assessments = {item["fund_id"]: item["assessment"] for item in research["fund_selection"]} if research.get("role") == "research" else {}
    decisions = fund_decisions(evidence, assessments) if enhanced else "".join(comments)
    allocation_why = allocation_note(evidence) if enhanced else paragraphs(research['allocation_view'])
    rotation_why = rotation_note(evidence) if enhanced else ""
    lookup = """<section class="lookup" id="lookup"><label for="catalogue-search">查一只基金</label>
    <input id="catalogue-search" type="search" placeholder="输入六位基金代码或名称" autocomplete="off">
    <p id="catalogue-count" class="small" aria-live="polite"></p><div id="catalogue-body"></div>
    <div id="fund-file" aria-live="polite"></div></section>"""
    review_areas = {"data":"数据与时点", "calculations":"计算口径", "suitability":"需求适配", "selection":"基金选择", "rotation":"行业观察", "allocation":"配置与执行", "costs":"费用", "limitations":"局限"}
    review_html = ''.join('<p><strong>'+review_areas.get(area,escape(area))+'</strong><br>'+escape(value)+'</p>' for area,value in review.get("coverage",{}).items())
    findings_html = ''.join('<li>'+escape(item["message"])+'；'+escape(item["required_change"])+'</li>' for item in review.get("findings",[]))
    limits = ''.join('<li>'+escape(value)+'</li>' for value in research["limits"])
    missing_labels = {"customer_channel_specific_transaction_costs":"客户实际渠道的申购、赎回与优惠费率仍待确认。",
                      "complete_ETF_lookthrough":"穿透仍不完整：部分基金只披露前列持仓，未知比例不能视为现金。",
                      "daily_industry_valuations_and_crowding":"尚缺日频行业估值与拥挤程度，不能据此自动轮动调仓。",
                      "historical_point_in_time_constituents":"尚缺历史每个时点的成分与当时可得信息，不能把静态历史路径当作策略回测。"}
    missing = ''.join('<li>'+escape(missing_labels.get(value,value))+'</li>' for value in research["missing_data"])
    urls = {}
    for source in p.get("lookthrough_sources",[]):
        if source.get("source_url"):
            urls[source["source_url"]] = source.get("title", source.get("scope", "底层ETF持仓披露"))
    valuation = facts.get("market.csi300_official_monthly_valuation",{})
    if valuation.get("source_url"): urls[valuation["source_url"]] = "中证指数官方月报（观察日期 "+valuation["as_of_date"]+"）"
    for row in rows: urls[funds[row["fund_id"]]["source_url"]] = row["name"]+"：来源平台资料"
    sources = ''.join('<li>'+source_link(url,title)+'</li>' for url,title in urls.items())
    choices = ''.join('<option value="'+escape(f["fund_id"])+'">'+escape(f["name"])+' ('+escape(f["fund_id"])+')</option>' for f in p["funds"])
    types = ''.join('<option value="'+key+'">'+value+'</option>' for key,value in LABELS.items() if any(f["asset_class"]==key for f in p["funds"]))
    verdict, entry_view, industry_view = investor_sections(evidence)
    careers = career_section(evidence)
    career_links = '<a href="#career">经理历任业绩</a><a href="#peers">为什么选这只</a>' if careers else ""
    timing = timing_section(facts)
    discovery = discovery_section(evidence)
    discovery_link = '<a href="#discovery">入围行业与基金</a>' if discovery else ''
    listed = facts.get("investor.sector_etfs", [])
    insight = html_plan.overview(evidence,study) if execution else ""
    history = html_plan.historical(study) if execution else ""
    market = html_plan.industries(evidence, {'timing': timing, 'entry': entry_view, 'discovery': discovery, 'industry-etfs': industry_view, 'rotation': True}) if execution else ""
    graph = [dict(name=study["labels"][k],values=study["runs"][k]["nav"])
             for k in ("hold","dca","full")] if study and execution else None
    script = JS + (plan_assets.JS if execution else "")
    data = safe_json({"study":graph,"presentation":p,"nodeNames":p.get("node_names",{}), "listedEtfs":listed})
    script_hash = base64.b64encode(hashlib.sha256(script.encode('utf-8')).digest()).decode('ascii')
    head = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{script_hash}'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'"><title>FundPilot 基金配置研究 · {escape(evidence['as_of_date'])}</title><style>{CSS}{html_execution.CSS if execution else ''}{html_account.CSS if personal else ""}{plan_assets.CSS if execution else ""}</style></head><body class="{'personal' if execution else 'standard'}">'''
    navigation = html_plan.rail(careers) if execution else f"""{('<a href="#execution">分批买入与退出</a>' if execution else '')}{('<a href="#account">我的配置清单</a>' if personal else '')}{('<a href="#timing">现在值得买吗</a>' if timing else '')}{career_links}{discovery_link}{('<a href="#verdict">本次研究结论</a><a href="#entry">大盘位置与估值</a>' if verdict else '')}{('<a href="#industry-etfs">行业ETF怎么选</a>' if industry_view else '')}<a href="#lookup">按代码查基金</a><a href="#allocation">资金如何分配</a><a href="#decisions">逐只选基依据</a><a href="#history">历史收益与风险</a><a href="#exposure">穿透底层资产</a><a href="#funds">基金筛选与比较</a><a href="#rotation">行业观察</a><a href="#evidence">来源与独立审核</a>"""
    opening = insight or f"""<header><h1>{'首笔买多少，<br>什么时候该等？' if execution else '已有持仓怎么配，<br>这次还要买多少？' if personal else '这笔钱怎么配，<br>现在该不该加行业？'}</h1><p class="intro">先看可承受的损失和可用资金，再看大盘位置、行业机会和具体基金。</p><p class="small">{fictional}</p><dl class="brief"><div><dt>配置本金{('（含持仓）' if personal else '')}</dt><dd>¥{request['capital']:,.2f}</dd></div><div><dt>投资期限</dt><dd>{request['investment_horizon_years']:g}年</dd></div><div><dt>风险偏好</dt><dd>{escape(risk)}</dd></div><div><dt>{'组合外应急金' if personal else '期初应急资金比例'}</dt><dd>{html_account.money(facts['client.account']['emergency']) if personal else percentage(request['liquidity_reserve_ratio'])}</dd></div></dl></header>"""
    body = f'''
<div class="frame"><aside class="sidebar"><div class="brand">FundPilot<small>基金选择与资产配置研究</small></div><nav aria-label="报告目录">{navigation}</nav><p class="small">真实公开资料<br>离线可读，保留证据<br>研究报告不执行交易</p></aside>
<main><div class="topline"><span>研究日期 {escape(evidence['as_of_date'])}<br>共同净值截至 {escape(metric['end_date'])}</span><span class="status">{state}</span><button class="print-button" id="print-report">打印 / 保存 PDF</button></div>
{opening}{execution}{ledger}{lookup}
<section class="section hero" id="allocation"><div class="section-header"><h2>{'战略配置与对照情景' if personal else '资金如何分配'}</h2><span class="small">比例合计100%，金额以人民币元表示</span></div><div class="switch" role="group" aria-label="配置视图"><button data-mode="strategy" aria-pressed="true">战略目标</button><button data-mode="temporary" aria-pressed="false">{'受限留现金情景' if personal else '当前资金安排'}</button></div><div id="allocation-bar" class="allocation-bar" role="img" aria-label="资产类别分配比例">{allocation_bar}</div><div id="allocation-legend" class="allocation-legend"></div><p id="mode-note" class="small">战略权重是研究目标，受限部分尚不能按此执行。</p>{warning}<div class="table-wrap"><table><thead><tr><th>基金 / 资金用途</th><th class="numeric">期初比例</th><th class="numeric">研究预算</th></tr></thead><tbody id="allocation-body">{allocation_html}</tbody></table></div>{allocation_why}<details><summary>配置研究说明</summary><div>{paragraphs(research['allocation_view'])}</div></details><details><summary>核对本次需求与适配边界</summary><div>{paragraphs(research['client_fit'])}</div></details></section>
<section class="section" id="decisions"><h2>为什么选这只基金</h2><p class="intro">同类比较统一使用 {escape(metric["start_date"])} 至 {escape(metric["end_date"])} 的总回报序列，共 {metric["observations"]} 个观测。另列的季报数据按各自披露区间比较。点击基金名称可打开档案。</p>{decisions}</section>
{careers}
<section class="section" id="history"><h2>历史上，经历了什么？</h2><p class="intro">将起点设为100，观察持有过程中的变化。这里展示的是按本次规则重放的历史路径，不是账户实际业绩，也不预测未来。</p><div class="metrics"><div class="metric"><span>样本区间累计收益</span><strong id="metric-return">{percentage(metric['cumulative_return'])}</strong></div><div class="metric"><span>年化收益率（复合）</span><strong id="metric-cagr">{percentage(metric.get('annualized_return'))}</strong></div><div class="metric"><span>年化波动，越大起伏越大</span><strong id="metric-volatility">{percentage(metric['annualized_volatility'])}</strong></div><div class="metric"><span>历史最大回撤</span><strong id="metric-drawdown">{percentage(metric['max_drawdown'])}</strong></div></div><div class="switch" role="group" aria-label="历史图表指标"><button data-metric="wealth" aria-pressed="true">财富指数</button><button data-metric="drawdown" aria-pressed="false">距历史高点的跌幅</button></div>{initial_svg(p['paths']['strategy']['wealth'],p['dates'])}<div id="chart-tooltip" class="chart-tooltip" aria-live="polite">移动指针查看日期和数值；主要指标同时以文字显示。</div><p id="history-note" class="note">期初配置、持有、不再平衡，不计渠道交易成本。</p><details><summary>怎样理解回撤和这段历史？</summary><div><p>历史最大回撤是样本中从高点跌到低点的最大幅度，不是未来最大亏损。你输入的{percentage(request['historical_drawdown_review_threshold'])}为历史风险复核阈值，不是保本承诺。基金运营费用已反映在净值中，渠道申赎费用尚未计入。</p><p>样本共{metric['observations']}个对齐观测，波动率年化因子{metric['periods_per_year']}。QDII净值日期不代表所有市场同时定价。现金情景把当前限制应用于整段历史，按零利息计算，不能当成当时真实可获得的策略。</p></div></details></section>
{history}
<section class="section" id="exposure"><h2>穿透之后，实际投向哪里？</h2><p class="intro">沿着基金与目标ETF的披露关系，追溯到股票、债券和黄金合约。下列比例以原基金或组合净值为分母，未披露部分保持未知。</p><div class="toolbar"><label for="exposure-fund">查看范围</label><select id="exposure-fund"><option value="portfolio">本次战略组合</option>{choices}</select></div><div class="coverage" role="img" aria-label="已穿透证券与未知部分"><div id="coverage-known" class="coverage-known"></div></div><p id="coverage-text" class="small"></p><div id="asset-bars"></div><p class="note">仅展示权重较大的已识别资产，柱长用于比较，右侧百分比才是净值占比。季报前十大持仓不代表全持仓。未知部分可能包含其他证券、现金、衍生品及负债影响，不能全部视为现金。不同披露日期不混算同一证券。</p><details><summary>展开基金到ETF再到底层资产的路径</summary><div id="exposure-paths"></div></details></section>
<section class="section" id="funds"><h2>把基金放在一起比较</h2><p>从{len(p['funds'])}只具有完整区间数据的基金中挑选，最多勾选3只并排比较。输入名称、代码或选择类别后显示匹配项。</p><div class="toolbar"><label class="visually-hidden" for="fund-search">搜索已研究基金</label><input type="search" id="fund-search" placeholder="搜索名称、代码或分组"><label for="fund-type">类别</label><select id="fund-type"><option value="">全部</option>{types}</select></div><p id="fund-count" class="small"></p><div class="table-wrap"><table><thead><tr><th>比较</th><th><button data-sort="fund_id">基金名称 / 代码</button></th><th class="numeric"><button data-sort="cumulative_return">区间收益率 ↕</button></th><th class="numeric"><button data-sort="annualized_return">年化收益率 ↕</button></th><th class="numeric"><button data-sort="max_drawdown">历史回撤 ↕</button></th><th class="numeric"><button data-sort="fee">经常性年费率 ↕</button></th><th>申购状态</th></tr></thead><tbody id="fund-body"></tbody></table></div><p id="compare-message" class="small" aria-live="polite"></p><div id="comparison" class="comparison" aria-live="polite"></div><p class="note">“未取得”的费率不按0处理。经常性年费率是已披露管理、托管、销售服务费率之和，不是客户全部成本，基金内部与ETF层面费用安排仍应查公告。申购状态只是采集时平台观察；预算不是实际成交份额。</p></section>
{market}{timing}{entry_view}{discovery}{industry_view}{verdict}
<section class="section" id="rotation"><div class="section-header"><h2>哪些行业值得继续观察？</h2><span class="small">收盘信号截至 {escape(p['rotation']['as_of_date'])}</span></div>{rotation_why}<div class="toolbar"><label for="rotation-mode">排序依据</label><select id="rotation-mode"><option value="score">相对强弱得分（0–100）</option><option value="relative">63期相对基准收益差</option></select></div><div id="sector-bars"></div><p class="note">覆盖同花顺{len(p['rotation']['sectors'])}个行业。得分由21/63/126期相对强弱按20%/50%/30%加权，观察名单另需满足趋势条件。得分不是上涨概率；相对强也可能绝对下跌。本轮没有据此自动调仓。</p><details><summary>阅读市场判断和轮动信号的限制</summary><div>{paragraphs(research['market_view'])}{paragraphs(research['rotation_view'])}</div></details></section>
<section class="section" id="evidence"><h2>依据、未知项与独立审核</h2>{paragraphs(review.get('summary','本轮审核尚未完成。'))}<details><summary>研究文字与逐条引用</summary><div>{"".join(comments)}{appendix}</div></details><details><summary>独立审核逐项检查了什么？</summary><div>{review_html}<ul>{findings_html}</ul></div></details><details><summary>哪些数据与方法仍有局限？</summary><div><ul>{limits}</ul><h3>仍需补充或核对</h3><ul>{missing}</ul></div></details><details><summary>打开原始资料与核对版本</summary><div><ul class="source-list">{sources}</ul><p class="small">源文件保留采集时间和哈希；季度报告由基金管理人编制，部分链接由信息披露或数据平台分发。这里的持仓属于披露时点，不是实时账户。</p><p class="hash">冻结证据：{escape(evidence['evidence_sha256'])}</p></div></details></section><footer>FundPilot AI · 个人基金研究原型。研究结论和战略模板不构成收益保证；报告仍待人工验收，网页不执行交易。所有图表随本文件保存，打开时不请求外部数据。</footer></main></div>
<noscript><p class="callout">浏览器未启用脚本，资金表和研究文字仍可阅读；筛选、切换及部分图表需要启用JavaScript。</p></noscript>'''
    return head + body + '<script type="application/json" id="report-data">'+data+'</script><script>'+script+'</script></body></html>'
