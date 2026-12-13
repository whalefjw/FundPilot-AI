"""Display conditional orders separately from the long-run ledger."""
from .html_account import money
from .html_evidence import escape, percentage as pct, source_link

CSS = """
#execution .orders{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:8px 0 16px}
#execution .orders div{padding:16px;border-radius:12px;background:#eef4f7;font-size:14px}
#execution .orders div:first-child{background:#115a51;color:white}
#execution .orders b{display:block;font-size:clamp(16px,1.75vw,24px);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
#execution .order{border:1px solid #d7e2ea;border-radius:12px;margin:12px 0;background:white;overflow:hidden}
#execution .order summary{display:grid;grid-template-columns:1fr auto;gap:5px 12px;padding:15px 17px;cursor:pointer;color:#183e60;list-style:none}
#execution .order summary:after{display:none}
#execution .order summary span{grid-column:1/-1;font-weight:400;font-size:14px;line-height:1.65}
#execution .order summary em{color:#885319;font-style:normal;font-variant-numeric:tabular-nums}
#execution .order.go summary{background:#ebf6f1}
#execution .order.go em{color:#075b4e}
#execution .rulebook{padding:6px 17px 14px;border-top:1px solid #dce4eb}
#execution .rulebook p{margin:9px 0}
#execution .rulebook strong{color:#124f72}
#execution .split{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
#execution .split span{padding:6px 10px;background:#eef4f7;border-radius:6px;font-variant-numeric:tabular-nums}
#execution .checks{padding:14px 16px;border-left:4px solid #b47b29;background:#fff7eb;color:#673f0a}
#execution .order summary:hover{box-shadow:inset 0 0 0 2px #448990}
@media(max-width:730px){#execution .orders,#execution .order summary{grid-template-columns:1fr}#execution .orders div{display:flex;flex-wrap:wrap;justify-content:space-between;padding:11px}#execution .order summary{padding:12px}}
"""


def entry(r):
    a = r["asset"]
    if not r["quota"]:
        return "本轮没有追加额度。已有同类仓位会抵扣目标，只有重算后出现缺口才重新评估。"
    if a=="cash":
        return "只在近5期累计万份收益复合回报非负、申赎开放且到账时效满足用途时考虑。一次完成，未增加流动性需求不追补。"
    if not r["limits"]:
        return "先补齐基金类别和净值。"
    five,gap,fall,_,_=r["limits"]
    text=(f"连续两次披露的复权净值均不低于各自20期均线，最新偏离不高于 {gap:.2%}，近5期涨幅不超过 {five:.2%}，"
          f"距近60期高点跌幅小于 {fall:.0%}。")
    if a!="bond":
        text+="近252期价格分位达到90%且20期涨幅超过8%时仍暂停。"
    if a=="domestic_equity":
        text+="同时要求下方大盘条件全部通过。"
    if a=="overseas_equity":
        text+="境外净值披露可能滞后，先等更新、开放申购并核实限额和境内外交易日。"
    return text


def followup(r):
    if len(r["steps"])<2:
        return "本轮没有后续批次。"
    if r["asset"]=="bond":
        return "首笔确认后至少等5个新净值，仍满足首笔条件才考虑第二笔。"
    return ("首笔确认后至少等5个新净值，第二笔确认后再等10个新净值。两次都要重新通过首笔条件，"
            "并且最新复权净值不低于60期均线。期间转弱就延期，不因下跌补仓。")


def sell(r):
    if r["asset"]=="cash":
        return "用钱时按实际缺口赎回，先核对到账日及快速赎回限额。近5期累计收益转负则暂停新增。若赎回安排不再满足用款期限，复核全部转回活期。"
    if not r["limits"]:
        return "缺少可验证的风控参数，暂停追加，人工核实产品和赎回条款。"
    trim,full=r["limits"][-2:]
    text=(f"距近60期高点跌幅达到 {trim:.1%}，且连续两期低于各自20期均线，复核减持当时市值的25%。"
          f"跌幅达到 {full:.1%}，同时连续两期低于各自20期及60期均线，改为复核全部退出。")
    if r["current"]:
        text+=f'按本次市值，四分之一约 {money(r["current"]/4)}，全部为 {money(r["current"])}，均为费前估算。'
    else:
        text+="当前空仓，这两条在持有后才适用。"
    return text


def evidence_line(r):
    q,m = r["quote"],r["metrics"]
    if not q or not m:
        return "资料不全，先核对净值和交易状态。"
    value="万份收益" if r["asset"]=="cash" else "单位净值"
    return (f'{escape(q["FSRQ"])} {value} {escape(q["DWJZ"])} 元，{escape(q["SGZT"])}、{escape(q["SHZT"])}。'
            f'复权序列截至 {m["end"]}，近5期 {m["gain5"]:+.3%}，近20期 {m["gain20"]:+.2%}，'
            f'较20期均线 {m["gap20"]:+.3%}，较60期均线 {m["gap60"]:+.2%}，'
            f'距近60期高点下跌 {m["pullback"]:.2%}，252期位置 {m["rank"]:.1%}。')


def status(r, pauses):
    if r["sale_review"]:
        return "复核减持或退出", "按最新持仓估算需复核 "+money(r["sale_review"])+"，请先核实可赎回份额、费用与最新净值。"
    if pauses:
        return "暂停新增", "账户风险条件未通过。"
    if r["first"]:
        return "首笔可考虑", "本轮通过筛查，申购前仍需确认最新披露、实际费率与渠道条件。"
    if not r["quota"]:
        return "保留原仓" if r["current"] else "不配置", "本轮没有新增缺口。"
    return "等待", "。".join(r["waits"])+"。"


def card(code,r,pauses):
    label,note=status(r,pauses)
    split="".join(f'<span>第{i}笔　{money(n)}</span>' for i,n in enumerate(r["steps"],1))
    days = r["holding_days"]
    age = ("未填写持有天数" if days is None else f"最短持有 {days} 天") if r["current"] else "当前未持有"
    fees = " / ".join(escape(" ".join(str(x) for x in row)) for table in r["fees"] for row in table)
    fee_link = source_link(f"https://fundf10.eastmoney.com/jjfl_{code}.html","核对费用")
    nav_link = source_link(f"https://fundf10.eastmoney.com/jjjz_{code}.html","历史净值与交易状态")
    return f"""<details id="order-{code}" class="order {'go' if r['first'] else ''}" {'open' if r['first'] or r['sale_review'] else ''}>
    <summary><strong>{code} · {escape(r['name'])}</strong><em>{label}　{money(r['first'])}</em>
    <span>已有 {money(r['current'])}　分批参考额度 {money(r['quota'])}　·　{escape(note)}</span>
    <span>查看或收起分批、减仓与退出条件 ↓</span></summary>
    <div class="rulebook"><p>{evidence_line(r)}</p>
    <p><strong>首笔条件　</strong>{entry(r)}</p>
    {f'<div class="split">{split}</div><p class="small">仅在条件满足且还有缺口时按顺序复核。上方首笔为零时，第一笔也必须等。</p>' if split else ''}
    <p><strong>怎么加仓　</strong>{followup(r)}</p>
    <p><strong>何时减持或退出　</strong>{sell(r)}</p>
    <p class="small">{age}。{nav_link} · {fee_link} · <a href="#fund-{code}">基金资料</a></p>
    <p class="small">历史费率表供核对，具体按份额与当日公告确认。{fees or '未取得完整赎回费表。'}</p></div></details>"""


def section(facts):
    plan=facts.get("client.execution")
    if not plan:
        return ""
    market=facts.get("market.timing",{}).get("market")
    market_line="缺少大盘依据，境内股票不新增。"
    if market:
        market_line=(f'上证 {market["sh"]:,.2f} 点，60日线 {market["sh_ma"]:,.2f} 点。沪深300 {market["csi"]:,.2f} 点，'
                     f'60日线 {market["csi_ma"]:,.2f} 点。站上20日线和126日线的行业分别有 {market["above20"]} 和 {market["above126"]} 个，'
                     f'总计 {market["total"]} 个。境内股票首笔要求两指数都高于60日线，短中期宽度分别至少50%和30%，'
                     '全市场正市盈率中位数的历史分位可核且不超过75%，上证无追高警报。均线每天重算。')
    rows=plan["rows"]
    ordered=sorted(rows,key=lambda k:(not rows[k]["sale_review"],-rows[k]["first"],not rows[k]["quota"],k))
    cards="".join(card(k,rows[k],plan["pauses"]) for k in ordered)
    alerts="。".join(map(escape,plan["pauses"]))
    risk=plan["first_risk"]
    risk_line=("无法复算持仓风险，先暂停。" if risk is None else
               f'按首批完成后的持仓重放，历史最大回撤 {pct(risk["drawdown"])}，按配置本金折算约 {money(risk["drawdown_cents"])}。'
               f'若各基金各自最差的连续21期跌幅同时出现，损失约 {money(risk["adverse21_cents"])}。')
    return f"""<section class="section" id="execution"><h2>下一笔怎么做</h2>
    <p class="intro">{plan['check_date']} 首次核对，{plan['next_review']} 再复核。日期是提醒，遇休市顺延到开放日。次日交易前若有新净值、公告或持仓变化，须先刷新。场外成交净值事先未知。</p>
    <div class="orders"><div>通过首笔筛查<b>{money(plan['first_total'])}</b></div>
    <div>等待择时或后续批次<b>{money(plan['deferred'])}</b></div>
    <div>其他暂留现金<b>{money(plan['unallocated'])}</b></div></div>
    <p>首批后组合内现金 <strong>{money(plan['remaining_cash'])}</strong>，包括上面两项暂留金额。组合外应急金不动用。本轮行业ETF首笔为零，行业替代只作观察。</p>
    {f'<p class="checks">{alerts}。</p>' if alerts else ''}
    <p class="checks">{risk_line} 复核预算 {money(plan["loss_budget"])}。两项择高核对，不能相加。压力情景用真实历史跌幅构造，各自低点未必同时发生。未来仍可能超预算。</p>
    <h3>逐只查看首笔与退出条件</h3>
    <p class="small">首笔金额只对应本次快照。每批以剩余缺口、可用现金、渠道限额和列示金额中最低者为上限。后续先扣除已成交与在途金额，重算风险，禁止重复执行同一份清单。</p>
    {cards}
    <h3>大盘如何影响这份计划</h3><p>{market_line} <a href="#timing">核对行业信号</a></p>
    <h3>卖出后，钱先放在哪里？</h3>
    <p>本次仅研究退出条件，不自动卖出。赎回款到账前计入可用资金 0 元。实际到账净额先全部回到现金账户，按顺序补足应急金、到期还款和刚性支出缺口。若因亏损或趋势破坏退出，余款保留现金至下次复核，不立即买回。</p>
    <p>若只因超配减持，复核通过后先补货币基金目标缺口，再补债券缺口，两者都要通过当期条件，余款留现金。没有缺口不追加。单只超上限先复核超出额，大类超过目标3个百分点以上时复核回到目标，同类按剩余市值比例分摊，与趋势减仓取较大值，不重复相加。</p>
    <p>实际组合亏损达到预算时暂停新增。产品改变投资目标、跟踪标的或资金用途提前时，重新评估是否全部退出。缺持仓天数、份额或赎回条件时，不推算到账净额。所有门槛均为待检验的项目规则，复权均线不代表可成交的价格。</p>
    <a href="#account">查看完整缺口和现金来源 ↓</a></section>"""


def markdown(facts):
    p=facts["client.execution"]
    lines=["## 分批与退出复核","",f'首次核对 {p["check_date"]}，下次复核 {p["next_review"]}。首批 {money(p["first_total"])}，余留现金 {money(p["remaining_cash"])}。',
           *p["pauses"],"","预估赎回款不参与买入。到账净额先保留现金并补预留缺口，风险退出后等下一轮核验，超配减持待复核后按货币基金、债券的缺口顺序研究。",""]
    for code,r in p["rows"].items():
        label,note=status(r,p["pauses"])
        lines.extend([f'### {code} {r["name"]} · {label} {money(r["first"])}', "",note,entry(r),
                      "条件批次上限（元） "+" / ".join(money(n) for n in r["steps"]) if r["steps"] else "无新增计划",
                      followup(r),sell(r),""])
    return lines
