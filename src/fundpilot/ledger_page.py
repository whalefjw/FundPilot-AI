"""Offline account statement derived from the local ledger."""

from html import escape

from .sources import dump_json
from .trade_ledger import SHARE_SCALE

LABELS = {
    "buy": "买入",
    "sell": "卖出",
    "dividend": "现金分红",
    "settle": "回款到账",
    "deposit": "转入",
    "withdrawal": "转出",
    "fee": "费用",
    "correct": "更正",
    "void": "撤销",
    "opening": "更正期初",
}


def money(cents):
    return "待核对" if cents is None else f"{cents/100:,.2f}"


def units(value):
    if value is None:
        return "待核对"
    sign = "−" if value < 0 else ""
    whole, fraction = divmod(abs(value), SHARE_SCALE)
    return (f"{sign}{whole:,}.{fraction:08d}").rstrip("0").rstrip(".")


def table(headers, rows, empty):
    if not rows:
        return f"<p>{empty}</p>"
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>" for row in rows
    )
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def render(directory, state, account):
    activity = state["timeline"]
    tracks = []
    for r in reversed(activity):
        plan = r.get("plan")
        plan_text = f'{plan["id"]} / {plan["strategy"]}' if plan else "—"
        pending = r["record_id"] in state["unsettled"]
        caption = (
            "待到账"
            if pending
            else "另见到账记录" if r["movement"] is None else money(r["movement"])
        )
        realized = money(r["realized"]) if r["kind"] == "sell" else "—"
        fee = money(r.get("fee")) if r["kind"] in {"buy", "sell", "dividend"} else "—"
        code = r.get("code", "—")
        if r["kind"] == "settle":
            caption += f'（{r["target"]}）'
        tracks.append(
            (
                r["day"],
                LABELS[r["kind"]],
                code,
                r["record_id"],
                (
                    units(r["shares"])
                    if r.get("shares") is not None
                    else ("待核对" if r["kind"] in {"buy", "sell"} else "—")
                ),
                money(r.get("cash", r["movement"])),
                caption,
                fee,
                realized,
                r["reason"],
                plan_text,
                r["difference"] or "—",
            )
        )
    positions = [
        (code, units(r["shares"]), units(r["net_shares"]), money(r["cost"]))
        for code, r in sorted(state["positions"].items())
    ]
    history = [
        (e["id"], LABELS[e["kind"]], e.get("target", "期初"), e["reason"])
        for e in reversed(state["audit"])
        if e["kind"] in ("correct", "void", "opening")
    ]
    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>FundPilot 交易账本</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;background:#f1f6f7;color:#18374e;font:16px/1.6 "Microsoft YaHei UI",sans-serif}}
main{{max-width:1160px;margin:auto;padding:clamp(16px,4vw,54px)}}h1,h2,p{{margin:0 0 10px}}
header{{background:#103350;color:white;padding:clamp(18px,4vw,38px);border-radius:12px}}
header p{{color:#d2e5ee}}nav{{display:flex;flex-wrap:wrap;gap:6px 18px;margin:22px 0}}
a{{color:#09665a}}section{{border-top:1px solid #cbdce2;padding:23px 0}}
dl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:16px;margin:22px 0 0}}
dt{{color:#b8d7e2;font-size:14px}}dd{{margin:1px 0 0;font-size:clamp(19px,3vw,31px);font-weight:700;overflow-wrap:anywhere}}
.table-wrap{{overflow:auto}}table{{border-collapse:collapse;width:100%;background:white;font-variant-numeric:tabular-nums}}
td,th{{padding:9px 11px;border-bottom:1px solid #deeaec;text-align:left;vertical-align:top;white-space:nowrap}}
th{{background:#e2eef0}}td:nth-child(n+10){{white-space:normal;min-width:11rem;overflow-wrap:anywhere}}
small{{color:#496577}}@media print{{main{{padding:0}}nav{{display:none}}td,th{{white-space:normal}}}}
</style></head>
<body><main><header><h1>FundPilot 交易账本</h1>
<p>{'课程演示 · 模拟成交' if state['baseline']['demo'] else '私人账本 · 已确认事项'}　{escape(account)}　期初 {state['baseline']['day']}</p>
<dl><div><dt>可用现金（元）</dt><dd>{money(state['cash'])}</dd></div>
<div><dt>待到账（元）</dt><dd>{money(state['pending'])}</dd></div>
<div><dt>有效记录</dt><dd>{len(activity)} 笔</dd></div></dl>
</header><nav aria-label="账本目录"><a href="#activity">交易与回款</a><a href="#positions">持仓与成本</a><a href="#audit">更正记录</a></nav>
<section id="activity"><h2>交易与回款</h2><p>买入按含费实扣金额登记，卖出按费后应收金额登记。待到账金额在回款后进入可用现金。</p>
{table(["日期","事项","基金","编号","成交份额","金额（元）","现金变化（元）","费用（元）","已实现盈亏（元）","理由","计划 / 策略","执行差异"],tracks,"暂无有效记录。")}</section>
<section id="positions"><h2>持仓与成本</h2><p>成交份额与成本以对账数据为准。已知成本按先进先出分摊。缺少期初份额时仍可核对已记录的净变动。</p>
{table(["基金代码","账面份额","期初以来净增份额","剩余成本（元）"],positions,"暂无持仓。")}</section>
<section id="audit"><h2>更正记录</h2>
{table(["更正编号","事项","原记录","更正理由"],history,"暂无更正。")}</section>
</main></body></html>"""
    report = directory / "ledger.html"
    report.write_bytes(page.encode("utf-8"))
    dump_json(directory / "ledger-summary.json", state)
    return report
