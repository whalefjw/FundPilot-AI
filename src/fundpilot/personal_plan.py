"""A frozen personal plan is a proposal, never a record of actual trades."""

import hashlib
import json
from pathlib import Path

from .research import canonical_hash
from .validation import ValidationError

STUDY_SHA256 = "f14240441648131b0fa0006cb57a17d6d141cff7031434f844195a88dfd2f22c"


def reference_study(project):
    # Load only a known course experiment. Never scan other client runs.
    path = Path(project) / "examples/outputs/step13/results.json"
    if not path.is_file():
        return None
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != STUDY_SHA256:
        raise ValidationError("第十三步对照数据与冻结版本不一致，请核对 results.json")
    return json.loads(raw)


def build_plan(evidence, study=None):
    f = evidence["facts"]
    a, p, x = (f[k] for k in ("client.account", "client.topups", "client.execution"))
    req = evidence["request"]
    strategy = dict(
        version=x["version"],
        policy=p["rule"],
        risk=req["effective_risk"],
        targets=req["illustrative_asset_class_targets"],
        constraints=req["constraints"],
        etf_access=req.get("exchange_etf_access"),
        sector_budget=req.get("sector_budget_ratio"),
        sector_loss_budget=req.get("sector_loss_budget_ratio"),
    )
    if req.get("strategy_adoption"):
        strategy["evolution"] = req["strategy_adoption"]["id"]
    strategy_id = "FP-" + x["version"] + "-" + canonical_hash(strategy)[:10]
    items = {}
    for code, r in x["rows"].items():
        if not 0 <= r["first"] <= r["available"] <= r["quota"] or (
            r["first"] and (r["waits"] or x["pauses"] or r["sale_review"])
        ):
            raise ValidationError("首笔金额或等待条件异常")
        items[code] = {
            k: r[k]
            for k in (
                "name",
                "asset",
                "current",
                "quota",
                "available",
                "first",
                "steps",
                "waits",
                "signal",
                "sale_review",
            )
        }
        items[code]["target"] = p["rows"][code]["target"]
    if (
        sum(r["current"] for r in items.values()) != a["held"]
        or sum(r["first"] for r in items.values()) != x["first_total"]
        or a["investable_cash"] != x["remaining_cash"] + x["first_total"]
        or x["remaining_cash"] != x["deferred"] + x["unallocated"]
        or a["held"] + a["investable_cash"] != a["capital"]
        or x["industry_first"]
        or x["sale_credit"]
    ):
        raise ValidationError("账户、首笔与余款不平，请核对个人配置")
    plan = dict(
        schema="fundpilot-plan-1",
        strategy_id=strategy_id,
        strategy=strategy,
        evidence_sha256=evidence["evidence_sha256"],
        is_fictional=req["is_fictional"],
        unit="CNY cents",
        capital=a["capital"],
        investable_cash=a["investable_cash"],
        first=x["first_total"],
        remaining=x["remaining_cash"],
        pauses=x["pauses"],
        loss_budget=x["loss_budget"],
        reviewed_on=x["reviewed_on"],
        market_day=x["market_day"],
        check_date=x["check_date"],
        next_review=x["next_review"],
        funds=items,
        reference_study_sha256=STUDY_SHA256 if study else None,
        status="proposal_only",
    )
    plan["plan_id"] = "FP-" + x["reviewed_on"].replace("-", "") + "-" + canonical_hash(plan)[:16]
    return plan
