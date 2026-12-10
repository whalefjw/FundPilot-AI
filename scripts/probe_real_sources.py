"""Small source-shape inspection before implementing parsers."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.sources import SnapshotClient, dump_json, js_json


def main():
    import pandas as pd
    from io import StringIO
    client = SnapshotClient(ROOT / "tmp/real-source-probe/raw")
    summary = {}
    jobs = {
        "nav": lambda: client.text("nav000051", "https://fund.eastmoney.com/pingzhongdata/000051.js"),
        "profile": lambda: client.text("profile000051", "https://fundf10.eastmoney.com/jbgk_000051.html"),
        "sw": lambda: client.json("sw801080", "https://www.swsresearch.com/institute-sw/api/index_publish/trend/", {"swindexcode": "801080", "period": "DAY"}),
    }
    for name, fn in jobs.items():
        try:
            data = fn()
            if name == "nav":
                rows = js_json(data, "Data_netWorthTrend")
                events = [row for row in rows if row.get("unitMoney")]
                summary[name] = {"rows": len(rows), "last": rows[-2:], "events": events[-3:],
                                 "manager": js_json(data, "Data_currentFundManager")}
            elif name == "profile":
                frames = pd.read_html(StringIO(data))
                summary[name] = [json.loads(frame.to_json(orient="split", force_ascii=False)) for frame in frames[:3]]
            else:
                summary[name] = {"keys": list(data), "rows": len(data.get("data", [])), "last": data.get("data", [])[-2:]}
            print(name, "ok", flush=True)
        except Exception as exc:
            summary[name] = {"error": type(exc).__name__, "message": str(exc)[:150]}
            print(name, type(exc).__name__, flush=True)
    dump_json(ROOT / "tmp/real-source-probe/summary.json", summary)


if __name__ == "__main__":
    main()
