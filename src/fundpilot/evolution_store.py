"""Transactional version history for strategy proposals and explicit activation."""

from contextlib import closing
import json
from pathlib import Path

from .ledger_cli import connect, identifier
from .evolution import RULE, engine_hash
from .validation import ValidationError, number


def database(root, account):
    folder = Path(root).resolve() / "runs" / "strategy-evolution" / identifier(account)
    path = folder / "versions.sqlite3"
    if folder.resolve() != folder or path.resolve() != path:
        raise ValidationError("策略版本必须保存在工作区 runs")
    return path


def inventory(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS versions (
                 sequence INTEGER PRIMARY KEY, event TEXT NOT NULL, content TEXT NOT NULL)"""
    )
    history = [
        dict(event=event, **json.loads(value))
        for event, value in conn.execute("SELECT event,content FROM versions ORDER BY sequence")
    ]
    proposals, tests, audits = {}, {}, {}
    current = previous = None
    for row in history:
        item = row["id"]
        if row["event"] == "register":
            proposals[item] = row["proposal"]
        elif row["event"] == "evaluate":
            tests[item] = row["evaluation"]
            audits.pop(item, None)
        elif row["event"] == "audit":
            audits[item] = row["audit"]
        else:
            previous, current = current, row["active"]
    return dict(
        proposals=proposals,
        evaluations=tests,
        audits=audits,
        active=current,
        previous=previous,
        history=history,
    )


def status(path):
    if not path.is_file():
        return dict(proposals={}, evaluations={}, audits={}, active=None, previous=None, history=[])
    with closing(connect(path)) as conn, conn:
        return inventory(conn)


def eligible(state, item):
    proposal = state["proposals"][item]
    test = state["evaluations"].get(item, {})
    audit = state["audits"].get(item, {})
    return (
        not proposal["demo"]
        and test.get("verdict") == "pass"
        and bool(audit.get("thread_id"))
        and audit.get("decision") == "clear"
        and audit.get("evaluation_sha256") == test.get("fingerprint")
        and proposal["engine"] == engine_hash()
        and proposal["rule"] == RULE
    )


def write(path, event, item, value=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        state = inventory(conn)
        content = dict(id=item)
        if event == "register":
            if item in state["proposals"]:
                return state
            content["proposal"] = value
        elif event == "rollback":
            if state["active"] is None:
                raise ValidationError("当前没有可回退的已启用版本")
            prior = state["previous"]
            if prior and not eligible(state, prior):
                prior = None
            content.update(id=state["active"], active=prior)
        else:
            if item not in state["proposals"]:
                raise ValidationError("没有这个策略提案")
            if event == "evaluate":
                if item == state["active"]:
                    raise ValidationError("已启用版本的检验必须保留，请先回退")
                if state["evaluations"].get(item) == value:
                    return state
                content["evaluation"] = value
            elif event == "audit":
                if item == state["active"]:
                    raise ValidationError("先回退，再重新审阅已启用版本")
                evaluation = state["evaluations"].get(item, {})
                if value["evaluation_sha256"] != evaluation.get("fingerprint"):
                    raise ValidationError("审核对应的验证稿已改变")
                content["audit"] = value
            elif event == "activate":
                if item == state["active"]:
                    return state
                if not eligible(state, item):
                    raise ValidationError("启用需要真实提案、通过前瞻检验和同版本独立审核")
                content["active"] = item
            else:
                raise ValidationError("未知的版本操作")
        conn.execute(
            "INSERT INTO versions(event,content) VALUES(?,?)",
            (event, json.dumps(content, ensure_ascii=False, allow_nan=False)),
        )
        return inventory(conn)


def apply_policy(root, intake, account="personal"):
    """Freeze the explicitly selected local policy into the next personal run."""
    intake = {k: v for k, v in intake.items() if k != "strategy_adoption"}
    if intake.get("is_fictional") or "account" not in intake:
        return intake
    state = status(database(root, account))
    active = state["active"]
    if not active:
        return intake
    if not eligible(state, active):
        raise ValidationError("已启用策略依赖的引擎已变更，请先回退或重新验证")
    if intake.get("sector_budget_ratio") is not None:
        number(intake["sector_budget_ratio"], "sector_budget_ratio", 0, 1)
    return dict(
        intake,
        sector_budget_ratio=0,
        strategy_adoption=dict(
            id=active,
            policy=RULE["policy"],
            requested_sector_budget=intake.get("sector_budget_ratio"),
        ),
    )
