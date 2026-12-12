"""Frozen chart data computed from the same verified series as research facts."""

import re

from .data import FundSeries
from .decision_analysis import fund_file
from .lookthrough import expand_fund, portfolio_exposure
from .metrics import summarize
from .portfolio import buy_and_hold, allocate_cents


def build_presentation(dataset, profiles, weights, trading, nodes, catalogue, calculations, rotation):
    strategy = buy_and_hold(dataset.series, weights)
    blocked = {code for code in weights if trading[code]["subscription_status"] != "open"}
    cash = sum(weights[code] for code in blocked)
    values = tuple(cash + sum(weight * dataset.series[code].values[i] / dataset.series[code].values[0]
                             for code, weight in weights.items() if code not in blocked)
                   for i in range(len(strategy.dates)))
    temporary = FundSeries("temporary_cash", strategy.dates, values)
    def path(series):
        peak = series.values[0]
        drawdowns = []
        for value in series.values:
            peak = max(peak, value)
            drawdowns.append(value / peak - 1)
        return {"wealth": [value / series.values[0] * 100 for value in series.values],
                "drawdown": drawdowns, "metrics": summarize(series, dataset.manifest["periods_per_year"])}
    funds = []
    for code, profile in sorted(profiles.items()):
        def rate(key):
            found = re.search(r"([\d.]+)%", str(profile["profile"].get(key, "")))
            return float(found.group(1))/100 if found else None
        fees = [rate(k) for k in ("管理费率", "托管费率", "销售服务费率")]
        funds.append({"fund_id": code, "name": profile["name"], "asset_class": profile["asset_class"],
                      "peer_group": profile["peer_group"], "metrics": calculations["fund_metrics"][code],
                      "annual_recurring_fee": sum(fees) if all(v is not None for v in fees) else None,
                      "source_type": profile["profile"].get("基金类型"), "subscription": trading[code],
                      "source_url": profile["source_url"], "lookthrough": expand_fund(code, profiles, nodes),
                      "file": fund_file(profile, dataset.series[code], nodes.get(code, {}), dataset.manifest_path.parent)})
    targets = [{"fund_id": code, "name": profiles[code]["name"], "asset_class": profiles[code]["asset_class"],
                "weight": weight, "budget_cents": calculations["initial_budget_cents"][code],
                "blocked": code in blocked} for code, weight in weights.items()]
    current = [row for row in targets if not row["blocked"]]
    if blocked:
        current += [{"fund_id": "UNINVESTED_CASH", "name": "待确认用途的客户现金", "asset_class": "uninvested_cash",
                     "weight": cash, "budget_cents": sum(row["budget_cents"] for row in targets if row["blocked"]), "blocked": False}]
    return {"dates": [day.isoformat() for day in strategy.dates], "paths": {"strategy": path(strategy), "temporary": path(temporary)},
            "allocations": {"strategy": targets, "temporary": current}, "funds": funds,
            "catalogue": catalogue["rows"], "portfolio_exposure": portfolio_exposure(profiles, nodes, weights),
            "lookthrough_sources": [node["source"] for node in nodes.values() if "source" in node],
            "node_names": {code: node.get("name", code) for code, node in nodes.items()},
            "rotation": rotation, "notes": "No live requests from the report; scenario cash earns zero and no transaction costs are included."}
