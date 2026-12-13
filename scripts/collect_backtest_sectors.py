"""Cache THS historical closes by classification code and year, without evaluating scripts."""

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fundpilot.sources import SnapshotClient, dump_json


def parse(raw, code, year):
    prefix = f"quotebridge_v4_line_bk_{code}_01_{year}("
    if not raw.strip().startswith(prefix):
        raise ValueError("Unexpected response")
    data = json.JSONDecoder().raw_decode(raw.strip()[len(prefix) :])[0]
    out = {}
    for line in data["data"].split(";"):
        if not line:
            continue
        fields = line.split(",")
        stamp = datetime.strptime(fields[0], "%Y%m%d").date().isoformat()
        close = float(fields[4])
        if stamp[:4] != str(year) or stamp in out or not math.isfinite(close) or close <= 0:
            raise ValueError("Unexpected date or price")
        out[stamp] = close
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (args.out / "sealed.json").exists():
        raise ValueError("Use a fresh output directory")
    client = SnapshotClient(args.out / "ths", minimum_interval=0.8)
    catalogue = json.loads((args.snapshot / "sector-catalogue.json").read_bytes())
    for y in (2025, 2024, 2023, 2022):
        failures = {}
        for i, item in enumerate(catalogue, 1):
            code = item["code"]
            key = f"{code}-{y}"
            try:
                raw = client.text(
                    key,
                    f"https://d.10jqka.com.cn/v4/line/bk_{code}/01/{y}.js",
                    headers={"Referer": "https://q.10jqka.com.cn/"},
                )
                if not parse(raw, code, y):
                    failures[key] = "empty"
            except Exception as exc:
                failures[key] = type(exc).__name__
                if "cooling down" in str(exc):
                    raise
            if i % 15 == 0:
                print(y, i, len(failures), flush=True)
        dump_json(args.out / f"gaps-{y}.json", failures)
