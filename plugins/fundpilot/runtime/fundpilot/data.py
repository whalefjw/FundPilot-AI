"""Read explicit calendars and total-return indices, never raw NAV by accident."""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple
from datetime import date

from .validation import ValidationError, iso_date, load_json, mapping, number, required, text

ASSET_CLASSES = {"domestic_equity", "bond", "overseas_equity", "gold", "cash"}
RESEARCH_ASSET_CLASSES = ASSET_CLASSES | {"mixed"}


@dataclass(frozen=True)
class FundSeries:
    fund_id: str
    dates: Tuple[date, ...]
    values: Tuple[float, ...]


@dataclass(frozen=True)
class Dataset:
    manifest: dict
    funds: Dict[str, dict]
    series: Dict[str, FundSeries]
    manifest_path: Path
    values_path: Path


def validate_series(series):
    if len(series.dates) != len(series.values) or len(series.values) < 3:
        raise ValidationError(f"{series.fund_id}: need >= 3 dated observations")
    if any(not isinstance(day, date) for day in series.dates):
        raise ValidationError(f"{series.fund_id}: invalid dates")
    if any(left >= right for left, right in zip(series.dates, series.dates[1:])):
        raise ValidationError(f"{series.fund_id}: dates must increase without duplicates")
    for value in series.values:
        if number(value, series.fund_id, minimum=0) == 0:
            raise ValidationError(f"{series.fund_id}: values must be positive")


def load_dataset(manifest_path):
    manifest_path = Path(manifest_path).resolve()
    manifest = load_json(manifest_path)
    if required(manifest, "schema_version") != "1.0":
        raise ValidationError("Unsupported dataset schema_version")
    kind = required(manifest, "data_kind")
    if kind == "real":
        from .real_data import verify_snapshot
        verify_snapshot(manifest_path.parent)
    elif kind != "synthetic":
        raise ValidationError("Unsupported data_kind")
    if required(manifest, "series_kind") != "total_return_index":
        raise ValidationError("Require total_return_index; raw/cumulative NAV is not supported")
    if required(manifest, "frequency") != "daily":
        raise ValidationError("Only daily valuation frequency is implemented")
    if required(manifest, "currency") != "CNY":
        raise ValidationError("Only CNY-denominated indices are implemented")
    expected_fees = "synthetic_no_fees" if kind == "synthetic" else "operating_fees_embedded_trading_costs_excluded"
    if required(manifest, "fee_treatment") != expected_fees:
        raise ValidationError("Fee treatment must match the declared data provenance")
    text(required(manifest, "source"), "source")
    as_of = iso_date(required(manifest, "as_of_date"), "as_of_date")
    raw_dates = required(manifest, "expected_dates")
    if not isinstance(raw_dates, list) or len(raw_dates) < 3:
        raise ValidationError("expected_dates: need >= 3 dates")
    dates = tuple(iso_date(day, "expected_dates") for day in raw_dates)
    if any(a >= b for a, b in zip(dates, dates[1:])):
        raise ValidationError("expected_dates: dates must be unique and increasing")
    # The snapshot is a declared historical window, not a claim of being current today.
    if dates[-1] != as_of:
        raise ValidationError("Calendar must end at the declared as_of_date")
    periods = required(manifest, "periods_per_year")
    if isinstance(periods, bool) or not isinstance(periods, int) or periods <= 0:
        raise ValidationError("periods_per_year: expected positive integer")
    raw_funds = required(manifest, "funds")
    if not isinstance(raw_funds, list) or not raw_funds:
        raise ValidationError("funds: expected nonempty list")
    funds = {}
    for raw in raw_funds:
        fund = mapping(raw, "fund")
        fund_id = text(required(fund, "fund_id"), "fund_id")
        if fund_id in funds:
            raise ValidationError(f"Duplicate fund_id: {fund_id}")
        text(required(fund, "name"), "name")
        if text(required(fund, "asset_class"), "asset_class") not in RESEARCH_ASSET_CLASSES:
            raise ValidationError(f"{fund_id}: unsupported asset_class")
        if required(fund, "is_public_fund") is not True:
            raise ValidationError(f"{fund_id}: not a public-fund fixture")
        funds[fund_id] = fund
    relative_path = Path(text(required(manifest, "values_file"), "values_file"))
    values_path = (manifest_path.parent / relative_path).resolve()
    try:
        values_path.relative_to(manifest_path.parent)
    except ValueError:
        raise ValidationError("values_file must remain inside the dataset directory") from None
    observations = {fund_id: [] for fund_id in funds}
    with values_path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["fund_id", "date", "value"]:
            raise ValidationError("CSV header must be fund_id,date,value")
        for line, row in enumerate(reader, start=2):
            if None in row or any(value is None or value == "" for value in row.values()):
                raise ValidationError(f"CSV line {line}: missing or extra fields")
            fund_id = row["fund_id"]
            if fund_id not in funds:
                raise ValidationError(f"CSV line {line}: unknown fund_id {fund_id}")
            try:
                value = float(row["value"])
            except ValueError:
                raise ValidationError(f"CSV line {line}: invalid value") from None
            observations[fund_id].append((iso_date(row["date"], f"line {line}"), value))
    series = {}
    for fund_id, rows in observations.items():
        item = FundSeries(fund_id, tuple(day for day, _ in rows),
                          tuple(value for _, value in rows))
        validate_series(item)
        if item.dates != dates:
            raise ValidationError(f"{fund_id}: missing/extra dates relative to calendar; no filling")
        series[fund_id] = item
    return Dataset(manifest, funds, series, manifest_path, values_path)
