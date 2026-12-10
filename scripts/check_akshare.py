"""Bounded, read-only live checks. No keys, no installation, no silent fake data."""

import argparse
import importlib.metadata
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

JOBS = ("fund_list", "fund_nav", "industry_history", "industry_sw_history")


def worker(job):
    import akshare as ak
    if job == "fund_list":
        frame = ak.fund_name_em()
        expected = {"基金代码", "基金简称", "基金类型"}
    elif job == "fund_nav":
        frame = ak.fund_open_fund_info_em(symbol="000001", indicator="单位净值走势")
        expected = {"净值日期", "单位净值"}
    elif job == "industry_history":
        frame = ak.stock_board_industry_hist_em(symbol="半导体", start_date="20241101",
                                               end_date="20241219", period="日k", adjust="")
        expected = {"日期", "收盘"}
    else:
        frame = ak.index_hist_sw(symbol="801080", period="day")
        expected = {"日期", "收盘"}
    if frame.empty or not expected.issubset(set(frame.columns)):
        raise ValueError("Empty data or unexpected columns")
    return {"status": "ok", "rows": len(frame), "columns": list(frame.columns),
            "sample": json.loads(frame.tail(3).to_json(orient="records", date_format="iso", force_ascii=False))}


def run_job(job, timeout):
    started = datetime.now(timezone.utc).isoformat()
    try:
        process = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", job],
                                 capture_output=True, text=True, encoding="utf-8", timeout=timeout)
        marker = "FUNDPILOT_RESULT="
        payloads = [line[len(marker):] for line in process.stdout.splitlines() if line.startswith(marker)]
        if not payloads:
            result = {"status": "error", "error_type": "WorkerError", "exit_code": process.returncode}
        else:
            result = json.loads(payloads[-1])
    except subprocess.TimeoutExpired:
        result = {"status": "timeout", "timeout_seconds": timeout}
    return {"job": job, "started_at_utc": started, **result}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", choices=JOBS)
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.worker:
        try:
            result = worker(args.worker)
        except Exception as exc:
            # Record the exception class, not full URLs/headers or machine credentials.
            result = {"status": "error", "error_type": type(exc).__name__}
        print("FUNDPILOT_RESULT=" + json.dumps(result, ensure_ascii=True), flush=True)
        return 0 if result["status"] == "ok" else 1
    if not 1 <= args.timeout <= 120:
        parser.error("timeout must be between 1 and 120 seconds")
    if args.output is None:
        parser.error("--output is required for a persisted live check")
    try:
        version = importlib.metadata.version("akshare")
    except importlib.metadata.PackageNotFoundError:
        version = "not installed"
    results = []
    with ThreadPoolExecutor(max_workers=len(JOBS)) as pool:
        futures = {pool.submit(run_job, job, args.timeout): job for job in JOBS}
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            print(f"{result['job']}: {result['status']}", flush=True)
    report = {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "akshare_version": version,
              "python_version": sys.version.split()[0], "api_key_used": False,
              "note": "Connectivity/shape test only; not a total-return or investment validation.",
              "checks": sorted(results, key=lambda item: item["job"])}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    return 0 if all(item["status"] == "ok" for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
