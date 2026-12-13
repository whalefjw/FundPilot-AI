"""Real-source collection and normalization. No synthetic fallback exists here."""

import csv
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

from .sources import SnapshotClient, dump_json, js_json
from .validation import ValidationError, load_json

FUNDS = [
    ("000051", "domestic_equity", "csi300"), ("110020", "domestic_equity", "csi300"),
    ("003358", "bond", "policy_bank_7_10y"), ("006484", "bond", "policy_bank_1_3y"),
    ("006409", "bond", "policy_bank_1_3y"), ("006491", "bond", "policy_bank_1_3y"),
    ("050025", "overseas_equity", "sp500"), ("270042", "overseas_equity", "nasdaq100"),
    ("000216", "gold", "gold"), ("002610", "gold", "gold"),
    ("000198", "cash", "money_market"),
    ("001630", "domestic_equity", "computer_sector"),
    ("110022", "domestic_equity", "active_consumption"),
]


def day(value):
    return str(value)[:10]


def profile(client, code):
    import pandas as pd
    html = client.text(f"profile-{code}", f"https://fundf10.eastmoney.com/jbgk_{code}.html")
    frames = pd.read_html(StringIO(html))
    fields = {}
    for _, row in frames[-1].iterrows():
        for index in range(0, len(row) - 1, 2):
            fields[str(row.iloc[index])] = str(row.iloc[index + 1])
    if not fields.get("基金简称") or code not in fields.get("基金代码", ""):
        raise ValidationError(f"{code}: source profile identity mismatch")
    for key in ("管理费率", "托管费率", "销售服务费率"):
        if not re.search(r"[\d.]+%", fields.get(key, "")):
            if key == "销售服务费率" and "---" in fields.get(key, ""):
                fields["service_fee_status"] = "not_listed_not_assumed_zero"
            else:
                raise ValidationError(f"{code}: missing fee disclosure {key}")
    return fields


def html_tables(client, key, url):
    import pandas as pd
    html = client.text(key, url)
    tables = pd.read_html(StringIO(html))
    return [{"columns": [str(column) for column in table.columns],
             "rows": json.loads(table.to_json(orient="values", date_format="iso", force_ascii=False))}
            for table in (tables if "api.efunds.com.cn" in url else tables[1:])]


def fund_index(client, code, start, end):
    if code == "000198":
        rows = []
        page = 1
        while page <= 100:
            data = client.json(f"money-v2-{code}-{page}", "https://api.fund.eastmoney.com/f10/lsjz",
                               {"fundCode": code, "pageIndex": page, "pageSize": 20,
                                "startDate": start, "endDate": end},
                               {"Referer": f"https://fundf10.eastmoney.com/jjjz_{code}.html"})
            batch = data["Data"]["LSJZList"]
            rows.extend(batch)
            if len(rows) >= int(data["TotalCount"]):
                break
            if not batch:
                raise ValidationError("Money fund history incomplete")
            page += 1
        else:
            raise ValidationError("Money-fund request cap reached")
        result = []
        index = 100.0
        seen = set()
        previous = None
        for row in sorted(rows, key=lambda row: row["FSRQ"]):
            date = row["FSRQ"]
            if date in seen:
                raise ValidationError("Duplicate money fund income date")
            seen.add(date)
            if previous and (datetime.fromisoformat(date) - datetime.fromisoformat(previous)).days != 1:
                raise ValidationError("Missing daily money-fund income; cannot fill")
            income = float(row["DWJZ"])
            index *= 1 + income / 10000
            result.append((date, index))
            previous = date
        return result, {"method": "published_daily_income_per_10000_compounded; initial observation normalized",
                        "corporate_actions": [], "source_rows": len(rows)}
    script = client.text(f"nav-{code}", f"https://fund.eastmoney.com/pingzhongdata/{code}.js")
    rows = js_json(script, "Data_netWorthTrend")
    import pandas as pd
    dividend_html = client.text(f"dividends-{code}", f"https://fundf10.eastmoney.com/fhsp_{code}.html")
    dividends = {}
    splits = {}
    for table in pd.read_html(StringIO(dividend_html)):
        if {"拆分折算日", "拆分折算比例"}.issubset(table.columns):
            for _, item in table.iterrows():
                split_day = str(item["拆分折算日"])
                if not start <= split_day <= end or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", split_day):
                    continue
                ratio = re.fullmatch(r"1\s*[:：]\s*(\d+(?:\.\d+)?)", str(item["拆分折算比例"]).strip())
                if not ratio or float(ratio[1]) <= 0 or split_day in splits:
                    raise ValidationError(f"{code}: unresolved split ratio")
                splits[split_day] = float(ratio[1])
        if "除息日" not in table.columns:
            continue
        for _, item in table.iterrows():
            date = str(item["除息日"])
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                continue
            cell = " ".join(str(value) for value in item.values)
            match = re.search(r"每(\d*)份派现金([\d.]+)元", cell)
            if not match:
                raise ValidationError(f"{code}: unparseable disclosed dividend")
            dividends[date] = float(match.group(2)) / int(match.group(1) or 1)
    result = []
    actions = []
    index = 100.0
    previous_nav = None
    for row in rows:
        date = datetime.fromtimestamp(row["x"] / 1000, timezone(timedelta(hours=8))).date().isoformat()
        nav = float(row["y"])
        note = row.get("unitMoney", "") or ""
        if nav <= 0 or not math.isfinite(nav):
            raise ValidationError(f"{code}: invalid NAV")
        if date < start:
            previous_nav = nav
            continue
        if date > end:
            continue
        dividend = dividends.get(date, 0.0)
        split = splits.get(date, 1.0)
        if date in splits:
            if "拆分" not in note or dividend:
                raise ValidationError(f"{code}: split needs matching NAV annotation and unambiguous dividend basis")
            actions.append({"date":date, "new_units_per_old_unit":split, "original_text":note})
        elif note:
            match = re.search(r"每份派现金([\d.]+)元", note)
            if not match and date not in dividends:
                raise ValidationError(f"{code}: unhandled corporate action: {note}")
            if match and date in dividends and abs(float(match.group(1)) - dividend) > 1e-8:
                raise ValidationError(f"{code}: conflicting dividend sources")
            if match and date not in dividends:
                raise ValidationError(f"{code}: chart action absent from dividend disclosure table")
        if dividend:
            actions.append({"date": date, "cash_per_unit": dividend, "original_text": note})
        if previous_nav is not None:
            index *= (nav * split + dividend) / previous_nav
        result.append((date, index))
        previous_nav = nav
    if len(result) < 253:
        raise ValidationError(f"{code}: inadequate real history")
    if set(splits) - {a["date"] for a in actions if "new_units_per_old_unit" in a}:
        raise ValidationError(f"{code}: disclosed split date absent from NAV series")
    return result, {"method": "NAV_plus_disclosed_cash_dividend_reinvested_and_verified_share_splits",
                    "corporate_actions": actions, "source_rows": len(rows)}


def collect(root, start="2023-01-01", end="2026-12-09", sectors=True, funds_only=False, sectors_only=False, universe=None):
    import akshare as ak
    root = Path(root)
    if (root / "sealed.json").exists():
        raise ValidationError("Sealed snapshots are immutable; use a new snapshot")
    root.mkdir(parents=True, exist_ok=True)
    specs = [list(row) for row in (universe if universe is not None else FUNDS)]
    if len({code for code, _, _ in specs}) != len(specs):
        raise ValidationError("Duplicate fund codes in requested universe")
    scope = {"start": start, "end": end, "fund_codes": [code for code, _, _ in specs], "fund_specs": specs}
    scope_path = root / "snapshot-request.json"
    if scope_path.exists() and load_json(scope_path) != scope:
        raise ValidationError("Resume parameters changed; use a new snapshot directory")
    if not scope_path.exists():
        dump_json(scope_path, scope)
    client = SnapshotClient(root / "raw")
    failures = []
    details = {}
    all_series = {}
    for code, asset, peer in ([] if sectors_only else specs):
        destination = root / "funds" / (code + ".json")
        if destination.exists():
            item = load_json(destination)
            item.update(asset_class=asset, peer_group=peer)
            dump_json(destination, item)
            details[code], all_series[code] = item, [tuple(row) for row in item["series"]]
            print(code, "cached", flush=True)
            continue
        try:
            fields = profile(client, code)
            values, method = fund_index(client, code, start, end)
            fees = html_tables(client, f"fees-{code}", f"https://fundf10.eastmoney.com/jjfl_{code}.html")
            managers = html_tables(client, f"managers-{code}", f"https://fundf10.eastmoney.com/jjjl_{code}.html")
            holdings, industries = [], []
            unavailable = []
            def disclosed(key, function, **kwargs):
                try:
                    return client.ak_call(key, function, **kwargs)
                except (ValidationError, ValueError) as exc:
                    if isinstance(exc, ValidationError) and str(exc) != "Public source returned no records":
                        raise
                    unavailable.append({"field": key, "status": "unavailable_not_assumed_zero", "reason": str(exc)[:180]})
                    return []
            if asset in {"domestic_equity", "mixed"}:
                holdings = disclosed(f"hold-{code}", ak.fund_portfolio_hold_em, symbol=code, date=end[:4])
                industries = disclosed(f"industry-{code}", ak.fund_portfolio_industry_allocation_em, symbol=code, date=end[:4])
            elif asset == "bond":
                holdings = disclosed(f"bonds-{code}", ak.fund_portfolio_bond_hold_em, symbol=code, date=end[:4])
            item = {"fund_id": code, "name": fields["基金简称"], "asset_class": asset, "peer_group": peer,
                    "is_public_fund": True, "profile": fields, "fee_tables": fees, "manager_tables": managers,
                    "reported_holdings": holdings, "reported_industry_allocation": industries,
                    "holdings_scope": "published holdings; not a complete ETF look-through; retained source classification",
                    "return_method": method, "series": values,
                    "unavailable_fields": unavailable,
                    "source_url": f"https://fundf10.eastmoney.com/jbgk_{code}.html"}
            if code == "110022":
                item["official_fee_tables"] = html_tables(client, "official-fees-110022",
                    "https://api.efunds.com.cn/owch/oURL/app/fee_m.shtml?fundcode=110022")
            dump_json(destination, item)
            details[code], all_series[code] = item, values
            print(code, item["name"], len(values), "real observations", flush=True)
        except Exception as exc:
            failures.append({"kind": "fund", "id": code, "error": type(exc).__name__, "message": str(exc)[:250]})
            print(code, "FAILED", type(exc).__name__, flush=True)
        dump_json(root / "collection-failures.json", failures)
    if funds_only:
        if failures:
            raise ValidationError(f"Fund collection still has {len(failures)} failures")
        return details
    macro = {}
    for key, function in (("cpi", ak.macro_china_cpi), ("pmi", ak.macro_china_pmi), ("lpr", ak.macro_china_lpr)):
        try:
            macro[key] = client.ak_call(key, function)
            print(key, len(macro[key]), "real rows", flush=True)
        except Exception as exc:
            failures.append({"kind": "macro", "id": key, "error": type(exc).__name__})
    dump_json(root / "macro.json", macro)
    if sectors:
        catalogue = client.ak_call("ths-catalogue", ak.stock_board_industry_name_ths)
        dump_json(root / "sector-catalogue.json", catalogue)
        sector_results = []
        for position, item in enumerate(catalogue):
            key = str(item["code"])
            try:
                records = client.ak_call(f"sector-{key}", ak.stock_board_industry_index_ths,
                                         symbol=item["name"], start_date="20260101", end_date=end.replace("-", ""))
                sector_results.append({"id": "THS_" + key, "name": item["name"], "rows": records})
                print("sector", position + 1, "/", len(catalogue), item["name"], flush=True)
            except Exception as exc:
                failures.append({"kind": "sector", "id": key, "error": type(exc).__name__})
            dump_json(root / "sectors-source.json", sector_results)
            dump_json(root / "collection-failures.json", failures)
    try:
        fn = getattr(ak, "index_zh_daily_sina", None) or ak.stock_zh_index_daily
        benchmark = client.ak_call("benchmark-sina-csi300", fn, symbol="sh000300")
        dump_json(root / "benchmark.json", benchmark)
    except Exception as exc:
        failures.append({"kind": "benchmark", "error": type(exc).__name__})
    dump_json(root / "collection-failures.json", failures)
    if failures:
        raise ValidationError(f"Snapshot incomplete: {len(failures)} source failures; see collection-failures.json")
    if sectors_only:
        return {"sector_collection": "complete"}
    result = normalize(root, details, all_series, start, end)
    dump_json(root.parent / "latest.json", {"snapshot": root.name,
              "seal_sha256": hashlib.sha256((root / "sealed.json").read_bytes()).hexdigest()})
    return result


def normalize(root, details=None, all_series=None, start="2023-01-01", end="2026-12-09"):
    root = Path(root)
    if details is None:
        details = {path.stem: load_json(path) for path in (root / "funds").glob("*.json")}
        all_series = {code: [tuple(row) for row in item["series"]] for code, item in details.items()}
    requested = load_json(root / "snapshot-request.json")["fund_codes"] if (root / "snapshot-request.json").exists() else [code for code, _, _ in FUNDS]
    if set(details) != set(requested):
        raise ValidationError("Required fund universe is incomplete")
    common = sorted(set.intersection(*(set(date for date, _ in rows) for rows in all_series.values())))
    if len(common) < 253:
        raise ValidationError("Too few aligned fund observations")
    with (root / "values.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["fund_id", "date", "value"])
        for code, rows in all_series.items():
            by_date = dict(rows)
            writer.writerows((code, date, by_date[date]) for date in common)
    metadata = []
    for code, item in details.items():
        metadata.append({key: item[key] for key in ("fund_id", "name", "asset_class", "is_public_fund", "peer_group")})
    manifest = {"schema_version": "1.0", "data_kind": "real", "series_kind": "total_return_index",
                "source": "Audited public NAV/income and disclosure snapshots in raw/", "currency": "CNY",
                "frequency": "daily", "periods_per_year": 252, "fee_treatment": "operating_fees_embedded_trading_costs_excluded",
                "as_of_date": common[-1], "expected_dates": common, "values_file": "values.csv", "funds": metadata,
                "provenance_file": "sealed.json", "alignment": "explicit intersection; no filling; cash accrual preserved in index",
                "original_observation_counts": {code: len(rows) for code, rows in all_series.items()}}
    dump_json(root / "manifest.json", manifest)
    sources = json.loads((root / "sectors-source.json").read_text(encoding="utf-8"))
    catalogue = json.loads((root / "sector-catalogue.json").read_text(encoding="utf-8"))
    if len(sources) != len(catalogue) or len(sources) < 30:
        raise ValidationError("Sector universe incomplete; cannot call it complete rotation coverage")
    benchmark = json.loads((root / "benchmark.json").read_text(encoding="utf-8"))
    bench = {day(row["date"]): float(row["close"]) for row in benchmark}
    sector_maps = [{day(row["日期"]): float(row["收盘价"]) for row in sector["rows"]} for sector in sources]
    calendar = sorted(set(bench).intersection(*(set(rows) for rows in sector_maps)))
    calendar = [date for date in calendar if "2026-01-01" <= date <= end]
    if len(calendar) < 127:
        raise ValidationError("Insufficient aligned real industry history")
    market = {"data_kind": "real", "series_kind": "price_index", "source_classification": "Tonghuashun 90 industries",
              "as_of_date": calendar[-1], "dates": calendar,
              "benchmark": {"id": "CSI300_SINA_PRICE", "values": [bench[date] for date in calendar]},
              "sectors": [{"id": sector["id"], "name": sector["name"], "values": [rows[date] for date in calendar]}
                          for sector, rows in zip(sources, sector_maps)]}
    dump_json(root / "market.json", market)
    hashes = {str(path.relative_to(root)).replace("\\", "/"): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in sorted(root.rglob("*")) if path.is_file() and path.name != "sealed.json"}
    dump_json(root / "sealed.json", {"data_kind": "real", "collected_at_utc": datetime.now(timezone.utc).isoformat(),
                                    "files": hashes, "fund_count": len(details), "sector_count": len(sources),
                                    "scope": "current public data research; no historical selection backtest"})
    return manifest


def verify_snapshot(root):
    root = Path(root).resolve()
    if not (root / "sealed.json").is_file():
        raise ValidationError("Missing sealed real-data provenance")
    seal = load_json(root / "sealed.json")
    if seal.get("data_kind") != "real" or not seal.get("files"):
        raise ValidationError("No sealed real-data provenance")
    for relative, expected in seal["files"].items():
        path = (root / relative).resolve()
        try:
            path.relative_to(root)
        except ValueError:
            raise ValidationError("Snapshot provenance escapes its root") from None
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValidationError(f"Real snapshot changed or missing: {relative}")
    return seal


def latest_snapshot(project):
    parent = Path(project).resolve() / "data/real"
    pointer = load_json(parent / "latest.json")
    target = (parent / pointer["snapshot"]).resolve()
    try:
        target.relative_to(parent)
    except ValueError:
        raise ValidationError("Latest snapshot pointer escapes the real-data directory") from None
    if hashlib.sha256((target / "sealed.json").read_bytes()).hexdigest() != pointer["seal_sha256"]:
        raise ValidationError("Latest snapshot seal identity mismatch")
    return target
