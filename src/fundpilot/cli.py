"""Offline stage-2 analysis; output is explicitly not an Agent-reviewed report."""

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .data import load_dataset
from .metrics import summarize
from .portfolio import allocate_cents, buy_and_hold, validate_candidate
from .validation import ValidationError, load_json

ROOT = Path(__file__).resolve().parents[2]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def analyze(request_path, candidate_path, manifest_path):
    request = load_json(request_path)
    candidate = load_json(candidate_path)
    dataset = load_dataset(manifest_path)
    class_weights = validate_candidate(request, candidate, dataset)
    annualization = dataset.manifest["periods_per_year"]
    metrics = {fund_id: summarize(item, annualization) for fund_id, item in dataset.series.items()}
    portfolio = buy_and_hold(dataset.series, candidate["weights"])
    portfolio_metrics = summarize(portfolio, annualization)
    exceeded = portfolio_metrics["max_drawdown"] > request["historical_drawdown_review_threshold"]
    result = {
        "schema_version": "1.0",
        "core_version": __version__,
        "status": "CALCULATIONS_ONLY_NOT_AGENT_REVIEWED",
        "data_kind": dataset.manifest["data_kind"],
        "request_id": request["request_id"],
        "as_of_date": dataset.manifest["as_of_date"],
        "method": {
            "series_kind": "total_return_index",
            "portfolio_strategy": "buy_and_hold_fractional_units_no_rebalancing",
            "volatility": "sample_stdev_of_simple_returns_times_sqrt_periods_per_year",
            "max_drawdown": "positive_loss_from_running_peak",
            "weight_tolerance": 1e-9,
            "fee_treatment": dataset.manifest["fee_treatment"],
            "capital_rounding": "largest_remainder_to_cents; illustrative budget only",
            "liquidity": "initial_cash_bucket_only; no redemption or future reserve guarantee",
        },
        "input_sha256": {
            "request": sha256(request_path), "candidate": sha256(candidate_path),
            "manifest": sha256(dataset.manifest_path), "values": sha256(dataset.values_path),
        },
        "fund_metrics": metrics,
        "portfolio_metrics": portfolio_metrics,
        "initial_weights": candidate["weights"],
        "initial_asset_class_weights": class_weights,
        "initial_budget_cents": allocate_cents(request["capital"], candidate["weights"]),
        "historical_drawdown_review_threshold": request["historical_drawdown_review_threshold"],
        "historical_drawdown_threshold_exceeded": exceeded,
        "checks": {"input_data": "passed", "initial_allocation_constraints": "passed"},
        "warnings": [
            ("SYNTHETIC DATA: not real fund performance or investment advice." if dataset.manifest["data_kind"] == "synthetic"
             else "REAL public-data descriptive research; historical current-weight path is not a selection-strategy backtest."),
            "No Agent review or human acceptance has occurred.",
            "Historical risk does not bound future losses; cash weights may drift.",
        ] + (["Historical drawdown exceeds the declared review threshold."] if exceeded else []),
    }
    return result, portfolio


def render_report(result):
    lines = ["# FundPilot 第二步：模拟数据计算报告", "",
             "状态：仅完成确定性计算，未经 Agent 审核及人工验收。", "",
             "所有基金与数据均为虚构；本报告验证工程计算，不是实际投资方案。", "",
             f"截至日期：{result['as_of_date']}；收益、波动和回撤以下均按百分比显示。", "",
             "| 对象 | 区间收益 | 年化波动（样本标准差） | 最大回撤（正数） |",
             "| --- | ---: | ---: | ---: |"]
    for name, metric in [*result["fund_metrics"].items(), ("PORTFOLIO", result["portfolio_metrics"])]:
        lines.append(f"| {name} | {metric['cumulative_return']:.4%} | "
                     f"{metric['annualized_volatility']:.4%} | {metric['max_drawdown']:.4%} |")
    lines += ["", "组合采用期初权重、虚拟小数份额、持有期间不再平衡；不计模拟费用。",
              "现金约束仅在期初检查，不承诺实际赎回能力或未来现金比例。", "",
              "| 虚构基金 | 期初权重 | 演示预算（元） |", "| --- | ---: | ---: |"]
    for fund_id, weight in result["initial_weights"].items():
        lines.append(f"| {fund_id} | {weight:.2%} | {result['initial_budget_cents'][fund_id] / 100:.2f} |")
    threshold = result["historical_drawdown_review_threshold"]
    flag = "已超过，需要复核" if result["historical_drawdown_threshold_exceeded"] else "未超过；不保证未来风险"
    lines += ["", f"历史回撤复核阈值：{threshold:.2%}；{flag}。", "",
              "详细口径、输入 SHA-256 及检查结果见 metrics.json。"]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="FundPilot offline synthetic calculation demo")
    parser.add_argument("--request", type=Path, default=ROOT / "examples/client_request.json")
    parser.add_argument("--candidate", type=Path, default=ROOT / "examples/portfolio.json")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/synthetic/manifest.json")
    parser.add_argument("--output", type=Path, help="New output directory; existing directories are rejected")
    args = parser.parse_args(argv)
    try:
        result, portfolio = analyze(args.request, args.candidate, args.manifest)
        # Verify serializability and finite metrics before creating any output.
        payload = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
        output = args.output or ROOT / "runs" / ("step2-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        output.mkdir(parents=True, exist_ok=False)
        with (output / "metrics.json").open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
        with (output / "report.md").open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(render_report(result))
        with (output / "portfolio_index.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["date", "total_return_index"])
            writer.writerows((day.isoformat(), value) for day, value in zip(portfolio.dates, portfolio.values))
    except (ValidationError, OSError, ValueError, ArithmeticError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print("Checks passed. SYNTHETIC calculations only; no Agent review or human acceptance.")
    print(f"Output: {output.resolve()}")
    return 0
