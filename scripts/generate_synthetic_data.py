"""Reproduce a deterministic, clearly fictional dataset without network access."""

import csv
import json
import math
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    dates = []
    day = date(2024, 1, 2)
    while len(dates) < 253:
        if day.weekday() < 5:
            dates.append(day.isoformat())
        day += timedelta(days=1)
    specs = [
        ("SYN_EQ_A", "虚构国内权益 A", "domestic_equity", 0.00030, 0.012, 0.0),
        ("SYN_EQ_B", "虚构国内权益 B", "domestic_equity", 0.00025, 0.009, 1.2),
        ("SYN_BOND_A", "虚构债券 A", "bond", 0.00010, 0.0006, 0.5),
        ("SYN_BOND_B", "虚构债券 B", "bond", 0.00008, 0.0008, 2.0),
        ("SYN_OVERSEAS", "虚构海外权益", "overseas_equity", 0.00020, 0.010, 2.5),
        ("SYN_GOLD", "虚构黄金", "gold", 0.00015, 0.008, 3.5),
        ("SYN_CASH", "虚构现金类", "cash", 0.00005, 0.0, 0.0),
    ]
    funds = []
    with (output / "values.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["fund_id", "date", "value"])
        for fund_id, name, asset, drift, amplitude, phase in specs:
            funds.append({"fund_id": fund_id, "name": name, "asset_class": asset, "is_public_fund": True})
            value = 100.0
            for index, day in enumerate(dates):
                if index:
                    daily_return = drift + amplitude * math.sin(index * 0.23 + phase)
                    if 85 <= index <= 94 and asset in {"domestic_equity", "overseas_equity", "gold"}:
                        daily_return -= 0.012
                    value *= 1 + daily_return
                writer.writerow([fund_id, day, f"{value:.10f}"])
    manifest = {
        "schema_version": "1.0", "data_kind": "synthetic",
        "source": "scripts/generate_synthetic_data.py; deterministic fictional fixture v1",
        "series_kind": "total_return_index", "currency": "CNY", "frequency": "daily",
        "periods_per_year": 252, "fee_treatment": "synthetic_no_fees",
        "calendar_note": "Weekdays only, NOT an exchange holiday calendar; all funds use this same grid.",
        "as_of_date": dates[-1], "values_file": "values.csv", "expected_dates": dates, "funds": funds,
    }
    with (output / "manifest.json").open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return len(funds), len(dates)


if __name__ == "__main__":
    funds, observations = generate(ROOT / "data/synthetic")
    print(f"Generated SYNTHETIC fixture: {funds} funds x {observations} observations. Not market data.")
