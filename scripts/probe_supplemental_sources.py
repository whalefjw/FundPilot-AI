import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.sources import SnapshotClient, dump_json


if __name__ == "__main__":
    import akshare as ak
    client = SnapshotClient(ROOT / "tmp/supplemental-probe/raw")
    jobs = [
        ("ths_list", ak.stock_board_industry_name_ths, {}),
        ("ths_bank", ak.stock_board_industry_index_ths, {"symbol": "银行", "start_date": "20241201", "end_date": "20261209"}),
        ("holdings", ak.fund_portfolio_hold_em, {"symbol": "000051", "date": "2026"}),
        ("industry", ak.fund_portfolio_industry_allocation_em, {"symbol": "000051", "date": "2026"}),
        ("cpi", ak.macro_china_cpi, {}),
        ("pmi", ak.macro_china_pmi, {}),
        ("lpr", ak.macro_china_lpr, {}),
    ]
    summary = {}
    for key, fn, kwargs in jobs:
        try:
            rows = client.ak_call(key, fn, **kwargs)
            summary[key] = {"rows": len(rows), "sample": rows[:2] + rows[-2:]}
            print(key, len(rows), "ok", flush=True)
        except Exception as exc:
            summary[key] = {"error": type(exc).__name__, "message": str(exc)[:250]}
            print(key, type(exc).__name__, flush=True)
        dump_json(ROOT / "tmp/supplemental-probe/summary.json", summary)
