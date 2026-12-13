"""Second published THS endpoint, same board and 01 close, only for missing years."""

import argparse
import time
from pathlib import Path
from collect_backtest_sectors import parse, SnapshotClient, dump_json, json

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    base = args.out
    if (base / "sealed.json").exists():
        raise ValueError("Already sealed")
    client = SnapshotClient(base / "v6", minimum_interval=1)
    for year in (2025, 2024, 2023, 2022):
        gap = base / f"gaps-{year}.json"
        for _ in range(120):
            if gap.exists():
                break
            time.sleep(2)
        errors = {}
        for code in ["881121"] + [
            k.split("-")[0] for k in json.loads(gap.read_bytes()) if not k.startswith("881121-")
        ]:
            key = f"{code}-{year}"
            try:
                text = client.text(
                    key,
                    f"https://d.10jqka.com.cn/v6/line/bk_{code}/01/{year}.js",
                    headers={"Referer": "https://q.10jqka.com.cn/"},
                )
                table = parse(text.replace("quotebridge_v6_", "quotebridge_v4_", 1), code, year)
                if not table:
                    raise ValueError("Empty")
                orig = base / "ths" / (key + ".raw")
                if orig.exists():
                    reference = parse(orig.read_text(encoding="utf8"), code, year)
                    if reference != table:
                        raise AssertionError("Mismatched endpoint versions")
            except AssertionError:
                raise
            except Exception as exc:
                if "cooling down" in str(exc):
                    raise
                errors[key] = type(exc).__name__
        dump_json(base / f"missing-{year}.json", errors)
        print(year, errors, flush=True)
