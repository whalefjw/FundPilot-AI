"""Real-data facts and transparent, bounded allocation candidates."""

import json
import math
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .execution import build_execution
from .account import balance_sheet, choose_template, topups
from .cli import analyze, sha256
from .data import FundSeries, load_dataset
from .decision_analysis import equity_to_bonds, quarter_peers, sector_connections
from .diagnostics import correlation_matrix, holding_overlap, trading_disclosure
from .lookthrough import portfolio_exposure, expand_fund
from .metrics import summarize
from .investor_decision import investor_evidence
from .career import attach_careers
from .portfolio import validate_request, validate_weights
from .real_data import verify_snapshot
from .research import canonical_hash
from .rotation import sector_rotation
from .sources import dump_json
from .validation import ValidationError, load_json, number

POLICIES = {
    "conservative": {"domestic_equity": .10, "bond": .65, "overseas_equity": .05, "gold": .05, "cash": .15},
    "moderate": {"domestic_equity": .30, "bond": .40, "overseas_equity": .15, "gold": .10, "cash": .05},
    "growth": {"domestic_equity": .50, "bond": .20, "overseas_equity": .20, "gold": .05, "cash": .05},
}
CORE_PEERS = {"csi300", "policy_bank_1_3y", "policy_bank_7_10y", "sp500", "gold", "money_market"}


def normalize_request(intake, tier=None):
    account = None
    if "account" in intake:
        account = balance_sheet({k:v for k,v in intake.items() if k!="strategy_adoption"})
        intake = dict(intake, capital=account["capital"]/100, liquidity_reserve_ratio=0,
                      historical_drawdown_review_threshold=account["loss_budget"]/account["capital"])
    elif any(field in intake for field in ("holdings","total_assets","liabilities","cash","loss_budget")):
        raise ValidationError("资产及持仓须完整填写到 account，不可忽略持仓")
    if intake.get("unsupported_constraints"):
        raise ValidationError("Unsupported client constraints must be resolved, not silently ignored")
    required = ("capital", "investment_horizon_years", "risk_preference", "liquidity_reserve_ratio",
                "historical_drawdown_review_threshold", "original_request_text")
    missing = [key for key in required if intake.get(key) is None]
    if missing:
        raise ValidationError("Missing client input: " + ", ".join(missing))
    risk = intake["risk_preference"]
    if risk not in POLICIES:
        raise ValidationError("Unknown risk profile; ask the client rather than infer it")
    if "is_fictional" in intake and not isinstance(intake["is_fictional"], bool):
        raise ValidationError("is_fictional must be a boolean")
    effective = tier or (account["horizon_tier"] if account else risk)
    targets = dict(POLICIES[effective])
    reserve = float(intake["liquidity_reserve_ratio"])
    if not 0 <= reserve < 1:
        raise ValidationError("Liquidity reserve must be in [0,1)")
    if reserve > targets["cash"]:
        scale = (1 - reserve) / (1 - targets["cash"])
        targets = {key: (reserve if key == "cash" else value * scale) for key, value in targets.items()}
    excluded = set(intake.get("excluded_asset_classes", []))
    if excluded:
        if excluded - set(targets) or "cash" in excluded:
            raise ValidationError("Unsupported exclusion or no feasible cash reserve")
        remainder = sum(targets[key] for key in excluded)
        for key in excluded:
            targets[key] = 0
        eligible = [key for key in ("bond", "cash") if key not in excluded]
        for key in eligible:
            targets[key] += remainder / len(eligible)
    request = {"schema_version": "1.0", "request_id": intake.get("request_id", "client-command"),
               "is_fictional": bool(intake.get("is_fictional", False)), "currency": "CNY",
               **{key: intake[key] for key in required if key != "original_request_text"},
               "drawdown_threshold_is_future_guarantee": False, "human_acceptance_required": True,
               "illustrative_asset_class_targets": targets,
               "constraints": {"public_mutual_funds_only": True, "allow_leverage": False,
                               "allow_short_selling": False,
                               "max_single_fund_weight": intake.get("max_single_fund_weight", .30)},
               "policy": "disclosed strategic template; no tactical sector tilt or return guarantee",
               "original_request_text": intake["original_request_text"]}
    for key in ("sector_budget_ratio","sector_loss_budget_ratio"):
        if key in intake and intake[key] is not None:
            request[key] = number(intake[key],key,0,1)
    if "strategy_adoption" in intake:
        request["strategy_adoption"] = intake["strategy_adoption"]
    if intake.get("exchange_etf_access") is not None:
        if not isinstance(intake["exchange_etf_access"], bool):
            raise ValidationError("exchange_etf_access must be a boolean")
        request["exchange_etf_access"] = intake["exchange_etf_access"]
    if "focus_fund_codes" in intake:
        if not isinstance(intake["focus_fund_codes"], list) or any(not isinstance(code,str) or not re.fullmatch(r"\d{6}",code) for code in intake["focus_fund_codes"]):
            raise ValidationError("Focus funds must be a list of six-digit code strings")
        request["focus_fund_codes"] = intake["focus_fund_codes"]
    if account:
        request.update(account_cents=account, effective_risk=effective)
    validate_request(request)
    return request


def fee_rate(raw):
    match = re.search(r"([\d.]+)%", str(raw))
    return float(match.group(1)) / 100 if match else None


def candidate_for(dataset, profiles, request):
    weights = {}
    choices = []
    rankings = {}
    maximum = request["constraints"]["max_single_fund_weight"]
    for asset, target in request["illustrative_asset_class_targets"].items():
        if target == 0:
            continue
        eligible = []
        for code, profile in profiles.items():
            if profile["asset_class"] != asset or profile["peer_group"] not in CORE_PEERS:
                continue
            if request["investment_horizon_years"] < 3 and profile["peer_group"] == "policy_bank_7_10y":
                continue
            fees = [fee_rate(profile["profile"].get(key)) for key in ("管理费率", "托管费率", "销售服务费率")]
            if any(value is None for value in fees):
                continue
            volatility = summarize(dataset.series[code])["annualized_volatility"]
            eligible.append((sum(fees), volatility, code))
        count = max(1, math.ceil((target - 1e-10) / maximum))
        if len(eligible) < count:
            raise ValidationError(f"Insufficient eligible real funds for {asset} at the single-fund cap")
        ranked = sorted(eligible)
        rankings[asset] = [code for fees, volatility, code in ranked]
        for fees, volatility, code in ranked[:count]:
            weights[code] = target / count
            choices.append({"fund_id": code, "asset_class": asset, "disclosed_annual_fee_sum": fees,
                            "selection_rule": "lower disclosed recurring fees, then lower observed volatility; no alpha claim"})
    validate_weights(weights, maximum)
    return {"schema_version": "1.0", "request_id": request["request_id"], "strategy": "buy_and_hold",
            "weights": weights, "selection_evidence": choices, "eligible_by_asset": rankings}


def prepare_real(snapshot, run_dir, intake):
    snapshot, run_dir = Path(snapshot).resolve(), Path(run_dir)
    seal = verify_snapshot(snapshot)
    request = normalize_request(intake)
    dataset = load_dataset(snapshot / "manifest.json")
    research_day = datetime.now(timezone(timedelta(hours=8))).date()
    if not 0 <= (research_day - date.fromisoformat(dataset.manifest["as_of_date"])).days <= 7:
        raise ValidationError("Real NAV snapshot is stale or future-dated; collect a new snapshot")
    profiles = {file.stem: load_json(file) for file in (snapshot / "funds").glob("*.json")}
    if "account_cents" in request:
        request, candidate = choose_template(dataset, profiles, request, intake, normalize_request, candidate_for)
    else:
        candidate = candidate_for(dataset, profiles, request)
    dump_json(run_dir / "normalized-request.json", request)
    dump_json(run_dir / "candidate.json", candidate)
    calculations, _ = analyze(run_dir / "normalized-request.json", run_dir / "candidate.json", snapshot / "manifest.json")
    rotation = sector_rotation(snapshot / "market.json")
    macro = load_json(snapshot / "macro.json")
    shortlist = set(candidate["weights"]) | ({"000051", "110020", "000961", "003358", "006484", "006409", "006491", "050025", "270042", "000216", "002610", "000198", "001630", "110022", "161725", "005827", "163406"} & set(profiles))
    focus = intake.get("focus_fund_codes", [])
    if not isinstance(focus, list) or any(code not in profiles for code in focus):
        raise ValidationError("Requested focus fund is outside the validated pool; collect its data before research")
    shortlist.update(focus)
    if len(shortlist) > 25:
        raise ValidationError("Too many detailed focus funds for one review; split the research request")
    facts = {}
    for code, metrics in calculations["fund_metrics"].items():
        profile = profiles[code]
        if code not in shortlist:
            facts[f"fund.{code}.screening"] = {"name": profile["name"], "asset_class": profile["asset_class"],
                "peer_group": profile["peer_group"], "metrics": metrics,
                "fees": {key: profile["profile"].get(key) for key in ("管理费率", "托管费率", "销售服务费率")},
                "scope": "screening metrics only; no individual manager/holdings assessment in this model packet"}
            continue
        for key, value in metrics.items():
            facts[f"fund.{code}.{key}"] = value
        for key in ("name", "asset_class", "peer_group", "holdings_scope"):
            facts[f"fund.{code}.{key}"] = profile[key]
        for label, source_key in (("management_fee", "管理费率"), ("custody_fee", "托管费率"), ("service_fee", "销售服务费率")):
            facts[f"fund.{code}.{label}"] = profile["profile"].get(source_key)
        facts[f"fund.{code}.profile"] = profile["profile"]
        facts[f"fund.{code}.fee_schedule"] = profile["fee_tables"]
        facts[f"fund.{code}.manager_history"] = [table for table in profile["manager_tables"] if "基金经理" in table["columns"]]
        holdings = profile["reported_holdings"]
        if holdings:
            latest = max(str(row.get("季度", "")) for row in holdings)
            holdings = [row for row in holdings if str(row.get("季度", "")) == latest]
        facts[f"fund.{code}.published_holdings"] = holdings[:10]
        allocation = profile["reported_industry_allocation"]
        if allocation:
            latest = max(str(row.get("截止时间", "")) for row in allocation)
            allocation = [row for row in allocation if str(row.get("截止时间", "")) == latest]
        facts[f"fund.{code}.published_industry_allocation"] = allocation
        facts[f"fund.{code}.return_method"] = profile["return_method"]
    for key, value in calculations["portfolio_metrics"].items():
        facts[f"portfolio.{key}"] = value
    facts["portfolio.weights"] = candidate["weights"]
    facts["portfolio.selection_rule"] = candidate["selection_evidence"]
    facts["portfolio.asset_class_weights"] = calculations["initial_asset_class_weights"]
    facts["portfolio.initial_budget_cents"] = calculations["initial_budget_cents"]
    facts["portfolio.observed_return_correlations"] = correlation_matrix({code: dataset.series[code] for code in sorted(shortlist)})
    facts["portfolio.disclosed_holding_overlap"] = holding_overlap({code: profiles[code] for code in sorted(shortlist)}, candidate["weights"])
    trading = {code: trading_disclosure(snapshot, code) for code in profiles}
    for code, disclosure in trading.items():
        facts[f"fund.{code}.subscription_disclosure"] = disclosure
    barriers = {code: trading[code] for code in candidate["weights"] if trading[code]["subscription_status"] != "open"}
    facts["portfolio.execution_conditions"] = {"candidate_kind": "strategic research allocation; not an executable order",
        "barriers": barriers, "affected_target_weight": sum(candidate["weights"][code] for code in barriers),
        "action": "Do not subscribe to suspended funds or assume quotas allow target budgets; keep affected funds as uninvested client cash pending a newly reviewed feasible alternative or verified reopening. No automatic replacement."}
    nodes = load_json(snapshot / "lookthrough.json")["nodes"] if (snapshot / "lookthrough.json").exists() else {}
    exposure = portfolio_exposure(profiles, nodes, candidate["weights"])
    facts["portfolio.lookthrough"] = {key: value for key, value in exposure.items() if key != "funds"}
    for code in sorted(shortlist):
        expanded = expand_fund(code, profiles, nodes)
        facts[f"fund.{code}.lookthrough"] = {key: value for key, value in expanded.items() if key != "paths"}
    catalogue = load_json(snapshot / "fund-catalogue.json") if (snapshot / "fund-catalogue.json").exists() else {"rows": []}
    facts["scope.coverage"] = {"catalogue_entries": len(catalogue["rows"]), "validated_funds": len(profiles),
        "detailed_review_fund_ids": sorted(shortlist), "policy": "catalogue entries include share classes; strategic core uses CSI300, policy-bank bonds, S&P500, gold and money market. Nasdaq100 and other thematic, enhanced or mixed peers are comparisons/watchlist, not automatic replacements for a cheaper fee."}
    facts["scope.unavailable_fund_disclosures"] = {code: profile["unavailable_fields"] for code,profile in profiles.items() if profile.get("unavailable_fields")}
    from .presentation import build_presentation
    presentation = build_presentation(dataset, profiles, candidate["weights"], trading, nodes, catalogue, calculations, rotation)
    decision = investor_evidence(dataset,presentation,request,candidate["weights"],snapshot,research_day.isoformat())
    facts["investor.risk"] = decision["base_risk"]
    facts["investor.manager_records"] = {c:decision["managers"][c] for c in sorted(shortlist)}
    facts["investor.sector_etfs"] = decision["etfs"]
    facts["investor.industry_scenario"] = decision.get("scenario")
    facts["investor.discovery"] = decision.pop("discovery")
    if "timing" in decision:
        facts["market.timing"] = decision.pop("timing")
    facts["investor.market_entry"] = {k:v for k,v in decision.items() if k not in
                                      {"base_risk","managers","etfs","scenario"}}
    fund_rows = {row["fund_id"]: row for row in presentation["funds"]}
    for code, weight in candidate["weights"].items():
        fund = fund_rows[code]
        ranked = candidate["eligible_by_asset"][fund["asset_class"]]
        facts[f"fund.{code}.selection_comparison"] = {
            "rank_in_eligible_asset_bucket": ranked.index(code) + 1,
            "eligible_by_rule": ranked, "same_peer": [i for i in fund_rows if fund_rows[i]["peer_group"] == fund["peer_group"]],
            "technical": fund["file"]["technical"], "tracking_quarter": fund["file"]["tracking_quarter"],
            "return_contribution": weight * fund["metrics"]["cumulative_return"],
            "peers": [{"code": i, "fee": fund_rows[i]["annual_recurring_fee"],
                       "volatility": fund_rows[i]["metrics"]["annualized_volatility"],
                       "drawdown": fund_rows[i]["metrics"]["max_drawdown"],
                       "return": fund_rows[i]["metrics"]["cumulative_return"],
                       "peer_group": fund_rows[i]["peer_group"]} for i in ranked]}
    facts["portfolio.equity_to_bonds_scenario"] = equity_to_bonds(
        dataset, candidate["weights"], fund_rows, request["constraints"]["max_single_fund_weight"])
    facts["market.sector_fund_connections"] = sector_connections(presentation["funds"], rotation, candidate["weights"])
    facts["market.rank_comparison"] = {"prior_date": rotation["prior_rank_date"], "end_date": rotation["as_of_date"],
        "leaders_and_laggards": rotation["sectors"][:3] + rotation["sectors"][-3:],
        "all_shortlisted": [row for row in rotation["sectors"] if row["watchlist_eligible"]],
        "watchlist_count": sum(row["watchlist_eligible"] for row in rotation["sectors"])}
    facts["scope.published_peer_comparisons"] = quarter_peers(snapshot, min(dataset.manifest["as_of_date"],seal["collected_at_utc"][:10]))
    facts["portfolio.temporary_cash_metrics"] = presentation["paths"]["temporary"]["metrics"]
    facts["portfolio.temporary_cash_metrics"]["method"] = "current subscription barriers applied retrospectively; blocked allocations earn zero as uninvested cash; not actual historic client performance"
    for row in rotation["sectors"]:
        for key in ("relative_strength_score", "relative_momentum_63", "watchlist_eligible"):
            facts[f"sector.{row['sector_id']}.{key}"] = row[key]
    facts["market.industry_breadth_above_ma126"] = sum(row["above_ma_126"] for row in rotation["sectors"]) / len(rotation["sectors"])
    facts["market.sector_classification"] = "Tonghuashun; no mixing of Eastmoney or SW classifications"
    summary = load_json(snapshot / "industry-summary.json")
    breadth = []
    for row in summary["rows"]:
        up, down = row.get("上涨家数"), row.get("下跌家数")
        flow = row.get("净流入")
        breadth.append({"sector": row["板块"], "advancing_fraction": up / (up + down) if up is not None and down is not None and up + down else None,
                        "provider_net_flow_direction": "positive" if flow and flow > 0 else "negative" if flow and flow < 0 else "zero_or_unavailable"})
    facts["market.live_industry_breadth_and_flow"] = {"observed_at_utc": summary["observed_at_utc"],
        "timing": summary["timing"], "flow_semantics": summary["flow_semantics"],
        "coverage": len(breadth), "selection": "ten highest and ten lowest advancing fractions, full source retained",
        "rows": sorted(breadth, key=lambda row: row["advancing_fraction"] or 0, reverse=True)[:10]
                + sorted(breadth, key=lambda row: row["advancing_fraction"] or 0)[:10]}
    pdf = snapshot / "official/csi300-factsheet.pdf"
    extractor = shutil.which("pdftotext")
    if not extractor or not pdf.is_file():
        raise ValidationError("Official valuation factsheet and pdftotext are required; no fabricated valuation fallback")
    extracted = subprocess.run([extractor, "-layout", str(pdf), "-"], capture_output=True, check=True, timeout=20).stdout.decode("utf-8")
    dates = re.findall(r"(20\d{2})年(\d{1,2})月(\d{1,2})日", extracted)
    def field(label):
        match = re.search(label + r"\s+([\d.]+)", extracted)
        if not match:
            raise ValidationError("Official factsheet layout changed; valuation extraction needs review")
        return float(match.group(1))
    if not dates:
        raise ValidationError("Official valuation observation date missing")
    facts["market.csi300_official_monthly_valuation"] = {
        "as_of_date": max(f"{int(y):04d}-{int(m):02d}-{int(d):02d}" for y,m,d in dates),
        "pe_ttm": field("滚动市盈率"), "pb": field("市净率"), "dividend_yield": field("股息率") / 100,
        "source_url": "https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/000300factsheet.pdf",
        "source_sha256": sha256(pdf), "timing": "official month-end, not daily industry valuation"}
    for name, rows in macro.items():
        def period(row):
            value = row.get("TRADE_DATE", row.get("月份", row.get("日期", "")))
            numbers = re.findall(r"\d+", str(value))
            return tuple(int(number) for number in numbers[:3])
        ordered = sorted(rows, key=period, reverse=True)
        facts[f"macro.{name}.recent_source_rows"] = ordered[:3]
    if "account_cents" in request:
        facts["client.account"] = request["account_cents"]
        facts["client.topups"] = topups(request, presentation, dataset.series)
        facts["client.execution"] = build_execution(snapshot, research_day.isoformat(), facts, profiles, dataset.series)
        facts["portfolio.execution_conditions"]["action"] = (
            "Strategic barriers apply to new subscriptions only. Preserve holdings. client.topups is the ceiling only. Use client.execution for proposed first orders.")
    facts["client.request"] = request
    facts["scope.missing_data"] = ["customer_channel_specific_transaction_costs", "complete_ETF_lookthrough",
                                   "daily_industry_valuations_and_crowding", "historical_point_in_time_constituents"]
    if "market.timing" in facts:
        facts["scope.missing_data"][2]="exact_THS_index_valuation_history_and_crowding"
        facts["scope.disclosures"] = {"statement_basis":"Eastmoney PUBLISHNAME peers, not THS constituent lists",
            "source_refresh":load_json(snapshot/"snapshot-request.json").get("inherited_fields","none")
                if (snapshot/"snapshot-request.json").exists() else "unknown"}
    attach_careers(snapshot,research_day.isoformat(),dataset,presentation,candidate["weights"],facts)
    facts["scope.delivery"] = "REAL_DATA_RESEARCH_DRAFT; final suitability and human acceptance pending"
    facts["scope.sampling"] = {"alignment": dataset.manifest["alignment"],
                                "native_observation_counts": dataset.manifest["original_observation_counts"],
                                "warning": "QDII observation dates do not imply synchronous economic exposures"}
    evidence = {"schema_version": "1.0", "data_kind": "real", "as_of_date": max(seal["collected_at_utc"][:10], decision.get("retrieved",""),facts.get("career.scope",{}).get("as_of","")),
                "request": request, "calculations": calculations, "rotation": rotation, "facts": facts,
                "snapshot_sha256": sha256(snapshot / "sealed.json"),
                "presentation": presentation,
                "scope": f"current {len(profiles)}-fund universe, not whole-market fund selection or a historical strategy backtest"}
    evidence["evidence_sha256"] = canonical_hash(evidence)
    return evidence
