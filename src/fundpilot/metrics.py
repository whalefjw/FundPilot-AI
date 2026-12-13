"""Exact documented formulas; no model calls or implicit dividend assumptions."""

import math
from statistics import stdev

from .data import validate_series
from .validation import ValidationError


def summarize(series, periods_per_year=252):
    validate_series(series)
    if isinstance(periods_per_year, bool) or not isinstance(periods_per_year, int) or periods_per_year <= 0:
        raise ValidationError("periods_per_year must be a positive integer")
    returns = [current / previous - 1
               for previous, current in zip(series.values, series.values[1:])]
    if any(not math.isfinite(value) for value in returns):
        raise ValidationError("Non-finite calculated return")
    peak = series.values[0]
    max_drawdown = 0.0
    for value in series.values:
        peak = max(peak, value)
        max_drawdown = max(max_drawdown, 1 - value / peak)
    elapsed_days = (series.dates[-1] - series.dates[0]).days
    growth = math.log(series.values[-1] / series.values[0]) * 365 / elapsed_days
    result = {
        "start_date": series.dates[0].isoformat(),
        "end_date": series.dates[-1].isoformat(),
        "observations": len(series.values),
        "return_periods": len(returns),
        "cumulative_return": series.values[-1] / series.values[0] - 1,
        "annualized_return": math.expm1(growth) if growth < 709 else None,
        "annualized_volatility": stdev(returns) * math.sqrt(periods_per_year),
        "max_drawdown": max_drawdown,
        "periods_per_year": periods_per_year,
    }
    if any(isinstance(value, float) and not math.isfinite(value) for value in result.values()):
        raise ValidationError("Non-finite metric; input magnitudes are not supported")
    return result
