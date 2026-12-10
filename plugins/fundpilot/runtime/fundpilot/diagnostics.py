"""Observed-return relationships and explicitly partial disclosure diagnostics."""

import html
import math
import re
from itertools import combinations

from .data import validate_series
from .validation import ValidationError


def correlation_matrix(series):
    codes = sorted(series)
    if not codes:
        raise ValidationError("Correlation requires fund series")
    calendar = series[codes[0]].dates
    returns = {}
    for code in codes:
        item = series[code]
        validate_series(item)
        if item.dates != calendar:
            raise ValidationError("Correlation requires an explicit shared calendar; no implicit filling")
        values = [b / a - 1 for a, b in zip(item.values, item.values[1:])]
        mean = sum(values) / len(values)
        returns[code] = [value - mean for value in values]
    matrix = {}
    for left in codes:
        matrix[left] = {}
        for right in codes:
            a, b = returns[left], returns[right]
            denominator = math.sqrt(sum(x*x for x in a) * sum(x*x for x in b))
            matrix[left][right] = max(-1., min(1., sum(x*y for x, y in zip(a, b)) / denominator)) if denominator else None
    return {"method": "Pearson on common-observation simple NAV total returns; zero variance is null",
            "start_date": calendar[0].isoformat(), "end_date": calendar[-1].isoformat(),
            "return_observations": len(calendar)-1, "matrix": matrix,
            "limitations": "QDII valuation dates and non-trading-day gaps differ; not synchronous economic correlation, a forecast, or an optimization input"}


def disclosed_positions(profile):
    rows = profile.get("reported_holdings", [])
    if not rows:
        return {"period": None, "positions": {}, "coverage_nav": None}
    period = max(str(row.get("季度", "")) for row in rows)
    positions = {}
    for row in rows:
        if str(row.get("季度", "")) != period:
            continue
        kind = "stock" if "股票代码" in row else "bond" if "债券代码" in row else None
        if kind is None:
            raise ValidationError("Unknown published security identifier")
        code = str(row["股票代码" if kind == "stock" else "债券代码"]).strip()
        code = re.sub(r"\.(IB|SH|SZ)$", "", code)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.\-]{0,15}", code):
            raise ValidationError("Published security code cannot be normalized safely")
        weight = float(row["占净值比例"]) / 100
        if not math.isfinite(weight) or weight < 0:
            raise ValidationError("Invalid disclosed holding weight")
        key = kind + ":" + code
        if key in positions:
            raise ValidationError("Duplicate security within one disclosure period")
        positions[key] = weight
    return {"period": period, "positions": positions, "coverage_nav": sum(positions.values())}


def holding_overlap(profiles, weights):
    positions = {code: disclosed_positions(profile) for code, profile in profiles.items()}
    pairs = []
    for left, right in combinations(sorted(profiles), 2):
        a, b = positions[left], positions[right]
        comparable = bool(a["period"] and a["period"] == b["period"])
        overlap = sum(min(value, b["positions"].get(key, 0)) for key, value in a["positions"].items()) if comparable else None
        pairs.append({"left": left, "right": right, "same_disclosure_period": comparable,
                      "disclosed_direct_overlap_nav": overlap})
    # Group by exact reporting period. Never combine different period exposures.
    groups = {}
    for code, weight in weights.items():
        item = positions[code]
        if item["period"]:
            bucket = groups.setdefault(item["period"], {})
            for security, exposure in item["positions"].items():
                bucket.setdefault(security, []).append(weight * exposure)
    repeated = sum(sum(values) - max(values) for group in groups.values() for values in group.values())
    return {"method": "pair=sum(min(disclosed NAV weights)); portfolio repeated exposure=sum(total-minus-largest per security), grouped by identical reporting period",
            "fund_coverage": {code: {key: item[key] for key in ("period", "coverage_nav")} for code, item in positions.items()},
            "pairs": pairs, "portfolio_disclosed_repeated_exposure_nav": repeated,
            "limitations": "Partial disclosed direct securities only; a disclosure-time lower bound, not current full holdings. ETF target holdings, cash, derivatives and undisclosed securities are absent; null means unavailable, zero never proves no economic overlap."}


def trading_disclosure(snapshot, code):
    raw = snapshot / "raw" / ("profile-" + code + ".raw")
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw.read_text(encoding="utf-8")))
    text = re.sub(r"\s+", " ", text)
    match = re.search(r"交易状态[：:]\s*(.*?)\s*购买手续费[：:]", text)
    observed = match.group(1) if match else "unavailable"
    quota = re.search(r"单日累计购买上限\s*([\d,.]+)\s*元", observed)
    status = "suspended" if "暂停申购" in observed else "limited" if quota or "限制" in observed else "open" if "开放申购" in observed else "unknown"
    return {"source_text": observed, "subscription_status": status,
            "published_daily_cap_cny": float(quota.group(1).replace(",", "")) if quota else None,
            "scope": "source-platform observation at collection; verify official and client-channel status before any subscription"}
