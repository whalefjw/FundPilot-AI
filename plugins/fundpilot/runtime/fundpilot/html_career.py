"""Fund-specific tradeoffs plus an offline, searchable career explorer."""
from .html_evidence import escape, percentage as pct, pp, table, source_link


def verdict(code,other,rows):
    a,b=rows[code],rows[other]
    if b["selected"]:
        return "共同入选，同类持仓仍可能重叠"
    if b["extra"]:
        return "补充对照，未核齐核心池要求的全部资料"
    if a["fee"] is None or b["fee"] is None:
        return "费用资料待核"
    if a["fee"]!=b["fee"]:
        return "每万元按年费率相差约 %.2f 元"%(abs(b["fee"]-a["fee"])*10000)
    diff=b["base_vol"]-a["base_vol"]
    if abs(diff)<1e-12:
        return "费用与波动相同，按代码排序"
    return "同费率，年化波动高 %.4f 个百分点%s"%(diff*100,"，差异很小" if diff<.0005 else "")


def peer_case(code,case,selected):
    rows=case["rows"]
    own=rows[code]
    m=own["metrics"]
    summary=f'{escape(own["name"])} · {code}'
    body=[]
    for k,r in sorted(rows.items(),key=lambda item:(item[0]!=code,item[1]["extra"],item[1]["fee"] or 1,item[1]["base_vol"] or 1)):
        stat=r["metrics"]
        label="本次入选" if selected else "当前研究"
        decision=label if code==k else verdict(code,k,rows) if selected else "主动风格参照，未进入核心排序"
        years="—" if code==k or not stat["windows"] else f'{stat["wins"]} / {stat["windows"]}'
        team=r.get("team_window")
        team_note=f'{team["start"]} 至 {team["end"]} 相差 {pp(team["difference"])}' if team else "—" if code==k else "同窗不足或资料不全"
        body.append([source_link(r["profile_url"],r["name"])+" "+escape(k),pct(r["fee"]),pct(stat["cumulative_return"]),
                     pct(stat["annualized_return"]),pct(stat["max_drawdown"]),f'{stat["annualized_volatility"]:.4%}',
                     years,team_note,escape(decision),escape(r["status"])])
    html=f'<details class="peer-case" id="peer-{code}"><summary>{summary} · 同组 {len(rows)} 只</summary>'
    html+=f'<p>{m["start_date"]} 至 {m["end_date"]}，共同观察 {m["observations"]} 期。'
    peers=[(k,r) for k,r in rows.items() if k!=code and not r["selected"]]
    native=[(k,r) for k,r in peers if not r["extra"] and r["fee"] is not None]
    if selected and native:
        alt,r=min(native,key=lambda x:(x[1]["fee"],x[1]["base_vol"],x[0]))
        html+=f'首个未入选同组对手为 {alt}。对方{verdict(code,alt,rows)}。'
    elif selected:
        html+="原策略池内该目标只有一只，新增对照只检验选择是否有说服力，不能据此断言原选择最优。"
    if selected and "暂停申购" in own["status"]:
        html+="原目标暂停申购，本期相应资金留现金。"
    if peers:
        k,r=max(peers,key=lambda x:x[1]["metrics"]["cumulative_return"])
        gap=m["cumulative_return"]-r["metrics"]["cumulative_return"]
        html+=f'对比其他未入选产品中累计收益最高的 {k}，本基金累计收益相差 {pp(gap)}，最大回撤幅度相差 {pp(m["max_drawdown"]-r["metrics"]["max_drawdown"])}。'
        if r["metrics"]["windows"]:
            wins=r["metrics"]["wins"]
            total=r["metrics"]["windows"]
            html+=f'在 {total} 个滚动窗口中，本基金有 {wins} 个胜出。'
            if selected and wins*2<total:
                html+="历史收益的持续性不支持本基金占优。"
                if not r["extra"] and r["fee"]==own["fee"]:
                    html+="如更看重收益且愿意承担更大波动，可优先复核 "+k+"。"
        if r["fee"] is not None and own["fee"] is not None and r["fee"]<own["fee"]:
            html+=f'该对照年费率还低 {pp(own["fee"]-r["fee"])}，值得补核渠道与风险后再审原选择。'
            if selected and gap<0:
                html+="原候选同时落后于该对照的费率与区间表现，应重新核实赎回到账、额度和持仓风险，再确定人选。"
    html+='</p>'
    if selected and peers:
        html+='<div class="peer-wins"><strong>同一段时间内，哪只表现更好？</strong>'
        for k,r in peers:
            stats=r["metrics"]
            if stats["windows"]:
                ratio=stats["wins"]/stats["windows"]
                html+=(f'<div class="timing-bar">对比 {k}<i><em style="width:{ratio:.2%}"></em></i>'
                       f'<b>{stats["wins"]} / {stats["windows"]}</b></div>')
        html+='<p class="small">蓝色比例越长，本基金在滚动窗口里跑赢这一对手的次数越多。历史比例不能预测下一期。</p></div>'
    html+=table(["产品 · 点击核对","年费率","区间收益","年化收益","最大回撤","年化波动","本基金胜出窗口","现团队同窗累计收益差","取舍依据","平台申购状态"],body)
    return html+f'<p><a href="#career-{code}">看 {code} 经理在其他基金的表现 →</a></p></details>'


def career_section(evidence):
    info=evidence["presentation"].get("careers")
    if not info:
        return ""
    scope=evidence["facts"]["career.scope"]
    weights=evidence["facts"]["portfolio.weights"]
    main="".join(peer_case(c,info["cases"][c],True) for c in weights if c in info["cases"])
    active="".join(peer_case(c,r,False) for c,r in info["cases"].items() if c not in weights)
    return f"""<section class="section" id="peers"><h2>为什么挑这只，同类还有谁？</h2>
    <p class="intro">先看入选理由，再看更便宜、涨得更多或回撤更小的对手。</p>
    <p>战略候选按管理、托管和销售服务费率之和从低到高排列，同费率优先样本波动较低者。年费率近似每年持续成本，已反映在净值中，未计渠道申赎费。联接基金还要核对投资目标基金部分的费用减免。差距很小时，渠道、跟踪质量和实际费率可能改变选择。</p>
    <p class="small">比较使用同组共同日期，扩展组可能短于战略样本。每隔21个共同观察日回看252期，胜出窗口为本基金累计收益严格高于对手的次数，窗口相互重叠。现团队同窗从双方当前团队均在任时起算，至少63个观测。差值均按本基金减对手。同组可能包含同基金不同份额。</p>
    {main}<details><summary>主动基金的历史对照 · 不计入本次战略持仓</summary>
    <p>同为成长或消费主题也可能有不同风格，需结合行业集中度、换人时间和风险判断。</p>{active}</details></section>
    <section class="section" id="career"><h2>这位经理还管过什么基金？</h2>
    <p class="intro">截至 {escape(info["as_of"])}，覆盖 {scope["funds"]} 只研究产品的 {scope["people"]} 位经理，共 {scope["rows"]:,} 条份额任职记录，其中 {scope["completed"]:,} 条已结束。</p>
    <p>可输入经理姓名、基金代码或基金简称。选中基金时先看任职信息，再看其他代码。蓝色样本卡按产品类型与任职长度选取，未按收益挑选。</p>
    <div class="career-filters"><label>查经理或基金<input id="career-query" type="search" placeholder="例如 张坤、110020、南方"></label>
    <label>经理<select id="career-person"></select></label>
    <label>任职范围<select id="career-mode"><option value="all">全部任职</option><option value="past">已卸任</option><option value="now">仍在管</option><option value="audit">有净值复算</option></select></label></div>
    <div id="career-content" aria-live="polite"></div>
    <details><summary>任职回报如何读，哪些情况不能比较？</summary>
    <p>天天基金经理档案按任职区间和份额披露。共管业绩属于产品团队，同一产品的多种份额及多段任期可能重复出现。不能把不同市场、不同起点、不同期限的累计收益直接排名。指数经理侧重复制质量和成本，主动经理还需观察跨产品回撤与风格，货币基金要核实流动性。</p>
    <p>已结束且满一年的任期按披露累计收益和实际天数复合年化。仍在管的任期如未获确切净值截止日，不推算年化。近一年及同类排名是平台快照，可能覆盖经理上任前的时期，短任期不展示。复算卡从任职内首个有效净值开始，计入已核实分红与拆分。平台起算基准可能不同，两种口径分列。缺失不作零收益处理。</p></details></section>"""
