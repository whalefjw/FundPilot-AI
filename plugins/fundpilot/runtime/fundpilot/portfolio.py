"""Initial allocation checks and a buy-and-hold index, not an optimizer."""

import math
from decimal import Decimal, ROUND_FLOOR

from .data import ASSET_CLASSES, FundSeries, validate_series
from .validation import ValidationError, mapping, number, required, text

WEIGHT_TOLERANCE = 1e-9


def validate_request(request):
    mapping(request, "request")
    if required(request, "schema_version") != "1.0":
        raise ValidationError("Unsupported request schema_version")
    text(required(request, "request_id"), "request_id")
    if required(request, "currency") != "CNY":
        raise ValidationError("Only CNY requests are implemented")
    if not isinstance(required(request, "is_fictional"), bool):
        raise ValidationError("is_fictional must be boolean")
    if required(request, "drawdown_threshold_is_future_guarantee") is not False:
        raise ValidationError("Historical drawdown cannot be a future guarantee")
    if required(request, "human_acceptance_required") is not True:
        raise ValidationError("Human acceptance is required")
    capital = number(required(request, "capital"), "capital", minimum=0.01)
    capital_decimal = Decimal(str(request["capital"]))
    if capital_decimal != capital_decimal.quantize(Decimal("0.01")):
        raise ValidationError("capital must use at most two decimal places")
    number(required(request, "investment_horizon_years"), "investment_horizon_years", minimum=0.01)
    text(required(request, "risk_preference"), "risk_preference")
    reserve = number(required(request, "liquidity_reserve_ratio"), "liquidity_reserve_ratio", 0, 1)
    number(required(request, "historical_drawdown_review_threshold"), "drawdown threshold", 0, 1)
    constraints = mapping(required(request, "constraints"), "constraints")
    supported = {"public_mutual_funds_only", "allow_leverage", "allow_short_selling", "max_single_fund_weight"}
    if set(constraints) != supported:
        raise ValidationError("Missing or unsupported constraint; cannot silently ignore it")
    if constraints["public_mutual_funds_only"] is not True:
        raise ValidationError("Only public funds are supported")
    if constraints["allow_leverage"] is not False or constraints["allow_short_selling"] is not False:
        raise ValidationError("Leverage and short selling are not supported")
    maximum = number(constraints["max_single_fund_weight"], "max_single_fund_weight", 0, 1)
    if maximum == 0:
        raise ValidationError("max_single_fund_weight must be positive")
    targets = mapping(required(request, "illustrative_asset_class_targets"), "asset targets")
    if set(targets) != ASSET_CLASSES:
        raise ValidationError("Targets must explicitly include each supported asset class")
    for asset, weight in targets.items():
        number(weight, f"target {asset}", 0, 1)
    if not math.isclose(math.fsum(targets.values()), 1, rel_tol=0, abs_tol=WEIGHT_TOLERANCE):
        raise ValidationError("Asset target weights must sum to 1")
    if targets["cash"] + WEIGHT_TOLERANCE < reserve:
        raise ValidationError("Cash target does not cover initial liquidity reserve")
    return capital


def validate_weights(weights, maximum=1.0):
    mapping(weights, "weights")
    if not weights:
        raise ValidationError("Portfolio cannot be empty")
    maximum = number(maximum, "maximum", 0, 1)
    for fund_id, weight in weights.items():
        text(fund_id, "fund_id")
        value = number(weight, f"weight {fund_id}", 0, 1)
        if value > maximum + WEIGHT_TOLERANCE:
            raise ValidationError(f"{fund_id}: exceeds max_single_fund_weight")
    if not math.isclose(math.fsum(weights.values()), 1, rel_tol=0, abs_tol=WEIGHT_TOLERANCE):
        raise ValidationError("Portfolio weights must sum to 1")


def allocate_cents(capital, weights):
    """Largest remainders conserve the initial budget exactly, even for odd cents."""
    number(capital, "capital", minimum=0.01)
    amount = Decimal(str(capital)) * 100
    if amount != amount.to_integral_value():
        raise ValidationError("capital must use at most two decimal places")
    validate_weights(weights)
    total_cents = int(amount)
    decimal_weights = {key: Decimal(str(weight)) for key, weight in weights.items()}
    total = sum(decimal_weights.values())
    exact = {key: total_cents * weight / total for key, weight in decimal_weights.items()}
    cents = {key: int(value.to_integral_value(rounding=ROUND_FLOOR)) for key, value in exact.items()}
    priority = sorted(exact, key=lambda key: (-(exact[key] - cents[key]), key))
    for key in priority[:total_cents - sum(cents.values())]:
        cents[key] += 1
    return cents


def validate_candidate(request, candidate, dataset):
    validate_request(request)
    mapping(candidate, "candidate")
    if required(candidate, "schema_version") != "1.0":
        raise ValidationError("Unsupported candidate schema_version")
    if required(candidate, "request_id") != request["request_id"]:
        raise ValidationError("Candidate belongs to another request")
    if required(candidate, "strategy") != "buy_and_hold":
        raise ValidationError("Only buy_and_hold is implemented")
    weights = mapping(required(candidate, "weights"), "weights")
    validate_weights(weights, request["constraints"]["max_single_fund_weight"])
    class_weights = {asset: 0.0 for asset in ASSET_CLASSES}
    for fund_id, weight in weights.items():
        if fund_id not in dataset.funds:
            raise ValidationError(f"Unknown portfolio fund: {fund_id}")
        fund = dataset.funds[fund_id]
        if fund["is_public_fund"] is not True:
            raise ValidationError(f"{fund_id}: not a public fund")
        if fund["asset_class"] not in class_weights:
            raise ValidationError("Research-only fund category needs an approved allocation policy")
        class_weights[fund["asset_class"]] += weight
    targets = request["illustrative_asset_class_targets"]
    for asset, target in targets.items():
        if not math.isclose(class_weights[asset], target, rel_tol=0, abs_tol=WEIGHT_TOLERANCE):
            raise ValidationError(f"{asset}: allocation differs from declared target")
    if class_weights["cash"] + WEIGHT_TOLERANCE < request["liquidity_reserve_ratio"]:
        raise ValidationError("Cash allocation does not cover the initial reserve")
    return class_weights


def buy_and_hold(series, weights):
    validate_weights(weights)
    selected = []
    for fund_id in weights:
        if fund_id not in series:
            raise ValidationError(f"Missing series: {fund_id}")
        item = series[fund_id]
        validate_series(item)
        selected.append(item)
    dates = selected[0].dates
    if any(item.dates != dates for item in selected):
        raise ValidationError("Portfolio calendars differ; no implicit filling/intersection")
    total_weight = math.fsum(weights.values())
    values = tuple(math.fsum(weights[item.fund_id] / total_weight * item.values[index] / item.values[0]
                             for item in selected) for index in range(len(dates)))
    result = FundSeries("PORTFOLIO", dates, values)
    validate_series(result)
    return result
