"""Collect comparable published positions once per insurance portfolio."""
from fundpilot.lookthrough import direct_rows
from fundpilot.validation import ValidationError

INSURERS = {"601318":"中国平安", "601601":"中国太保", "601628":"中国人寿",
            "601336":"新华保险", "601319":"中国人保"}


def insurance_position(client, code, end):
    import akshare as ak
    year = end[:4]
    rows = client.ak_call(f"holdings-{code}-{year}", ak.fund_portfolio_hold_em,
                          symbol=code, date=year)
    securities, period = direct_rows({"reported_holdings":rows})
    if not period or period > end or not securities:
        raise ValidationError("No aligned holdings period")
    positions = sorted(securities,key=lambda x:-x["nav_weight"])[:10]
    matches = [r for r in positions if INSURERS.get(r["security_id"].split(":")[-1]) == r["name"]]
    if sum(r["nav_weight"] for r in positions) > 1.0005:
        raise ValidationError("Invalid reported portfolio weights")
    return {"code":code, "period":period, "holdings":matches, "top_count":len(positions),
            "weight":sum(r["nav_weight"] for r in matches) if matches else None,
            "url":f"https://fundf10.eastmoney.com/ccmx_{code}.html"}


def collect_holdings(groups, client, end):
    for group in groups:
        if group["signal"]["name"] != "保险":
            continue
        for product in group["products"]:
            if product["vehicle"] == "ETF联接" or product["relation"] not in ("保险主题","宽口径代理"):
                continue
            code = product["classes"][0]["code"]
            try:
                product["exposure"] = insurance_position(client, code, end)
            except Exception as exc:
                product["holdings_error"] = type(exc).__name__ + ": " + str(exc)[:120]
