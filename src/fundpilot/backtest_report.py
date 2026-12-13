"""Replay only the dedicated historical course panel, without network or account access."""

import argparse
import csv
import json
from pathlib import Path
from .backtest import TECH, TARGET
from .backtest_run import experiment
from .backtest_page import PAGE
from .cli import sha256
from .rotation import rank_sectors


def read(path):
    return json.loads(path.read_bytes())


def load_panel(root):
    base = root / "data/backtest/2026-12-13"
    source = root / "data/real/2026-12-13-market"
    seal = read(base / "sealed.json")
    if (
        sha256(base / "panel.json") != seal["panel"]
        or sha256(source / "sealed.json") != seal["snapshot"]
        or sha256(source / "market.json") != read(source / "sealed.json")["files"]["market.json"]
    ):
        raise ValueError("Historical inputs changed")
    return read(base / "panel.json"), read(source / "market.json"), seal["panel"]


def technology(market):
    rows = []
    csi = market["benchmark"]["values"]
    for r in market["sectors"]:
        x = r["values"]
        row = dict(name=r["name"], sector_id=r["id"], gap=x[-1] * 126 / sum(x[-126:]) - 1)
        for n in (21, 63, 126):
            row[f"relative_momentum_{n}"] = x[-1] / x[-n - 1] - csi[-1] / csi[-n - 1]
        rows.append(row)
    return [dict(row, rank=i) for i, row in enumerate(rank_sectors(rows), 1) if row["name"] in TECH]


def generate(root, out):
    p, market, digest = load_panel(root)
    data = experiment(p)
    data.update(tech=technology(market), asof=market["dates"][-1], panel=digest, target=TARGET)
    out.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    with (out / "results.json").open("w", encoding="utf8", newline="\n") as fp:
        fp.write(encoded + "\n")
    with (out / "wealth.csv").open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["日期", "前期行情", "行业数", *data["labels"].values()])
        for i, d in enumerate(data["days"]):
            w.writerow(
                [
                    d,
                    data["states"][i],
                    data["coverage"][i],
                    *[round(v["nav"][i], 4) for v in data["runs"].values()],
                ]
            )
    with (out / "transactions.csv").open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(
            [
                "策略",
                "成交日",
                "产品信号截至",
                "基金代码",
                "方向",
                "金额含申购费或卖出前总额",
                "费用及滑点",
                "原因",
            ]
        )
        for k, v in data["runs"].items():
            for e in v["events"]:
                w.writerow(
                    [
                        data["labels"][k],
                        *[
                            e[field]
                            for field in (
                                "date",
                                "signal",
                                "code",
                                "side",
                                "gross",
                                "fee",
                                "reason",
                            )
                        ],
                    ]
                )
    with (out / "report.html").open("w", encoding="utf8", newline="\n") as fp:
        fp.write(PAGE.replace("__DATA__", encoded.replace("<", "\\u003c")) + "\n")
    return out / "report.html"


def main():
    parser = argparse.ArgumentParser(description="第十三步 · 固定课程组合历史回测")
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(__import__("sys").argv[2:])
    print(generate(args.project_root, args.output))
