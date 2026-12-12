"""Transparent research signals, not a validated sector timing strategy."""

from .data import FundSeries, validate_series
from .validation import ValidationError, iso_date, load_json, mapping, required, text


def sector_rotation(path):
    data = load_json(path)
    kind = required(data, "data_kind")
    if kind == "real":
        from pathlib import Path
        from .real_data import verify_snapshot
        verify_snapshot(Path(path).parent)
    elif kind != "synthetic":
        raise ValidationError("Unsupported market provenance")
    if required(data, "series_kind") != ("price_index" if kind == "real" else "total_return_index"):
        raise ValidationError("Sector series_kind must match its declared provenance")
    as_of = iso_date(required(data, "as_of_date"), "as_of_date")
    dates = tuple(iso_date(day, "market dates") for day in required(data, "dates"))
    if len(dates) < 127 or dates[-1] != as_of:
        raise ValidationError("Rotation needs >=127 observations ending on as_of_date")
    benchmark = mapping(required(data, "benchmark"), "benchmark")
    bench = FundSeries(text(required(benchmark, "id"), "benchmark id"), dates,
                       tuple(required(benchmark, "values")))
    validate_series(bench)
    raw_sectors = required(data, "sectors")
    if not isinstance(raw_sectors, list) or len(raw_sectors) < 2:
        raise ValidationError("Need >=2 sectors for relative ranking")
    previous = []
    results = []
    seen = set()
    for raw in raw_sectors:
        item = mapping(raw, "sector")
        sector_id = text(required(item, "id"), "sector id")
        if sector_id in seen or sector_id == bench.fund_id:
            raise ValidationError("Duplicate sector/benchmark identity")
        seen.add(sector_id)
        series = FundSeries(sector_id, dates, tuple(required(item, "values")))
        validate_series(series)
        if len(series.values) != len(bench.values):
            raise ValidationError("Sector calendar is not aligned with benchmark")
        name = text(required(item, "name"), "sector name")
        for offset, rows in ((0, results), (21, previous)):
            end = len(dates) - offset
            if end < 127:
                continue
            record = {"sector_id": sector_id, "name": name}
            for window in (21, 63, 126):
                gain = series.values[end-1] / series.values[end-1-window] - 1
                base_gain = bench.values[end-1] / bench.values[end-1-window] - 1
                record[f"momentum_{window}"] = gain
                record[f"relative_momentum_{window}"] = gain - base_gain
            record["above_ma_126"] = series.values[end-1] > sum(series.values[end-126:end]) / 126
            record["watchlist_eligible"] = record["above_ma_126"] and record["relative_momentum_63"] > 0
            rows.append(record)
    results = rank_sectors(results)
    prior_ranks = {row["sector_id"]: index for index, row in enumerate(rank_sectors(previous), 1)}
    for rank, row in enumerate(results, 1):
        row["rank"] = rank
        row["prior_rank"] = prior_ranks.get(row["sector_id"])
    return {
        "data_kind": kind, "as_of_date": as_of.isoformat(), "series_kind": data["series_kind"],
        "benchmark_id": bench.fund_id, "prior_rank_date": dates[-22].isoformat() if previous else None,
        "method": "20% RS21 + 50% RS63 + 30% RS126 percentile; trend/RS63 watchlist filter",
        "limitations": ["Unvalidated project heuristic, not a forecast or a buy instruction.",
                        "Sector price signals do not establish fund holdings or forecast returns.",
                        "Signals are observed at the close; no same-close executable trading claim."],
        "sectors": results,
    }


def rank_sectors(rows):
    for record in rows:
        score = 0.0
        for window, weight in ((21, 0.2), (63, 0.5), (126, 0.3)):
            value = record[f"relative_momentum_{window}"]
            lower = sum(row[f"relative_momentum_{window}"] < value for row in rows)
            equal = sum(row[f"relative_momentum_{window}"] == value for row in rows)
            score += weight * 100 * (lower + (equal - 1) / 2) / (len(rows) - 1)
        record["relative_strength_score"] = score
    return sorted(rows, key=lambda row: (-row["relative_strength_score"], row["sector_id"]))
