"""Investor-facing market entry, product selection and risk explanations."""

from .html_evidence import escape, percentage as pct, source_link, table, managers_note


def money(amount):
    return f"¥{amount:,.0f}"


def investor_sections(evidence):
    facts = evidence["facts"]
    if "investor.risk" not in facts:
        return "", "", ""
    request, p = evidence["request"], evidence["presentation"]
    risk, entry = facts["investor.risk"], facts["investor.market_entry"]
    rows, scenario = facts["investor.sector_etfs"], facts["investor.industry_scenario"]
    chosen = next((r for r in rows if scenario and r["code"] == scenario["code"]),None)
    strategic = p["paths"]["strategy"]["metrics"]
    temporary = p["paths"]["temporary"]["metrics"]
    venue = request.get("exchange_etf_access")
    personal = "有场内ETF权限" if venue is True else "仅考虑场外渠道" if venue is False else "场内交易权限待确认"
    action = (f'行业替代方案优先研究{escape(chosen["name"])}（{chosen["code"]}），从境内宽基转出{money(scenario["amount"])}，'
              f'占总资金{pct(scenario["weight"])}。' if chosen else '本次保留核心配置，行业新增金额为零。')
    reserve = request["capital"]*request["liquidity_reserve_ratio"]
    paused = facts["portfolio.execution_conditions"]["affected_target_weight"]*request["capital"]
    summary = (f'<section id="verdict" class="section investor-intro"><h2>先看这笔钱怎么安排</h2><p class="intro">{action}</p>'
               f'<div class="investor-grid"><article><h3>先留多少可用资金</h3><p>按输入预留{money(reserve)}应急资金。'
               f'另有{money(paused)}战略目标受申购条件影响，暂留客户现金。应急资金需核实到账时间。</p></article>'
               f'<article><h3>这段历史可能有多难熬</h3><p>按初始本金折算，核心组合历史最大回撤{pct(risk["drawdown"])}，'
               f'约{money(risk["drawdown_cny"])}。输入的复核线为{pct(risk["threshold"])}，对应{money(risk["threshold_cny"])}。'
               f'{"样本已超线，先重新评估风险承受力。" if risk["threshold_breached"] else "样本内未超线，未来仍可能突破。"}</p></article>'
               f'<article><h3>行业资金从哪里来</h3><p>{personal}。行业上限{pct(request.get("sector_budget_ratio"))}，'
               '只从境内股票份额调入，保留债券、海外和应急资金预算。</p></article></div>')
    if "client.topups" in facts:
        summary = (f'<section id="verdict" class="section investor-intro"><h2>完整战略组合的历史对照</h2>'
                   f'<p>{action} 以下从零建仓的假设情景均未计入已有持仓。个人预算见<a href="#account">配置清单</a>。</p>')
    def performance(label, m):
        return [label, pct(m.get("annualized_return")),pct(m["cumulative_return"]),pct(m["max_drawdown"])]
    paths = [performance("核心战略",strategic),performance("申购受限部分留现金",temporary)]
    if chosen:
        paths.append(performance("用行业ETF替换部分宽基",scenario["metrics"]))
        if scenario.get("with_restricted_cash"):
            paths.append(performance("行业替代，同时将受限资金留现金",scenario["with_restricted_cash"]["metrics"]))
    summary += table(["同一历史窗口下的安排","年化收益率","区间收益率","最大回撤"],paths)
    summary += (f'<p class="small">{strategic["start_date"]} 至 {strategic["end_date"]}。区间收益记录整段共赚亏多少，'
                '年化收益按实际日历天数折成每年复合增长率，即（期末指数÷期初指数）的（365÷相隔天数）次方减一。'
                '各行按期初权重持有，不计渠道交易成本。行业替代行保留战略海外敞口，联合情景将受限资金按零息现金处理。'
                f'样本中最差的连续21期为{risk["window_start"]}至{risk["window_end"]}，跌{pct(risk["worst21_loss"])}，'
                f'按本金规模折算约{money(risk["worst21_cny"])}。这些金额用于理解风险尺度。</p></section>')
    if not entry.get("shanghai"):
        return summary, '<section id="entry" class="section"><h2>市场与买入位置</h2><p>该快照缺少已封存的上证综指和场内ETF资料，补齐前保留行业研究待办。</p></section>', ""
    market = entry["shanghai"]
    position_chart = f'<div class="position-scale" role="img" aria-label="收盘价历史分位{pct(market["percentile"])}"><i style="left:{market["percentile"]*100:.2f}%"></i></div>'
    pricing = (f'<section id="entry" class="section"><h2>现在的大盘，处在什么位置？</h2>'
               f'<p class="intro">上证综指在{market["end"]}收于{market["close"]:,.2f}点，处于自身近252个收盘价的{escape(market["price_zone"])}。</p>'
               f'{position_chart}<p>从{market["start"]}起，收盘区间为{market["low"]:,.2f}至{market["high"]:,.2f}点，'
               f'只有{pct(market["percentile"])}的收盘价低于或等于这一天，距窗口高点{pct(market["from_high"])}，'
               f'相对60期均线偏离{pct(market["ma60_gap"])}。分位描述已经发生的价格，高低点只有事后才能确认。'
               '上海股票的市场位置也不能直接套用到海外股票或黄金。</p>'
               '<p>风控规则同时看大盘与产品。近252期分位进入最高一成且高于60期均线至少5%，或单独高出均线至少10%，'
               '暂停新增行业配置。产品分位达到或超过80%且未触发暂停时，试算额度减半。这些阈值属于研究规则，尚待样本外验证。 '
               +source_link(entry["shanghai_url"],"核对上证综指历史行情")+'</p></section>')
    section = '<section id="industry-etfs" class="section"><h2>行业方向与具体ETF怎么选</h2>'
    section += (f'<p class="intro">{action}</p><p>先看同花顺行业是否站上126期均线且63期跑赢沪深300，再核对基金合同标的。'
                f'此处有{len(rows)}只场内ETF。信号与收盘折溢价截至{entry["signal_date"]}，产品资料采集于{entry["retrieved"]}。'
                '同标的入围产品先比较管理加托管费、再比较跟踪的稳定程度、成交额及折溢价。二级市场佣金与实时买卖价差另核。</p>')
    short = []
    for r in rows:
        status = ("优先复核" if r==chosen else "通过产品筛查" if not r["reasons"] else r["reasons"][0])
        short.append([f'<a href="#etf-{r["code"]}">{escape(r["name"])} {r["code"]}</a>',
                      escape(r["mandate"]),str(r["rank"] or "—"),pct(r["metrics"]["annualized_return"]),
                      pct(r["metrics"]["cumulative_return"]),pct(r["metrics"]["max_drawdown"]),escape(status)])
    section += table(["场内基金","合同跟踪标的","对应行业最好名次","年化收益率","区间收益率","最大回撤","本轮判断"],short)
    if chosen:
        section += (f'<aside class="callout"><strong>{chosen["code"]} 的额度怎样算出</strong><p>输入行业上限{pct(scenario["budget"])}，'
                    f'{"高位规则使试算额度减半。" if scenario["high_zone_halved"] else "产品未触发高位减半。"}'
                    f'行业单品历史最大回撤{pct(chosen["metrics"]["max_drawdown"])}，输入的行业亏损预算为{pct(scenario["loss_limit"])}。'
                    f'按最终权重{pct(scenario["weight"])}乘这个跌幅，其他资产不动时，对本金的影响约{pct(scenario["sector_drawdown_impact"])}。'
                    f'再用全组合共同日期复算，替代后最大回撤{pct(scenario["risk"]["drawdown"])}。替代份额只在另行确认后采用。</p></aside>')
        peers = [r for r in rows if r["index"] == chosen["index"] and r["code"] != chosen["code"]]
        for peer in peers:
            why = "；".join(peer["reasons"]) or "通过产品门槛，成本与跟踪质量再比较"
            section += (f'<p><strong>与同标的{escape(peer["name"])}相比。</strong>'
                        f'两者的管理加托管费分别为{pct(chosen["fee"])}、{pct(peer["fee"])}，'
                        f'近126期日收益差的年化波动分别为{pct(chosen["tracking"]["active_volatility"])}、'
                        f'{pct(peer["tracking"]["active_volatility"] if peer["tracking"] else None)}。'
                        f'{peer["code"]}本轮结果为“{escape(why)}”。</p>')
    elif scenario:
        section += '<p><strong>暂缓原因。</strong>'+escape("。".join(scenario["reasons"]))+'。</p>'
    for r in rows:
        v, tr, timing = r["valuation"],r["tracking"],r["trend"]
        outcomes = "。".join(r["reasons"]) if r["reasons"] else "通过本轮观察门槛；交易前重新核对实时折溢价和买卖价差"
        section += (f'<details id="etf-{r["code"]}"><summary>{escape(r["name"])} {r["code"]} · 产品依据与复核条件</summary><div>'
                    f'<p><strong>方向。</strong>{escape("、".join(r["sectors"]))}对应标的{escape(r["mandate"])}。'
                    f'{"标的还包括其他子行业，不能照搬单一细分信号。" if r["mapping"]=="broader_proxy" else "两个分类均覆盖该行业，成分和权重可能有差异。"}'
                    f'所列行业中排名最高者的63期相对收益差为{pct(r["rs63"])}。</p>')
        if timing:
            section += f'<p><strong>追高检查。</strong>基金总回报指数近252期分位{pct(timing["percentile"])}，距高点{pct(timing["from_high"])}，相对60期均线{pct(timing["ma60_gap"])}。</p>'
            if "ma60" in timing:
                section += (f'<p class="small">复权净值指数收于{timing["close"]:.4f}，60期均值{timing["ma60"]:.4f}。'
                            f'{timing["observations"]}个观察日中有{timing["count_at_or_below"]}日低于或等于期末。基金拆分和分红已计入。</p>')
        if v:
            pe = "未披露" if v["pe"] is None else escape(v["pe"])+"倍"
            pb = "未披露" if v["pb"] is None else escape(v["pb"])+"倍"
            section += (f'<p><strong>估值与价格。</strong>{v["date"]}的标的指数滚动市盈率{pe}，'
                        f'市净率{pb}，股息率{pct(v["dividend_yield"])}。'
                        f'另有{v["pe_samples"]}个同口径日度市盈率观测。'
                        +('样本不足一年，长期估值分位未知。' if v["pe_percentile"] is None else f'历史估值分位为{pct(v["pe_percentile"])}。')
                        +'行业盈利周期、资本结构不同，市盈率较小也可能反映市场对未来盈利的担忧。 '+source_link(v["url"],"中证指数估值月报")+'</p>')
            broad = facts.get("market.csi300_official_monthly_valuation",{})
            if broad.get("as_of_date")==v["date"] and v["pb"] is not None:
                section += (f'<p>同月沪深300的滚动市盈率{broad["pe_ttm"]:.2f}倍、市净率{broad["pb"]:.2f}倍、'
                            f'股息率{pct(broad["dividend_yield"])}。'
                            +('银行市净率需结合净资产收益率和潜在信用损失阅读；低于账面净值也可能有基本面原因。'
                              if r["index"]=="399986" else '这是风格参照，跨行业倍数差异不能直接证明折价或高估。')
                            +' 同标的ETF买的是同一篮子，投资者实际支付的溢价、费率与跟踪偏离仍有差别。 '
                            +source_link(broad["source_url"],"沪深300同月月报")+'</p>')
        else:
            section += '<p>本次缺少经核对的标的指数估值。</p>'
        liq = money(r["amount20"]) if r["amount20"] is not None else "未取得"
        q = r.get("premium_inputs",{})
        if q.get("exchange_close") and q.get("unit_nav"):
            section += (f'<p><strong>折溢价复算。</strong>{q["close_date"]}每份成交收盘价{q["exchange_close"]:.4f}元，'
                        f'同日单位净值{q["unit_nav"]:.4f}元。收盘价÷单位净值−1等于{pct(r["premium"])}。 '
                        +source_link(q["nav_url"],"单位净值原始记录")+'</p>')
        section += (f'<p><strong>持有与交易成本。</strong>年管理费加托管费{pct(r["fee"])}，净资产规模{escape(r["aum"]) }。'
                    f'{escape(r["quote_date"])}收盘相对同日单位净值{pct(r["premium"])}（正为溢价），近20日成交额中位数{liq}。'
                    '一日收盘折溢价可能与下一笔成交不同。</p>')
        if tr:
            section += (f'<p><strong>是否跟得稳。</strong>{tr["start"]} 至 {tr["end"]}，126期基金总回报与标的价格指数的'
                        f'日收益差年化波动为{pct(tr["active_volatility"])}，区间累计收益差为{pct(tr["return_difference"])}。'
                        '价格指数不含股息，此项衡量近似偏离，基金合同口径另核。 '
                        +source_link("https://www.csindex.com.cn/#/indices/family/detail?indexCode="+r["index"],"标的指数资料")+'</p>')
        if r.get("feeders"):
            section += '<p><strong>只有场外账户时。</strong>已核实的联接份额为'+'、'.join(
                source_link(f["url"],f["name"]+" "+f["code"]) for f in r["feeders"])+ '。这些份额有各自的费用、申赎安排和净值路径，需要另作比较。</p>'
        section += ('<p><strong>管理团队。</strong>'+managers_note(r["manager"])+' 指数产品重点看跟踪与执行，共管期间的业绩归于团队。</p>'
                    '<p><strong>决定。</strong>'+escape(outcomes)+'。 '+source_link(r["source_url"],"基金档案")+' · '
                    +source_link(r["quote_url"],"场内行情")+' · '+source_link("https://fundf10.eastmoney.com/jjjl_"+r["code"]+".html","任职来源")+'</p></div></details>')
    if entry.get("unmapped_signals"):
        section += '<p class="note">通过趋势筛查、但本产品池尚无已核实对应ETF的行业包括'+escape("、".join(entry["unmapped_signals"]))+'。</p>'
    section += ('<h3>下一次什么时候重新决定</h3><p>下一个收盘后重算相对强弱、价格位置与折溢价。行业跌回126期均线以下、'
                '63期不再跑赢基准或产品折溢价绝对值超过0.5%时，暂停新增并复核。组合历史回撤超过客户复核线时，'
                '先重估风险承受力。经理更换、合同标的变动或跟踪持续恶化也需复核；实时买卖价差、佣金和限价应在交易渠道确认。'
                '这些观察条件由研究者提出，客户的金额、行业上限和复核线列在首页。</p></section>')
    return summary, pricing, section
