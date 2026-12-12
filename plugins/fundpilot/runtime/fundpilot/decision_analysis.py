"""Reproducible evidence for the allocation notes and searchable fund files."""

import re
from statistics import mean

from .metrics import summarize
from .portfolio import buy_and_hold, validate_weights
from .validation import load_json


def technical_reading(series):
    values = series.values
    result = {"end_date": series.dates[-1].isoformat(), "windows": {}}
    for window in (21, 63, 126):
        if len(values) > window:
            result["windows"][str(window)] = {
                "start_date": series.dates[-1-window].isoformat(),
                "return": values[-1] / values[-1-window] - 1,
            }
    result["ma126_gap"] = values[-1] / mean(values[-126:]) - 1 if len(values) >= 126 else None
    return result


def quarter_tracking(file, name, source):
    if not source.get("source_url") or not file.is_file():
        return None
    text = file.read_text(encoding="utf-8")
    section = re.search(r"3\.2\.1\s*(?:本报告期)?基金份额净值.*?(?=3\.2\.2)", text, re.S)
    if not section:
        return None
    lines = section.group().splitlines()
    for index, line in enumerate(lines):
        label = re.sub(r"^\d+[.．、]|[：:]$|\s+", "", line.strip())
        if label != name:
            continue
        table = "\n".join(lines[index+1:]).split("过去六", 1)[0]
        row = re.search(r"过去三(?:个月|个)?\s+((?:[+-]?\d+(?:\.\d+)?%[ \t]+){5}[+-]?\d+(?:\.\d+)?%)", table)
        if row:
            gain, _, benchmark, _, gap, _ = [float(v[:-1]) / 100 for v in row[1].split()]
            if abs(gain - benchmark - gap) < .00011:
                return {"end_date": source["as_of_date"], "return": gain, "benchmark": benchmark,
                        "excess": gap, "source_url": source["source_url"]}
    return None


def fund_file(profile, series, node, snapshot):
    history = next((table for table in profile["manager_tables"]
                    if "基金经理" in table["columns"] and "起始期" in table["columns"]), None)
    industries = profile["reported_industry_allocation"]
    latest = max((str(row.get("截止时间", "")) for row in industries), default=None)
    return {"profile": profile["profile"], "technical": technical_reading(series),
            "total_return_index": series.values,
            "manager_history": history, "fee_tables": profile["fee_tables"],
            "industry": [row for row in industries if str(row.get("截止时间", "")) == latest],
            "report_source": node.get("source", {}), "target_edges": node.get("children", []),
            "tracking_quarter": quarter_tracking(snapshot / "lookthrough" / "reports" / (profile["fund_id"] + ".txt"),
                                                  profile["name"], node.get("source", {})),
            "unknowns": profile.get("unavailable_fields", [])}


def equity_to_bonds(dataset, weights, funds, cap):
    equity = [code for code in weights if funds[code]["asset_class"] == "domestic_equity"]
    bonds = [code for code in weights if funds[code]["asset_class"] == "bond"]
    if not equity or not bonds:
        return None
    equity_total = sum(weights[code] for code in equity)
    bond_total = sum(weights[code] for code in bonds)
    shift = min(.10, equity_total, min((cap - weights[code]) * bond_total / weights[code] for code in bonds))
    if shift < 1e-8:
        return None
    alternative = dict(weights)
    for code in equity:
        alternative[code] -= shift * weights[code] / equity_total
    for code in bonds:
        alternative[code] += shift * weights[code] / bond_total
    alternative = {code: w for code, w in alternative.items() if w > 1e-12}
    validate_weights(alternative, cap)
    return {"shift": shift, "weights": alternative, "metrics": summarize(
        buy_and_hold(dataset.series, alternative), dataset.manifest["periods_per_year"])}


def quarter_peers(snapshot, as_of):
    # The published date gates availability. Select a single quarter without mixing vintages.
    for file in sorted((snapshot.parent.parent / "disclosures").glob("*-peer-reports.json"), reverse=True):
        report = load_json(file)
        if report["period_end"] <= report["published"] <= as_of:
            return report
    return {}


def sector_connections(funds, rotation, weights):
    """Match specific index mandates and same-date securities, never equate classifications."""
    sectors = {row["name"]: row for row in rotation["sectors"]}
    matches = []
    for name, group in (("银行", "bank_sector"), ("白酒", "liquor_sector")):
        references = [f for f in funds if f["peer_group"] == group
                      and name in str(f["file"]["profile"].get("跟踪标的", ""))]
        if not references or name not in sectors:
            continue
        reference = min(references, key=lambda f: f["fund_id"])
        positions = {(s["security_id"], s["as_of_date"]): s for s in reference["lookthrough"]["securities"]}
        for fund in funds:
            code = fund["fund_id"]
            if code not in weights or fund["asset_class"] != "domestic_equity":
                continue
            common = [s for s in fund["lookthrough"]["securities"] if (s["security_id"], s["as_of_date"]) in positions]
            if common:
                matches.append({"sector": name, "reference": reference["fund_id"],
                                "index": reference["file"]["profile"]["跟踪标的"], "core": code,
                                "common": [{"name": s["name"], "code": s["security_id"], "date": s["as_of_date"],
                                            "core_nav": s["nav_weight"], "portfolio_nav": weights[code]*s["nav_weight"],
                                            "reference_nav": positions[s["security_id"], s["as_of_date"]]["nav_weight"]}
                                           for s in common]})
    return matches
