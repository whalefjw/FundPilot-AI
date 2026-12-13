"""Local, transactional store for the FundPilot trade ledger."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys

from .research import canonical_hash
from .sources import dump_json
from .trade_ledger import PRODUCT_FLOWS, event_fields, opening, replay
from .validation import ValidationError, load_json, mapping, required, text


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", value):
        raise ValidationError("账本名和记录编号使用英文、数字、下划线或连字符")
    return value


def database_path(root, account):
    directory = root / "runs" / "trade-ledger" / identifier(account)
    if (
        directory.resolve() != directory
        or (directory / "ledger.sqlite3").resolve() != directory / "ledger.sqlite3"
    ):
        raise ValidationError("账本路径必须位于本工作区的 runs/trade-ledger")
    return directory / "ledger.sqlite3"


def connect(path):
    conn = sqlite3.connect(path, timeout=15)
    conn.execute("PRAGMA synchronous=FULL")
    return conn


def initialize(path, data, demo):
    baseline = opening(data, demo)
    path.parent.mkdir(exist_ok=True, parents=True)
    with closing(connect(path)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS baseline (id INTEGER PRIMARY KEY CHECK (id=1), value TEXT NOT NULL)"
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS journal
                     (sequence INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, fingerprint TEXT NOT NULL, value TEXT NOT NULL)"""
        )
        existing = conn.execute("SELECT value FROM baseline WHERE id=1").fetchone()
        if existing is not None:
            if baseline != json.loads(existing[0]):
                raise ValidationError("该账本已有期初。请核对后使用原账本，或为其他账户另建账本")
        else:
            conn.execute("INSERT INTO baseline(id,value) VALUES(1,?)", (json.dumps(baseline),))


def load_plan(path):
    if path is None:
        return None
    plan = load_json(path)
    marker = dict(plan)
    plan_id = marker.pop("plan_id", None)
    if (
        plan.get("schema") != "fundpilot-plan-1"
        or plan_id
        != "FP-"
        + str(plan.get("reviewed_on", "")).replace("-", "")
        + "-"
        + canonical_hash(marker)[:16]
    ):
        raise ValidationError("计划编号与文件内容不一致，请选择原始 plan.json")
    return plan


def query(conn):
    item = conn.execute("SELECT value FROM baseline WHERE id=1").fetchone()
    if item is None:
        raise ValidationError("交易账本未初始化")
    baseline = json.loads(item[0])
    journal = [
        dict(json.loads(value), sequence=seq, id=uid, digest=digest)
        for seq, uid, digest, value in conn.execute("SELECT * FROM journal ORDER BY sequence")
    ]
    return baseline, journal


def latest(journal):
    active = {}
    for row in journal:
        if row["kind"] == "opening":
            continue
        if row["kind"] == "void":
            del active[row["target"]]
        else:
            key = row.get("target") if row["kind"] == "correct" else row["id"]
            prior = active.get(key)
            body = row["event"]
            active[key] = dict(
                body,
                record_id=key,
                revision_id=row["id"],
                sequence=prior["sequence"] if prior else row["sequence"],
            )
    return active


def ledger_state(baseline, journal):
    adjusted = next((r["opening"] for r in reversed(journal) if r["kind"] == "opening"), baseline)
    return dict(
        baseline=adjusted,
        original_baseline=baseline,
        **replay(adjusted, latest(journal).values()),
        audit=[{k: v for k, v in row.items() if k != "digest"} for row in journal],
    )


def _new_entry(raw, baseline, journal, plan):
    uid = identifier(required(raw, "id"))
    digest = canonical_hash(dict(raw=raw, plan=plan["plan_id"] if plan else None))
    for row in journal:
        if row["id"] == uid:
            if row["digest"] != digest:
                raise ValidationError("记录编号已存在，内容不同。修改请使用更正")
            return None
    kind = required(raw, "kind")
    entry = dict(kind=kind)
    if kind == "opening":
        entry.update(
            opening=opening(mapping(required(raw, "replacement"), "更正后期初"), baseline["demo"]),
            reason=text(required(raw, "reason"), "更正理由").strip(),
        )
    elif kind in ("correct", "void"):
        target = identifier(required(raw, "target"))
        original = latest(journal).get(target)
        if not original:
            raise ValidationError("找不到有效原记录，请核对编号")
        entry.update(target=target, reason=text(required(raw, "reason"), "更正或撤销理由").strip())
        if kind == "correct":
            replacement = mapping(required(raw, "replacement"), "更正后记录")
            saved_plan = None
            if (
                plan is None
                and original.get("plan")
                and replacement.get("code") == original.get("code")
            ):
                saved_plan = original["plan"]
            if saved_plan and replacement.get("kind") in PRODUCT_FLOWS:
                body = event_fields({**replacement, "stage": None}, baseline["demo"])
                body["plan"] = saved_plan
                stage = replacement.get(
                    "stage", original.get("stage") if body["kind"] == original["kind"] else None
                )
                if stage is not None and (stage != "first" or body["kind"] != "buy"):
                    raise ValidationError("首笔标记只能用于买入")
                body["stage"] = stage
            else:
                body = event_fields(
                    replacement,
                    baseline["demo"],
                    plan if replacement.get("kind") in PRODUCT_FLOWS else None,
                )
            entry["event"] = body
    else:
        entry["event"] = event_fields(
            raw, baseline["demo"], plan if kind in PRODUCT_FLOWS else None
        )
    return dict(
        entry, id=uid, digest=digest, sequence=journal[-1]["sequence"] + 1 if journal else 1
    )


def update(path, data=None, plan=None, save=False):
    if not path.is_file():
        raise ValidationError("请先建立账本，并确认期初现金、日期与持仓")
    with closing(connect(path)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE" if save else "BEGIN")
        baseline, journal = query(conn)
        if data is None:
            return ledger_state(baseline, journal)
        rows = data.get("events")
        if not isinstance(rows, list) or not rows:
            raise ValidationError("请在 events 中填写一笔或多笔已发生事项")
        if plan and plan["is_fictional"] is not baseline["demo"]:
            raise ValidationError("课程计划与个人账本须各自使用")
        new = []
        for row in rows:
            entry = _new_entry(mapping(row, "交易记录"), baseline, journal, plan)
            if entry is not None:
                new.append(entry)
                journal.append(entry)
        state = ledger_state(baseline, journal)
        if save:
            conn.executemany(
                "INSERT INTO journal(sequence,id,fingerprint,value) VALUES(?,?,?,?)",
                [
                    (
                        r["sequence"],
                        r["id"],
                        r["digest"],
                        json.dumps(
                            {k: v for k, v in r.items() if k not in {"sequence", "id", "digest"}}
                        ),
                    )
                    for r in new
                ],
            )
        return dict(state, committed=save, new_ids=[r["id"] for r in new])


def main(argv=None):
    parser = argparse.ArgumentParser(description="FundPilot 个人交易账本")
    parser.add_argument("action", choices=["init", "preview", "record", "show", "report"])
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--account", default="personal")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--demo", action="store_true", help="初始化课程示例")
    args = parser.parse_args(argv)
    try:
        path = database_path(args.project_root.resolve(), args.account)
        if args.action in {"init", "preview", "record"} and args.input is None:
            parser.error("init, preview and record require --input")
        if args.action == "init":
            if (args.account == "course") != args.demo:
                raise ValidationError("课程账本请使用 --account course --demo")
            initialize(path, load_json(args.input), args.demo)
        if args.action in {"preview", "record"}:
            state = update(
                path, load_json(args.input), load_plan(args.plan), save=args.action == "record"
            )
        else:
            state = update(path)
        if args.action == "report":
            from .ledger_page import render

            report = render(path.parent, state, args.account)
            print(json.dumps({"report": str(report)}, ensure_ascii=True))
        else:
            print(json.dumps(state, ensure_ascii=True, indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        print(f"账本操作失败。{exc}", file=sys.stderr)
        return 2
