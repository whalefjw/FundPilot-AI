"""Collect dated, verifiable exchange ETF and index inputs for a specific fund snapshot."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.real_data import fund_index, html_tables, js_json
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.validation import ValidationError, load_json

from fundpilot.discovery import INDEX_IDS, discovery_groups, relevance, vehicle
from fundpilot.rotation import sector_rotation
from collect_sector_profiles import collect_profiles
from collect_sector_holdings import collect_holdings
BASE = "https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def valuation(client, index, end):
    import pandas as pd
    url = BASE + f"indices/detail/files/zh_CN/{index}factsheet.pdf"
    pdf = client.get("factsheet-" + index, url)
    result = subprocess.run(["pdftotext", "-layout", "-", "-"], input=pdf, capture_output=True, check=True)
    text = result.stdout.decode("utf-8")
    if index not in text:
        raise ValidationError("Official index factsheet identity mismatch")
    dates = [f"{int(y):04d}-{int(m):02d}-{int(d):02d}" for y,m,d in re.findall(r"(20\d\d)年(\d{1,2})月(\d{1,2})日",text)]
    observed = max(dates)
    if observed > end:
        raise ValidationError("Monthly observation after the research date")
    fields = {}
    for key, label in (("pe","滚动市盈率"),("pb","市净率"),("dividend_yield","股息率")):
        match = re.search(label + r"\s+([\d.]+)", text)
        fields[key] = float(match[1]) / (100 if key == "dividend_yield" else 1) if match else None
    history_url = BASE + f"file/autofile/indicator/{index}indicator.xls"
    history = []
    try:
        frame = pd.read_excel(BytesIO(client.get("indicator-" + index, history_url)), dtype=str)
        for row in frame.itertuples(index=False, name=None):
            d = str(row[0])[:10].replace("-", "")
            if re.fullmatch(r"\d{8}", d) and str(row[1]).zfill(6) == index:
                day = f"{d[:4]}-{d[4:6]}-{d[6:]}"
                value = pd.to_numeric(row[6], errors="coerce")
                if day <= end and pd.notna(value) and value > 0:
                    history.append([day, float(value)])
    except (ValueError, ImportError, OSError) as exc:
        print("Official valuation history unavailable", index, type(exc).__name__, flush=True)
    return {**fields, "date":observed, "url":url,"pe1_history":sorted(history), "history_url":history_url}


def collect(snapshot, output):
    import akshare as ak
    if (output / "sealed.json").exists():
        raise ValidationError("Use a new folder for an updated collection")
    rotation = sector_rotation(snapshot/"market.json")
    leads = collect_profiles(snapshot,output)
    groups = discovery_groups(rotation,leads)
    client = SnapshotClient(output / "raw", minimum_interval=1.0)
    end = load_json(snapshot / "market.json")["as_of_date"]
    start = load_json(snapshot / "manifest.json")["expected_dates"][0]
    cutoff = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
    index_rows = client.ak_call("shanghai-composite", ak.stock_zh_index_daily, symbol="sh000001")
    shanghai = [[r["date"][:10], r["close"]] for r in index_rows if start <= r["date"][:10] <= end]
    if len(shanghai) < 252 or shanghai[-1][0] != end:
        raise ValidationError("Incomplete Shanghai Composite history")
    data = {"observed_on":cutoff, "signal_date":end, "snapshot_sha256":sha((snapshot/"sealed.json").read_bytes()),
            "shanghai":shanghai, "shanghai_url":"https://finance.sina.com.cn/realstock/company/sh000001/nc.shtml",
                "valuations":{}, "etfs":[], "unavailable":{}, "index_prices":{}}
    collect_holdings(groups, client, end)
    data["discovery"] = groups
    indices = {}
    for code, lead in leads.items():
        if lead.get("error"):
            data["unavailable"][code] = lead["error"]
            continue
        fields = lead["profile"]
        if vehicle(fields) != "ETF":
            continue
        label = lead["mandate"]
        index = INDEX_IDS.get(label)
        if not index:
            data["unavailable"][code] = "标的已识别，尚缺同口径指数行情适配"
            continue
        founded = re.search(r"(\d{4})年(\d{2})月(\d{2})日",fields.get("成立日期/规模",""))
        if not founded:
            data["unavailable"][code] = "成立日期尚未核实，暂不纳入交易比较"
            continue
        if "-".join(founded.groups()) > start:
            data["unavailable"][code] = "成立日晚于共同样本起点，仅纳入产品研究"
            continue
        indices.setdefault(index,[]).append(code)
    for index, codes in indices.items():
        try:
            data["valuations"][index] = valuation(client, index, end)
        except Exception as exc:
            data["unavailable"]["valuation-"+index] = str(exc)[:250]
        try:
            rows = client.ak_call("indexlevel-"+index,ak.stock_zh_index_hist_csindex,
                                  symbol=index,start_date=start.replace("-",""),end_date=end.replace("-",""))
            data["index_prices"][index] = [[str(r["日期"])[:10], r["收盘"]] for r in rows
                if str(r["指数代码"]).zfill(6)==index and r.get("收盘") is not None]
        except Exception as exc:
            data["unavailable"]["indexlevel-"+index] = str(exc)[:250]
        for code in codes:
            try:
                fields = leads[code]["profile"]
                sectors = leads[code]["sectors"]
                direct = [s for s in sectors if relevance(s,fields["跟踪标的"]) == "行业对应"]
                values, method = fund_index(client, code, start, end)
                chart = js_json(client.text("nav-"+code, f"https://fund.eastmoney.com/pingzhongdata/{code}.js"),"Data_netWorthTrend")
                nav = {datetime.fromtimestamp(r["x"]/1000, timezone(timedelta(hours=8))).date().isoformat():r["y"] for r in chart}
                symbol = ("sh" if code.startswith("5") else "sz") + code
                quotes = client.ak_call("quotes-"+code, ak.fund_etf_hist_sina, symbol=symbol)
                quotes = [r for r in quotes if r["date"][:10] <= end][-252:]
                managers = html_tables(client, "managers-"+code, f"https://fundf10.eastmoney.com/jjjl_{code}.html")
                history = next((t for t in managers if "基金经理" in t["columns"] and "起始期" in t["columns"]), None)
                data["etfs"].append({"code":code, "profile":fields, "index":index, "sectors":direct or sectors,
                    "mapping":"same_industry" if direct else "broader_proxy",
                    "nav_total_return":values, "method":method, "manager_history":history,
                    "quotes":[{"date":r["date"][:10], "close":r["close"], "amount":r.get("amount"),
                               "unit_nav":nav.get(r["date"][:10])} for r in quotes],
                    "source_url":f"https://fundf10.eastmoney.com/jbgk_{code}.html",
                    "quote_url":f"https://finance.sina.com.cn/fund/quotes/{symbol}/bc.shtml"})
                print(code, len(values), len(quotes), flush=True)
            except Exception as exc:
                data["unavailable"][code] = str(exc)[:250]
                print("Unavailable", code, exc, flush=True)
    print("Watchlist products", [(g["signal"]["name"],len(g["products"])) for g in groups])
    if (output/"factors.json").exists():
        data["factors"]=load_json(output/"factors.json")
        if data["factors"]["as_of"]!=end:
            raise ValidationError("Timing input date mismatch")
    dump_json(output/"inputs.json", data)
    dump_json(output/"sealed.json",{"files":{p.relative_to(output).as_posix():sha(p.read_bytes())
        for p in sorted(output.rglob("*")) if p.is_file()}, "snapshot_sha256":data["snapshot_sha256"]})
    print("Sealed",len(data["etfs"]),data["unavailable"],flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    collect(args.snapshot.resolve(),args.output.resolve())
