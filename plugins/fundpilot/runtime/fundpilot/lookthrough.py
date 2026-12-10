"""Partial, dated fund-to-fund-to-security exposures without renormalizing gaps."""

import math
import re
from collections import defaultdict

from .validation import ValidationError


def quarter_end(text):
    match = re.search(r"(20\d{2})年([1-4])季度", text)
    if not match:
        return None
    return match.group(1) + ("-03-31", "-06-30", "-09-30", "-12-31")[int(match.group(2))-1]


def direct_rows(profile):
    rows = profile.get("reported_holdings", [])
    if not rows:
        return [], None
    period = max(str(row.get("季度", "")) for row in rows)
    result = []
    for row in rows:
        if str(row.get("季度", "")) != period:
            continue
        kind = "stock" if "股票代码" in row else "bond" if "债券代码" in row else None
        if not kind:
            raise ValidationError("Unknown holding security kind")
        code = str(row["股票代码" if kind == "stock" else "债券代码"]).strip()
        code = re.sub(r"\.(IB|SH|SZ)$", "", code)
        weight = float(row["占净值比例"]) / 100
        if not math.isfinite(weight) or weight < 0:
            raise ValidationError("Invalid holding NAV ratio")
        name = str(row["股票名称" if kind == "stock" else "债券名称"])
        result.append({"security_id": kind + ":" + code, "name": name, "kind": kind,
                       "nav_weight": weight, "source_scope": "direct published securities"})
    if len({r["security_id"] for r in result}) != len(result):
        raise ValidationError("Duplicate direct holdings")
    return result, quarter_end(period)


def expand_fund(code, profiles, nodes, max_depth=3):
    """Only combine NAV fractions at an identical period; unresolved mass stays visible."""
    paths = []
    issues = []
    def visit(current, weight, period, trail, depth):
        if current in trail:
            issues.append("cycle:" + current)
            return
        node = nodes.get(current)
        if depth > max_depth:
            issues.append("depth_limit:" + current)
            return
        if node is None:
            if current not in profiles:
                issues.append("missing_node:" + current)
                return
            rows, node_period = direct_rows(profiles[current])
            node = {"as_of_date": node_period, "securities": rows, "children": []}
        node_period = node.get("as_of_date")
        if node.get("omitted_direct_holdings_period"):
            issues.append("older_direct_holdings_omitted:" + current)
        if not node_period or (period is not None and node_period != period):
            issues.append("missing_or_mismatched_period:" + current)
            return
        securities, children = node.get("securities", []), node.get("children", [])
        combined = [float(r["nav_weight"]) for r in securities + children]
        if any(not math.isfinite(x) or x < 0 for x in combined) or sum(combined) > 1.0005:
            raise ValidationError("Look-through NAV weights exceed 100% or are invalid; do not normalize")
        for row in securities:
            paths.append({"security_id": row["security_id"], "name": row["name"], "kind": row["kind"],
                          "nav_weight": weight * row["nav_weight"], "path": trail + [current, row["security_id"]],
                          "as_of_date": node_period})
        for row in children:
            if row.get("weight_basis") != "NAV":
                raise ValidationError("Child fund weights must be NAV fractions, not total-asset percentages")
            visit(row["fund_id"], weight * row["nav_weight"], node_period, trail + [current], depth+1)
    visit(code, 1., None, [], 0)
    by_security = {}
    for row in paths:
        key = row["security_id"]
        if key not in by_security:
            by_security[key] = {k: row[k] for k in ("security_id", "name", "kind", "as_of_date")}
            by_security[key]["nav_weight"] = 0.
        by_security[key]["nav_weight"] += row["nav_weight"]
    resolved = sum(r["nav_weight"] for r in paths)
    if resolved > 1.0005:
        raise ValidationError("Resolved exposure exceeds 100%")
    return {"fund_id": code, "resolved_nav_weight": resolved, "unresolved_nav_weight": max(0., 1-resolved),
            "securities": sorted(by_security.values(), key=lambda r: (-r["nav_weight"], r["security_id"])),
            "paths": paths, "issues": sorted(set(issues)),
            "interpretation": "disclosure-time partial NAV exposure; unknown cash, securities, derivatives and liabilities are not filled or renormalized"}


def portfolio_exposure(profiles, nodes, weights):
    funds = {code: expand_fund(code, profiles, nodes) for code in weights}
    # Disclosure periods are kept separate, even for identical security identifiers.
    combined = {}
    for code, fund in funds.items():
        for row in fund["securities"]:
            key = (row["security_id"], row["as_of_date"])
            item = combined.setdefault(key, {**row, "nav_weight": 0., "contributors": {}})
            contribution = weights[code] * row["nav_weight"]
            item["nav_weight"] += contribution
            item["contributors"][code] = contribution
    known = sum(row["nav_weight"] for row in combined.values())
    repeated = sum(sum(row["contributors"].values()) - max(row["contributors"].values()) for row in combined.values())
    return {"funds": funds, "resolved_portfolio_nav_weight": known,
            "unresolved_portfolio_nav_weight": max(0., 1-known),
            "repeated_disclosed_exposure_nav": repeated,
            "securities": sorted(combined.values(), key=lambda r: (-r["nav_weight"], r["security_id"])),
            "scope": "partial published NAV exposures, grouped by disclosure date; not live positions or a complete economic-risk decomposition"}
