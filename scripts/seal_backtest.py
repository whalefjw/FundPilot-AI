"""Assemble a dated research panel. Do not interpolate missing industry histories."""

from pathlib import Path
from datetime import datetime, timedelta, timezone
import argparse
import json
import math
from collect_backtest_products import PROXIES, CORE
from collect_backtest_sectors import parse
from fundpilot.real_data import fund_index
from fundpilot.sources import js_json, dump_json
from fundpilot.cli import sha256


def read(p):
    return json.loads(p.read_bytes())


class Archived:
    def __init__(self, raw):
        self.raw = raw

    def text(self, key, url):
        return (self.raw / (key + ".raw")).read_text(encoding="utf-8-sig")


def series_map(rows, days):
    values = {r["date"][:10]: r["close"] for r in rows}
    return [values[d] for d in days]


def assemble(s, sup, out):
    if (out / "sealed.json").exists():
        raise ValueError("Use a new snapshot")
    bench = read(s / "benchmark.json")
    days = [r["date"][:10] for r in bench if "2021-11-01" <= r["date"][:10] <= "2026-12-10"]
    assert days == sorted(set(days))
    daily = set(read(s / "manifest.json")["expected_dates"])
    start = next(i for i, d in enumerate(days) if d >= "2023-01-01")
    assert set(days[start:]) <= daily
    panel = dict(
        days=days,
        start=start,
        csi=series_map(bench, days),
        sh=series_map(read(sup / "raw/shanghai-composite.normalized.json"), days),
        funds={},
        sectors={},
        etfs={},
        sources={},
    )
    source = Archived(s / "raw")
    for k in CORE:
        fund = read(s / "funds" / (k + ".json"))
        hist = fund["series"] if k == "000198" else fund_index(source, k, "2021-01-01", days[-1])[0]
        table = dict(hist)
        common = dict(fund["series"])
        status = read(out / "trading" / (k + ".json"))
        for d in days[start:]:
            assert math.isclose(
                table[d] / table[days[start]], common[d] / common[days[start]], rel_tol=1e-8
            )
            assert d in status
        panel["funds"][k] = dict(
            name=fund["name"],
            asset=fund["asset_class"],
            path=[table.get(d) for d in days],
            status=[status.get(d) for d in days],
        )
    market = read(s / "market.json")
    for sector in market["sectors"]:
        k = sector["id"].split("_")[-1]
        calendar = market["dates"]
        values = dict(zip(calendar, sector["values"]))
        sources = {}
        for year in range(2022, 2026):
            for endpoint in ("ths", "v6"):
                raw = out / endpoint / f"{k}-{year}.raw"
                if not raw.exists():
                    continue
                text = raw.read_text(encoding="utf-8-sig").replace(
                    "quotebridge_v6_", "quotebridge_v4_", 1
                )
                try:
                    rows = parse(text, k, year)
                except ValueError:
                    continue
                if rows:
                    values.update(rows)
                    sources[year] = endpoint
                    break
        panel["sectors"][sector["name"]] = [values.get(d) for d in days]
        panel["sources"][sector["name"]] = sources
    for k, theme in PROXIES.items():
        rec = read(out / "etfs" / (k + ".json"))
        raw = (sup if rec["reused"] else out / "etfs") / "raw" / f"nav-{k}.raw"
        chart = js_json(raw.read_text(encoding="utf8"), "Data_netWorthTrend")
        nav = {
            datetime.fromtimestamp(r["x"] / 1000, timezone(timedelta(hours=8)))
            .date()
            .isoformat(): r["y"]
            for r in chart
        }
        bars = {d: (price, amount) for d, price, amount in rec["bars"]}
        assert all(d in bars and bars[d][0] > 0 for d in days[start:])
        actions = {}
        for item in rec["actions"]:
            d = item["date"]
            if d not in days:
                continue
            if "new_units_per_old_unit" in item:
                # The registry reports the NAV conversion on D. The exchange trades old units
                # on D and shows the converted price on the following session.
                nxt = days[days.index(d) + 1]
                factor = item["new_units_per_old_unit"]
                if abs(bars[nxt][0] * factor / bars[d][0] - 1) > 0.16:
                    raise ValueError(f"Unreconciled ETF split {k} {d}")
                actions[nxt] = {"split": factor, "registered": d}
            else:
                actions[d] = {"dividend": item["cash_per_unit"]}
        price = [bars.get(d, (None, None))[0] for d in days]
        for i in range(start, len(days)):
            a = actions.get(days[i], {})
            assert (
                abs((price[i] * a.get("split", 1) + a.get("dividend", 0)) / price[i - 1] - 1) < 0.23
            ), (k, days[i])
        panel["etfs"][k] = dict(
            name=rec["profile"]["基金简称"],
            theme=theme,
            tracks=rec["profile"]["跟踪标的"],
            close=price,
            actions=actions,
            amount=[bars.get(d, (None, None))[1] for d in days],
            unit=[nav.get(d) for d in days],
            nav=list(map(dict(rec["nav"]).get, days)),
        )
    dump_json(out / "panel.json", panel)
    meta = dict(
        snapshot=sha256(s / "sealed.json"),
        supplement=sha256(sup / "sealed.json"),
        panel=sha256(out / "panel.json"),
        start=days[start],
        end=days[-1],
        n=len(days) - start,
        available={
            y: sum(y in src for src in panel["sources"].values()) for y in range(2022, 2026)
        },
    )
    print(meta)
    meta["files"] = {
        p.relative_to(out).as_posix(): sha256(p) for p in sorted(out.rglob("*")) if p.is_file()
    }
    dump_json(out / "sealed.json", meta)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for field in ("snapshot", "supplement", "out"):
        p.add_argument("--" + field, type=Path, required=True)
    a = p.parse_args()
    assemble(a.snapshot, a.supplement, a.out)
