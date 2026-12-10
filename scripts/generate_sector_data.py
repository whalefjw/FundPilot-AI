"""Synthetic sectors are separate from the existing step-2 fund fixture."""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate():
    manifest = json.loads((ROOT / "data/synthetic/manifest.json").read_text(encoding="utf-8"))
    dates = manifest["expected_dates"]
    def values(drift, amplitude, phase):
        result = [100.0]
        for i in range(1, len(dates)):
            result.append(round(result[-1] * (1 + drift + amplitude * math.sin(i * 0.17 + phase)), 10))
        return result
    data = {"data_kind": "synthetic", "series_kind": "total_return_index", "dates": dates,
            "as_of_date": dates[-1], "source": "scripts/generate_sector_data.py; FICTIONAL, not market data",
            "benchmark": {"id": "SYN_BROAD", "values": values(0.0001, 0.004, 0)},
            "sectors": [{"id": key, "name": name, "values": values(drift, amplitude, phase)}
                        for key, name, drift, amplitude, phase in (
                            ("SYN_TECH", "虚构科技板块", 0.0007, 0.008, 0.8),
                            ("SYN_CONSUMER", "虚构消费板块", -0.0001, 0.005, 1.8),
                            ("SYN_HEALTH", "虚构医药板块", 0.0003, 0.006, 3.0))]}
    with (ROOT / "data/synthetic/sectors.json").open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    generate()
    print("Generated FICTIONAL sector fixture, not a real sector view.")
