"""Render the auditable path from industry signal to product and share class."""
from .html_evidence import escape, percentage, pp, source_link, table


def insurance_comparison(products):
    rows = [p for p in products if p.get("exposure",{}).get("weight") is not None]
    if not rows:
        return ""
    result = '<h3>买一万元，持仓里能认出多少保险股？</h3>'
    for period in sorted({p["exposure"]["period"] for p in rows}, reverse=True):
        same_period = [p for p in rows if p["exposure"]["period"] == period]
        result += f'<p>按 {escape(period)} 披露的前十大股票，统计中国平安、中国太保、中国人寿、新华保险和中国人保。金额按一万元折算，仅代表已识别持仓。</p>'
        for product in sorted(same_period, key=lambda p:-p["exposure"]["weight"]):
            exposure = product["exposure"]
            weight = exposure["weight"]
            code = exposure["code"]
            names = "、".join(f'{r["name"]} {percentage(r["nav_weight"])}' for r in exposure["holdings"])
            result += (f'<div class="insurer" data-insurer="{code}"><a href="#fund-{code}">'
                       f'{escape(product["classes"][0]["name"])} · {code}</a>'
                       f'<span class="exposure-bar"><i style="width:{weight:.3%}"></i></span>'
                       f'<strong>{percentage(weight)} · ¥{weight*10000:,.0f}</strong></div>'
                       f'<p class="small">{escape(names)}　{source_link(exposure["url"],"核对持仓")}</p>')
    return result


def discovery_section(evidence):
    facts = evidence["facts"]
    info = facts.get("investor.discovery")
    if not info:
        return ""
    groups = evidence["presentation"]["discovery"]
    entry = facts["investor.market_entry"]
    scenario = facts.get("investor.industry_scenario") or {}
    etfs = {r["code"]:r for r in facts["investor.sector_etfs"]}
    html = ('<section class="section" id="discovery"><h2>哪些行业值得跟踪，能买到什么基金？</h2>'
            f'<p class="intro">{entry["signal_date"]} 收盘，{info["examined_sectors"]} 个行业中有 {len(groups)} 个站上126期均线，'
            '且近63期跑赢沪深300。排名依据21、63、126期相对强弱。</p>')
    if not groups:
        return html+'<p>本期没有行业通过两项条件，保留原有资产配置。</p></section>'
    html += (f'<p>从 {info["catalogue_size"]:,} 条目录按行业和相关词检索，找到 {info["lead_count"]} 个代码，'
             f'核实 {info["verified_codes"]} 个份额。按基金全称去重后共 {info["products"]} 只产品，'
             f'其中 {len(etfs)} 只场内 ETF 进入完整数据比较。不同份额和重合的行业名单只计一次。</p>')
    if not info["verified_run"]:
        html += '<p>本次仅有目录线索，须补采基金档案后核对跟踪标的。</p>'
    elif "market.timing" in facts:
        html += (f'<p>按已核实的标的名称去重得到 {info["mandates"]} 个跟踪标的。'
                 '产品明细保留“该基金无跟踪标的”一类，但这一类没有对应指数，不计入标的数。</p>')
    summary, panels = [], []
    for group, counts in zip(groups,info["watchlist"]):
        signal = group["signal"]
        name = signal["name"]
        products = group["products"]
        anchor = "sector-"+escape(signal["sector_id"])
        rank = f'{signal["prior_rank"] or "—"} → {signal["rank"]}'
        if scenario.get("code") in counts["passed"]:
            decision = "试算 "+scenario["code"]
            reason = "已通过产品检查，行业额度与原有仓位如何调整见下方试算。"
        elif counts["passed"]:
            decision = "保留备选"
            reason = "有产品通过筛查，本轮未分配额度。检查账户权限、预算和其他入围方向的排序。"
        elif not products:
            decision = "待补产品"
            reason = "暂未找到档案已核实的产品，保留行业信号。"
        elif name == "保险":
            decision = "先观察"
            reason = ("保险主题基金较贴近行业，但需核对集中度、费用和交易渠道。证券保险 ETF 同时承担券商风险。"
                      "复核时看绝对收益能否改善、证券走势是否同步，以及组合已有的金融股敞口。")
        elif name == "白酒":
            decision = "先比较白酒指数"
            reason = "优先核对专门跟踪白酒指数的产品。酒类 ETF 涵盖其他酒种，还要检查追高条件和行业成分。"
        elif name in ("黑色家电","小家电","白色家电"):
            decision = "等成分确认"
            reason = "家电指数同时覆盖多个细分行业。先核实目标细分行业的持仓权重，多个家电信号共用的产品只计一次。"
        else:
            decision = "暂缓新增"
            reason = "本轮没有通过全部条件的场内产品，先核对跟踪标的、交易条件与风险。"
        current = next((r for r in facts.get("market.timing",{}).get("industries",[]) if r["name"]==name),None)
        if current and not current["ready"]:
            decision = current["label"]
            reason = f'<a href="#timing-{current["id"]}">查看该行业还需满足的买入条件</a>。'+(
                reason if not current["products"] else "已有产品通过初筛，择时条件未齐，暂不新增。")
        summary.append([f'<a href="#{anchor}">{escape(name)}</a>',rank,percentage(signal["momentum_63"]),
                        pp(signal["relative_momentum_63"]),str(len(products)),decision])
        panel = (f'<details id="{anchor}" class="sector-case"><summary>{escape(name)} · {decision} · {len(products)} 只产品</summary>'
                 f'<div><p>{reason}</p><p>近21期涨跌 {percentage(signal["momentum_21"])}，63期涨跌 {percentage(signal["momentum_63"])}，'
                 f'126期涨跌 {percentage(signal["momentum_126"])}。')
        if signal["momentum_63"] < 0:
            panel += '近63期跑赢基准的同时仍有亏损，排名上升也可能是跌幅较小。'
        panel += '</p>'+insurance_comparison(products)
        if name=="银行" and "market.timing" in facts:
            bank=[p["classes"][0]["code"] for p in products
                  if p["mandate"]=="中证银行指数" and p["vehicle"]=="ETF"]
            rejected={}
            for code in bank:
                if code not in etfs:
                    rejected.setdefault(entry.get("unavailable",{}).get(code,"资料未齐"),[]).append(code)
            if bank:
                panel += (f'<p>中证银行指数共找到 {len(bank)} 只 ETF，'
                          f'{sum(c in etfs for c in bank)} 只进入场内比较。联接、LOF 和其他份额单列。</p>')
                for reason,codes in rejected.items():
                    panel += f'<p>{escape("、".join(sorted(codes)))} 因{escape(reason)}。</p>'
        rows = []
        for product in products:
            code = product["classes"][0]["code"]
            links = " · ".join(f'<a href="#fund-{s["code"]}">{s["code"]}</a>' for s in product["classes"])
            note = escape(product["relation"])
            if code in etfs:
                outcome = "；".join(etfs[code]["reasons"]) or "通过产品筛查"
                note += f' · <a href="#etf-{code}">{escape(outcome)}</a>'
            elif code in entry.get("unavailable",{}):
                note += " · "+escape(entry["unavailable"][code])
            if product.get("holdings_error"):
                note += " · 持仓待核"
            rows.append([source_link(product["classes"][0]["url"],product["classes"][0]["name"]),
                         links,escape(product["vehicle"]),escape(product["mandate"] or "待核"),note])
        if rows:
            panel += table(["产品与档案","份额代码","类型","公开跟踪标的","匹配与筛查"],rows)
        if group["missing"]:
            panel += '<p>以下代码的产品身份或档案待核，未纳入比较。'+escape("、".join(group["missing"]))+'</p>'
        panels.append(panel+'</div></details>')
    html += table(["查看行业","上期 → 本期","63期涨跌","对沪深300","产品数","本轮判断"],summary)
    return (html+'<p class="small">点击行业展开产品。名称匹配仅用于发现线索，场外份额需再核渠道、申购和费率。'
            '本页显示的是按公开名称和标的找到的产品，可能遗漏名称未体现行业的基金。</p>'+''.join(panels)+'</section>')
