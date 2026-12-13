"""Explain observable entry conditions and separate strategy from implementation."""
from .html_evidence import escape, percentage as pct, pp, source_link, table

NOTES = {
    "银行":"看市净率时，还要检查资产质量、净息差与拨备。低市净率可能反映市场对坏账的担忧。",
    "保险":"低市净率要结合投资收益、负债成本与偿付能力。证券保险 ETF 还受券商走势影响。",
    "白酒":"净利润下降会推高市盈率。复核渠道库存、批发价与回款，酒类 ETF 还包含其他酒种。",
    "黑色家电":"电视等整机的销售与面板成本都会影响利润。家电 ETF 可能更受白电龙头影响。",
    "小家电":"结合出口订单和毛利率看增长。与黑色家电共用的家电 ETF 不能重复计算仓位。",
    "饮料制造":"财务参考组包含乳品。先核查销量与促销费用，食品饮料 ETF 可能同时重仓白酒。",
    "食品加工制造":"跟踪原料成本与终端销量。财务参考组覆盖食品加工和休闲食品，不代表饮料股。",
    "公路铁路运输":"结合客货运量、收费期限和现金流。运输指数还可能含航空、航运等不同周期资产。",
    "旅游及酒店":"假日行情需用入住率、平均房价和客流验证。参考组还含餐饮，旅游 ETF 也可覆盖交通。",
    "养殖业":"亏损公司不进入正市盈率样本。需另查养殖成本与猪价差，畜牧指数还含饲料、兽药。",
    "影视院线":"少数盈利公司的估值容易失真。结合票房、上座率和片单，传媒类 ETF 的业务范围更宽。"
}


def num(v, suffix=""):
    return "未取得" if v is None else f"{v:,.2f}"+suffix


def industry_card(r, market):
    name = escape(r["name"])
    value = "市净率" if r["measure"]=="PB" else "滚动市盈率"
    ready = r["ready"]
    product = r["vehicle_wait"] or "通过产品初筛的代码有 "+"、".join(r["products"])+"。仍需复核最新价差、折溢价、场内权限和预算"
    if r["percentile"] is None:
        pricing = "样本不足，无法确认便宜程度"
    else:
        pricing = "历史分位 "+pct(r["percentile"])
    cash = "可试算" if ready else "暂不新增"
    reasons = "".join("<li>"+escape(s)+"</li>" for s in r["wait"])
    if not reasons:
        reasons="<li>维持当前行业条件，等待大盘和产品核验。</li>" if not ready else "<li>保持全部条件，再做仓位和最大亏损试算。</li>"
    note = NOTES.get(r["name"],"核实成分与目标行业的对应关系。")
    votes = f'{r["votes"]}/3'
    label = escape(r["label"])
    status = "大盘条件已齐" if not market["wait"] else "同时满足上方大盘条件"
    return f"""<details class="timing-case" id="timing-{r['id']}">
    <summary><span><b>{r['rank']:02d}　{name}</b><small>{cash} · {label}</small></span>
    <span>63日涨跌 <b>{pct(r['gain'])}</b><small>相对沪深300 {pp(r['excess'])}</small></span>
    <span>{value} {num(r['multiple'],' 倍')}<small>{pricing}</small></span>
    <span>净利同比 {pct(r['growth'])}<small>量价和资金确认 {votes}　展开 ↓</small></span></summary>
    <div class="timing-body"><h3>{name}现在值得买吗？</h3>
    <p><b>{cash}。</b>近63日{"自身仍在下跌，跑赢大盘只说明跌幅较小" if r['gain']<0 else "表现跑赢大盘，仍要看上涨能否得到盈利支持"}。{note}</p>
    <div class="timing-pair"><div><h4>价格与交易热度</h4>
    <p>行业收盘 {num(r['close'])} 点，20日线 {num(r['ma20'])} 点，偏离 {pct(r['gap'])}。14日相对强弱指标 {num(r['rsi'])}，20日年化波动 {pct(r['vol'])}。</p>
    <p>近5日平均成交额是此前20日的 {num(r['ratio'],' 倍')}。涨跌股票中 {pct(r['advancing'])} 上涨，净流入 {num(r['flow'],' 亿元')}。</p></div>
    <div><h4>盈利与估值</h4><p>{escape('、'.join(r['peers'])) or '暂无匹配参考组'}共 {r['companies']} 家。归母净利同比中位数 {pct(r['growth'])}（{r['growth_n']} 家），增长占比 {pct(r['improving'])}，盈利占比 {pct(r['profitable'])}，加权净资产收益率中位数 {pct(r['roe'])}。</p>
    <p>{value}取 {r['valid']} 家正值中位数，和 {r['quarters']} 个有效季末相比，{pricing}。</p></div></div>
    <div class="timing-next"><b>何时可以重新考虑</b> · {status}<ul>{reasons}</ul>{escape(product)}。
    <a href="#sector-{r['id']}">查看{name}基金与跟踪标的 →</a></div></div></details>"""


def timing_section(facts):
    data=facts.get("market.timing")
    if not data:
        return ""
    m=data["market"]
    rows=data["industries"]
    count=sum(r["ready"] for r in rows)
    signal=f"{count} 个方向可进入额度试算" if count else "本期暂不新增行业仓位"
    waiting="。".join(m["wait"]) or "市场条件已满足，仍需通过行业、产品与风险预算检查"
    bars="".join(f'<div class="timing-bar">{n}日线上方 <i><em style="width:{k/m["total"]:.2%}"></em></i> <b>{k} / {m["total"]}</b></div>'
                 for n,k in [(20,m["above20"]),(126,m["above126"])])
    details="".join(industry_card(r,m) for r in rows)
    peers=table(["同花顺信号","东方财富财务参考组","公司数","当日正估值样本","有效历史季末"],
                [[escape(r["name"]),escape("、".join(r["peers"]) or "未匹配"),str(r["companies"]),
                  str(r["valid"]),str(r["quarters"])] for r in rows])
    return f"""<section class="section" id="timing"><h2>现在值得买入哪些行业？</h2>
    <p class="intro">{m["end"]} 收盘 · {len(rows)} 个入围行业，{signal}。</p>
    <div class="timing-pair"><div><h3>市场位置</h3><p>上证综指 {m["sh"]:,.2f} 点，近252日价格分位 {pct(m["sh_rank"])}。沪深300 收于 {m["csi"]:,.2f} 点。价格处于低位也可能继续下跌。</p>
    <p>估值库 {m["universe"]:,} 家中 {m["pe_count"]:,} 家有正滚动市盈率，中位数 {m["pe"]:.2f} 倍，相对之前 {m["quarters"]} 个季末的分位为 {pct(m["pe_rank"])}。</p></div>
    <div><h3>上涨覆盖面</h3>{bars}<p>20日线反映近期修复，126日线帮助判断中期趋势。横条越长，站上均线的行业越多。</p></div></div>
    <aside class="timing-next" id="market-gate"><b>所有行业共用的买入前提</b><p>{waiting}。均线随行情更新，次日按新收盘重新算。</p></aside>
    <h3>逐个行业看还差什么</h3><p>按相对强弱排名。展开任一行，查看尚未满足的条件和对应基金。条件需同时满足，排名靠前不代表明天上涨。</p>
    {details}
    <details class="timing-method" id="peer-coverage"><summary>盈利和估值参考了哪些公司群体？</summary>
    <p>两家数据商对行业的划分不同。下表列出相近的财务参考组，避免把它们的中位数当成行业指数的精确估值。</p>{peers}</details>
    <details class="timing-method"><summary>筛选规则、口径与数据来源</summary>
    <p>每个交易日收盘后重算。上证和沪深300均须高于60日线，上证未触发追高规则。至少50%的行业站上20日线，30%站上126日线。全市场正市盈率历史分位不高于75%。行情跨过3个自然日需更新。</p>
    <p>行业维持126日线之上且63日跑赢沪深300、自身涨幅为正。连续两天在20日线上，当日高出不超过5%。14日上涨点数占总涨跌点数比例（简式 RSI）不超过70，近20日收益样本标准差乘√252不超过40%。跌回126日线或相对优势消失则移出观察。</p>
    <p>近5日均额不少于此前20日、上涨家数占涨跌家数至少一半、单日净流入为正，满足其中两项。{escape(data["flow_at"][:10])} 获取同花顺快照，涨幅和成交额均能与日线核对才引用。净流入是平台估算，不能当作基金申购。</p>
    <p>财务取 {data["period"]} 已公告累计值。净利增长样本至少3家且覆盖70%，中位数非负，增长与盈利占比各不低于50%。报告期末距行情日不超过155天。银行保险看市净率 PB，其余看滚动市盈率 PE。只比较正值，至少3家且覆盖一半。用小于等于本次数值的有效季末占比衡量贵贱，至少8期，超过75%暂停。</p>
    <p>行业信号来自同花顺。盈利与估值使用东方财富相近行业的公司样本，按当前分组回看，可能存在幸存者偏差，不能当成指数自身估值或回测。宏观数据只作背景。全部规则为待检验的研究假设，满足条件后仍需核对标的、交易成本与账户风险预算。此页不自动下单。</p>
    <p>{source_link("https://q.10jqka.com.cn/thshy/","行业行情")} · {source_link("https://data.eastmoney.com/bbsj/","公司财报")} · {source_link("https://data.eastmoney.com/gzfx/","估值数据")}</p></details></section>"""
