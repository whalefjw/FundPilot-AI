"""Offline account review with source and calculation details."""

from html import escape

from .ledger_page import LABELS, money, table


def pct(value):
    if value is None:
        return "暂不可算"
    return f"{value:+.4%}" if 0 < abs(value) < 0.00005 else f"{value:+.2%}"


def row_status(item):
    return "。".join(escape(x) for x in item["gaps"])


def page(data):
    actual, plan, bench = data["actual"], data["plan"], data["benchmark"]
    a, b = actual["start"], actual["end"]
    cards = []
    scale = max((abs(item.get("rate") or 0) for item in (actual, plan, bench)), default=0) or 1
    for title, item in (("账本账户", actual), ("原计划首笔情景", plan), (bench["name"], bench)):
        value = item.get("rate")
        css = (
            "gain"
            if value is not None and value > 0
            else "loss" if value is not None and value < 0 else "flat"
        )
        width = abs(value) * 48 / scale if value is not None else 0
        cards.append(
            f'<div><dt>{title}</dt><dd class="{css}">{pct(value)}</dd>'
            f'<div class="track" aria-hidden="true"><i class="{css}" style="width:{width}%"></i></div></div>'
        )
    headline = (
        f'期末资产 {money(b["equity"])} 元，扣除外部资金净流动后，本期投资盈亏 {money(actual["pnl"])} 元。'
        if actual["pnl"] is not None
        else "当前数据不足以计算整个账户的区间盈亏。"
    )
    if actual["gaps"]:
        headline += row_status(actual) + "。"
    warning = row_status(plan)
    plan_contribution = []
    comparison = ""
    if plan.get("id"):
        comparison = (
            f'<p>计划 {escape(plan["id"])}　策略 {escape(plan["strategy"])}。'
            f'假定在 {escape(plan["assumed_day"])} 以当日价格成交首笔。</p>'
        )
    if actual.get("rate") is not None and plan.get("rate") is not None:
        difference = actual["rate"] - plan["rate"]
        comparison += f"<p>账本账户与首笔情景的区间收益率相差 {difference*100:+.2f} 个百分点（账本减情景）。</p>"
    plan_lines = [
        (
            row["code"],
            money(row["first"]),
            money(row["actual"]),
            money(row["actual"] - row["first"]),
            money(row["other"]),
            "、".join(row["dates"]) or "—",
        )
        for row in plan.get("execution", [])
    ]
    trade_lines = [
        (
            r["day"],
            LABELS.get(r["kind"], r["kind"]),
            r.get("code", "—"),
            r["record_id"],
            money(r.get("cash", r["movement"])),
            r["reason"],
            r["difference"] or "—",
        )
        for r in data["events"]
    ]
    attribution = []
    for row in data["contribution"]:
        k = row["code"]
        start_source = a["funds"].get(k, {}).get("source", "—")
        end_source = b["funds"].get(k, {}).get("source", "—")
        attribution.append(
            (
                k,
                money(row["start"]),
                money(row["end"]),
                money(row["trade_cash"]),
                money(row["pnl"]),
                money(row["realized"]),
                start_source,
                end_source,
            )
        )
        if "plan_pnl" in row:
            delta = None if row["pnl"] is None else row["pnl"] - row["plan_pnl"]
            plan_contribution.append((k, money(row["pnl"]), money(row["plan_pnl"]), money(delta)))
    actions = [
        (row["code"], action["date"], "份额折算" if "new_units_per_old_unit" in action else "分红")
        for row in data["contribution"]
        for action in row["actions"]
    ]
    quality = "课程示例 · 假设交易配真实历史净值" if data["demo"] else "私人复盘 · 使用已登记交易"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>FundPilot 投资复盘</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2f6f7;color:#18374e;font:16px/1.65 "Microsoft YaHei UI",sans-serif}}
main{{max-width:1140px;margin:auto;padding:clamp(16px,4vw,54px)}}h1,h2,h3,p{{margin:0 0 12px}}p{{overflow-wrap:anywhere}}
header{{background:#103350;color:white;padding:clamp(19px,4vw,42px);border-radius:14px}}
header p{{color:#d2e5ee}}nav{{display:flex;gap:7px 22px;flex-wrap:wrap;margin:24px 0}}a{{color:#006557}}
section{{padding:24px 0;border-top:1px solid #cbdde3}}dl{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:18px 0 0}}
dt{{font-size:14px;color:#bdd9e3}}dd{{margin:3px 0;font-size:clamp(20px,3vw,30px);font-weight:700}}
.gain{{color:#93e5cb;background-color:transparent}}.loss{{color:#ffc294}}.flat{{color:#d1e1ec}}
.track{{height:7px;border-radius:4px;background:#305574;overflow:hidden}}.track{{position:relative}}.track i{{height:100%;position:absolute;left:50%;display:block;background:currentColor}}.track i.loss{{left:auto;right:50%}}.track::after{{position:absolute;content:"";width:1px;height:100%;left:50%;background:#b7ccd8}}
.note{{border-left:4px solid #aa762b;background:#fff4e6;padding:12px 15px}}.table-wrap{{overflow:auto}}
table{{border-collapse:collapse;width:100%;background:white;font-variant-numeric:tabular-nums}}
td,th{{padding:9px 12px;border-bottom:1px solid #dbe8ec;text-align:left;vertical-align:top;white-space:nowrap}}th{{background:#e1eef1}}
td:last-child{{white-space:normal;min-width:7rem;overflow-wrap:anywhere}}summary{{cursor:pointer;color:#006557}}details{{margin-top:15px}}
@media(max-width:620px){{dl{{grid-template-columns:1fr}}td,th{{font-size:14px}}}}
</style></head><body><main>
<header><h1>这段投资发生了什么？</h1><p>{quality}　{data['start']} 至 {data['end']}</p>
<p>{headline}</p><dl>{''.join(cards)}</dl></header>
<nav aria-label="复盘目录"><a href="#account">账户盈亏</a><a href="#plan">执行差异</a><a href="#funds">逐只归因</a><a href="#trades">实际流水</a></nav>
<section id="account"><h2>账户的钱去了哪里</h2>
{table(["时间","现金（元）","待到账（元）","总资产（元）"],
       [(a["day"],money(a["cash"]),money(a["pending"]),money(a["equity"])),
        (b["day"],money(b["cash"]),money(b["pending"]),money(b["equity"]))],"暂无数据。")}
<p>本期入金 {money(data['deposits'])} 元，出金 {money(data['withdrawals'])} 元。投资盈亏与这些外部资金往来分开计算。已知交易费用 {money(data['trade_fees'])} 元，另扣独立费用 {money(data['separate_fees'])} 元。另有 {data['missing_fees']} 笔的交易费用待核对。</p>
</section>
<section id="plan"><h2>原计划与实际执行</h2>
{comparison}<p>首笔情景保留期初持仓，沿用相同的入金和出金。假设首笔全部成交，费用为零。后续批次和需要人工判断的卖出条件留待复核。</p>
{f'<p class="note">{warning}</p>' if warning else ''}
{table(["代码","计划首笔（元）","已关联首笔（元）","金额差（元）","关联但未标首笔（元）","首笔实际日期"],
       plan_lines,"选择原始计划后才有逐只比较。未关联交易仍计入实际账户。")}
{('<details><summary>查看逐只基金的盈亏差额</summary>'+table(
   ["代码","账本贡献（元）","首笔情景贡献（元）","账本减情景（元）"],plan_contribution,"暂无数据。")+
   '<p>差额同时包含持仓、成交金额、成交日期和费用的影响。单独费用仍在账户层计算。</p></details>') if plan_contribution else ''}
</section>
<section id="funds"><h2>逐只基金看收益来源</h2>
<p>基金贡献按期末市值减期初市值，再加费后卖出和分红、扣含费买入。单独扣费在账户层减去。账本卖出盈亏按买入成本计算，可能包含期初前累积的涨跌。</p>
{table(["代码","期初（元）","期末（元）","期间净回款（元）","本期盈亏贡献（元）","卖出实现盈亏（元）","期初来源","期末来源"],
       attribution,"暂无相关基金。")}
<details><summary>检查分红与份额折算</summary>
{table(["基金","披露日期","类型"],actions,"当前快照未列出区间内公司行动，仍需按回单核对。")}</details>
</section>
<section id="trades"><h2>核对交易、回款与理由</h2>
{table(["日期","事项","基金","原记录","金额（元）","记录理由","执行备注"],trade_lines,"此区间无交易记录。")}
</section>
<section><h2>收益口径与来源</h2><p>期初取当日收盘账面，期间含期初次日至期末。基金按当日单位净值或同日对账单估值，现金与待到账已确认款均计入资产。区间收益使用修正迪茨法按日期给外部资金流加权。沪深300使用期初和期末的价格指数，未含分红，反映境内大盘，和多资产账户风险结构有差异。</p>
<p>交易和分红按账本中的实际记录计算。快照披露的分红与份额折算请与回单核对。缺少当日净值时可补同日对账单；估值仍有缺口则暂不计算总回报。</p>
<p><a href="https://www.gipsstandards.org/wp-content/uploads/2021/03/gips_standards_handbook_for_asset_owners.pdf#page=71">修正迪茨法公式参考</a></p>
<p>行情快照摘要　{escape(data['snapshot_sha256'] or '未加载行情快照')}</p></section>
</main></body></html>"""
