"""Record dated dealing status and ETF closes for historical replay."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.real_data import fund_index, profile

# Fixed proxies, selected by theme. No claim of identical THS constituents.
PROXIES = {
    "512480": "半导体",
    "515230": "软件开发",
    "159732": "消费电子",
    "515880": "通信设备",
    "512720": "计算机设备",
    "159869": "游戏",
    "512800": "银行",
    "512880": "证券",
    "512690": "白酒",
    "515170": "食品加工制造",
    "159996": "白色家电",
    "516670": "养殖业",
    "516620": "影视院线",
    "512200": "房地产",
    "515210": "钢铁",
    "515220": "煤炭开采加工",
    "515790": "光伏设备",
    "159766": "旅游及酒店",
    "159883": "医疗器械",
    "159611": "电力",
    "159870": "化学制品",
    "512400": "工业金属",
    "512170": "医疗服务",
    "512660": "军工装备",
}
CORE = ["050025", "110020", "006409", "006491", "002610", "000051", "000198"]


def trading(client, code, end="2026-12-11"):
    result = {}
    page = 0
    while True:
        page += 1
        if page > 200:
            raise ValueError("Unexpected page count")
        data = client.json(
            f"status-{code}-{page}",
            "https://api.fund.eastmoney.com/f10/lsjz",
            {
                "fundCode": code,
                "startDate": "2023-01-01",
                "endDate": end,
                "pageIndex": page,
                "pageSize": 20,
            },
            {"Referer": f"https://fundf10.eastmoney.com/jjjz_{code}.html"},
        )
        if not data.get("Data") or not data["Data"]["LSJZList"]:
            raise ValueError(f"Missing {code} page {page}")
        for row in data["Data"]["LSJZList"]:
            if row["FSRQ"] in result:
                raise ValueError("Duplicate date")
            result[row["FSRQ"]] = [row["SGZT"], row["SHZT"]]
        if len(result) == int(data["TotalCount"]):
            return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=["trading", "etfs"])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--supplement", type=Path, required=True)
    p.add_argument("--end", default="2026-12-11")
    args = p.parse_args()
    out = args.out
    if (out / "sealed.json").exists():
        raise ValueError("Already sealed")
    client = SnapshotClient(out / args.task / "raw", minimum_interval=0.85)
    if args.task == "trading":
        for code in CORE:
            data = trading(client, code, args.end)
            dump_json(out / "trading" / f"{code}.json", data)
            print(code, len(data), sorted(set(v[0] for v in data.values())), flush=True)
    else:
        import akshare as ak

        gaps = {}
        for code, name in PROXIES.items():
            dest = out / "etfs" / f"{code}.json"
            if dest.exists():
                continue
            old = args.supplement / "raw"
            symbol = ("sh" if code.startswith("5") else "sz") + code
            try:
                if (old / f"quotes-{code}.normalized.json").exists():
                    quotes = json.loads((old / f"quotes-{code}.normalized.json").read_bytes())

                    class Offline:
                        def text(self, key, url):
                            return (old / (key + ".raw")).read_text(encoding="utf-8-sig")

                    provider = Offline()
                else:
                    quotes = client.ak_call("quotes-" + code, ak.fund_etf_hist_sina, symbol=symbol)
                    provider = client
                fields = profile(provider, code)
                if not fields["基金代码"].startswith(code):
                    raise ValueError("Identity mismatch")
                nav, method = fund_index(provider, code, "2022-01-01", args.end)
                bars = [
                    [r["date"][:10], r["close"], r["amount"]]
                    for r in quotes
                    if "2022-01-01" <= r["date"][:10] <= args.end
                ]
                dump_json(
                    dest,
                    dict(
                        code=code,
                        theme=name,
                        profile=fields,
                        bars=bars,
                        nav=nav,
                        actions=method["corporate_actions"],
                        reused=provider is not client,
                    ),
                )
                print(code, name, bars[0][0], bars[-1][0], len(nav), flush=True)
            except Exception as exc:
                if "cooling down" in str(exc):
                    raise
                gaps[code] = type(exc).__name__
                print(code, str(exc)[:110], flush=True)
        dump_json(out / "etfs" / "gaps.json", gaps)


if __name__ == "__main__":
    main()
