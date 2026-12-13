"""Freeze a single strategy hypothesis and evaluate paired, dated replays."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from math import isfinite

from .backtest import compile_signals
from .backtest_report import load_panel
from .backtest_run import simulate
from .cli import sha256
from .real_data import verify_snapshot
from .research import canonical_hash
from .validation import ValidationError, iso_date, load_json

RULE = {
    "baseline": "full",
    "candidate": "cash5",
    "policy": "limit_new_sector_etf",
    "sector_budget_ratio": 0,
    "forward_sessions": 120,
    "costs": [1, 2],
    "comparison": "candidate gain >= baseline gain and candidate drawdown <= baseline drawdown after costs",
}
CHINA = timezone(timedelta(hours=8))


def today():
    return datetime.now(CHINA).date().isoformat()


def engine_hash():
    core = Path(__file__).parent
    names = (
        "backtest.py",
        "backtest_run.py",
        "execution.py",
        "rotation.py",
        "evolution.py",
        "evolution_store.py",
    )
    return canonical_hash({name: sha256(core / name) for name in names})


def diagnose(review):
    if review.get("schema") != "fundpilot-review-1" or type(review.get("demo")) is not bool:
        raise ValidationError("请选择第十六步生成的 review.json")
    plan = review["plan"]
    first_diff = [row["code"] for row in plan.get("execution", []) if row["first"] != row["actual"]]
    affected = [r for r in review["events"] if r["kind"] in {"buy", "sell"}]
    unlinked = sum(
        r.get("plan", {}).get("id") != plan.get("id") or not r.get("plan") for r in affected
    )
    unspecified = sum(
        r["kind"] == "buy"
        and r.get("plan", {}).get("id") == plan.get("id")
        and r.get("plan")
        and r.get("stage") != "first"
        for r in affected
        if r.get("plan")
    )
    losses = sorted(
        (r for r in review["contribution"] if r["pnl"] is not None and r["pnl"] < 0),
        key=lambda r: r["pnl"],
    )
    actual = review["actual"].get("pnl")
    if actual is None or plan.get("pnl") is None:
        finding = "估值或首笔对照证据不足"
    elif first_diff or unlinked or unspecified or review.get("missing_fees"):
        finding = "存在执行或费用差异，单次复盘无法归因到策略规则"
    elif actual < 0:
        finding = "观察到执行后的亏损，需要用独立样本重复检验"
    else:
        finding = "这次复盘未显示亏损"
    return dict(
        period=[review["start"], review["end"]],
        actual_pnl=actual,
        first_scenario_pnl=plan.get("pnl"),
        first_mismatch=first_diff,
        unlinked_count=unlinked,
        unspecified_buy_count=unspecified,
        fees_unknown=review.get("missing_fees", 0),
        largest_loss=dict(code=losses[0]["code"], pnl=losses[0]["pnl"]) if losses else None,
        finding=finding,
    )


def register(root, review, account):
    panel, _, digest = load_panel(root)
    info = diagnose(review)
    proposal = dict(
        schema="fundpilot-evolution-1",
        frozen_on=today(),
        account=account,
        demo=review["demo"],
        diagnostics=info,
        review_sha256=canonical_hash(review),
        engine=engine_hash(),
        base_panel=digest,
        history_end=panel["days"][-1],
        rule=RULE,
    )
    proposal["id"] = "FP-EV-" + canonical_hash(proposal)[:16]
    return proposal


def replays(panel, windows):
    signals = compile_signals(panel)
    results = []
    days = panel["days"]
    for label, start, end in windows:
        cases = []
        for cost in RULE["costs"]:
            base = simulate(panel, signals, RULE["baseline"], start=start, end=end, cost=cost)[
                "stats"
            ]
            trial = simulate(panel, signals, RULE["candidate"], start=start, end=end, cost=cost)[
                "stats"
            ]
            passed = trial["gain"] >= base["gain"] and trial["dd"] <= base["dd"]
            cases.append(dict(cost_multiplier=cost, baseline=base, candidate=trial, passes=passed))
        results.append(
            dict(
                label=label, start=days[start], end=days[end - 1], sessions=end - start, cases=cases
            )
        )
    return results


def validate_prefix(original, panel):
    n = len(original["days"])
    for key in ("days", "csi", "sh"):
        if panel[key][:n] != original[key]:
            raise ValidationError("增量行情修改了冻结历史，需重新立项")
    if panel["start"] != original["start"] or panel.keys() != original.keys():
        raise ValidationError("增量面板结构或预热起点不同")
    for key, fields in (
        ("funds", ("path", "status")),
        ("sectors", ()),
        ("etfs", ("close", "amount", "unit", "nav")),
    ):
        if panel[key].keys() != original[key].keys():
            raise ValidationError("增量面板的基金或行业范围发生变化")
        for code, old in original[key].items():
            row = panel[key][code]
            if not fields:
                unchanged = row[:n] == old
            else:
                unchanged = all(row[f][:n] == old[f] for f in fields)
                unchanged &= all(old[k] == row[k] for k in old.keys() - set(fields) - {"actions"})
                if key == "etfs":
                    unchanged &= {
                        d: v for d, v in row["actions"].items() if d <= original["days"][-1]
                    } == old["actions"]
            if not unchanged:
                raise ValidationError("增量行情修改了冻结历史，需重新立项")


def sealed_extension(base, source):
    """Verify the raw-input hashes packaged by seal_backtest and its public snapshot."""
    from .backtest_report import read

    seal = load_json(base / "sealed.json")
    panel_path = base / "panel.json"
    if (
        sha256(panel_path) != seal["panel"]
        or sha256(source / "sealed.json") != seal["snapshot"]
        or seal.get("files", {}).get("panel.json") != seal["panel"]
    ):
        raise ValidationError("增量面板或来源与封存摘要不符")
    verify_snapshot(source)
    for name, digest in seal["files"].items():
        artifact = (base / name).resolve()
        if not artifact.is_relative_to(base.resolve()) or sha256(artifact) != digest:
            raise ValidationError("增量原始数据或面板已变更")
    panel = read(panel_path)
    manifest = load_json(source / "manifest.json")
    quote_calendar = set(manifest["expected_dates"])
    days = panel["days"]
    if (
        days != sorted(set(days))
        or days[-1] > min(manifest["as_of_date"], today())
        or any(d not in quote_calendar for d in days[panel["start"] :])
    ):
        raise ValidationError("增量日期未与全市场共同交易日对齐")
    benchmark = read(source / "benchmark.json")
    official_days = [r["date"][:10] for r in benchmark if days[0] <= r["date"][:10] <= days[-1]]
    if days != official_days:
        raise ValidationError("增量面板缺少市场交易日")
    return panel, seal["panel"]


def validate_tail(panel, start, source):
    from .backtest_report import read

    expected = {r["date"][:10]: r["close"] for r in read(source / "benchmark.json")}
    for i in range(start, len(panel["days"])):
        day = panel["days"][i]
        if panel["csi"][i] != expected[day] or not positive(panel["sh"][i]):
            raise ValidationError("增量宽基行情校验失败")
        if sum(positive(s[i]) for s in panel["sectors"].values()) < 60:
            raise ValidationError("增量交易日可核对行业不足 60 个")
        if any(not positive(f["path"][i]) or not f["status"][i] for f in panel["funds"].values()):
            raise ValidationError("增量场外基金净值或申赎状态不足")
        if any(
            not positive(f["close"][i]) or not positive(f["amount"][i])
            for f in panel["etfs"].values()
        ):
            raise ValidationError("增量 ETF 交易数据不足")


def positive(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
        and value > 0
    )


def evaluate(root, proposal, extension=None, source=None):
    original, _, digest = load_panel(root)
    if (
        engine_hash() != proposal["engine"]
        or digest != proposal["base_panel"]
        or proposal["rule"] != RULE
    ):
        raise ValidationError("冻结规则或回测引擎发生变化，请重新立项")
    split = next(i for i, d in enumerate(original["days"]) if d >= "2025-01-01")
    historical = replays(
        original,
        [
            ("2023—2024 回顾段", original["start"], split),
            ("2025—2026 时间切分回顾", split, len(original["days"])),
        ],
    )
    result = dict(
        schema="fundpilot-evolution-evaluation-1",
        proposal_id=proposal["id"],
        historical=historical,
        forward=[],
        observed=0,
        required=RULE["forward_sessions"],
        forward_panel=None,
        verdict="awaiting_forward",
    )
    if extension is not None:
        if source is None:
            raise ValidationError("增量面板需要指定已封存的公开行情源")
        panel, panel_sha = sealed_extension(extension, source)
        validate_prefix(original, panel)
        validate_tail(panel, len(original["days"]), source)
        after = max(proposal["frozen_on"], proposal["history_end"])
        start = next((i for i, d in enumerate(panel["days"]) if d > after), len(panel["days"]))
        result.update(observed=len(panel["days"]) - start, forward_panel=panel_sha)
        if result["observed"] >= RULE["forward_sessions"]:
            end = start + RULE["forward_sessions"]
            result["forward"] = replays(panel, [("冻结后首批交易日", start, end)])
            good = all(c["passes"] for c in result["forward"][0]["cases"])
            result["verdict"] = "pass" if good else "failed"
    result["fingerprint"] = canonical_hash(result)
    return result
