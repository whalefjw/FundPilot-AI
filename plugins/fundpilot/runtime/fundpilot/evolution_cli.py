"""Strategy evolution CLI and independent audit transport."""

import argparse
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

from .evolution import evaluate, register
from .evolution_store import database, status, write
from .ledger_page import table
from .sources import dump_json
from .validation import ValidationError, load_json


def audit_in_new_session(root, proposal, evaluation, plugin):
    from .controller import model_environment

    if not shutil.which("codex.cmd" if sys.platform == "win32" else "codex"):
        raise ValidationError("需要已登录的 Codex CLI 才能启动独立审核")
    executable = shutil.which("codex.cmd" if sys.platform == "win32" else "codex")
    # The audit receives only the frozen hypothesis and course backtest statistics.
    packet = {
        k: proposal[k] for k in ("id", "frozen_on", "history_end", "rule", "engine", "base_panel")
    }
    prompt = (plugin / "prompts" / "strategy-critic.md").read_text(encoding="utf8")
    prompt += "\n" + json.dumps(dict(proposal=packet, evaluation=evaluation), ensure_ascii=False)
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "audit.json"
        command = [
            executable,
            "exec",
            "--ephemeral",
            "--sandbox",
            "read-only",
            "-C",
            str(root),
            "--output-schema",
            str(plugin / "schemas" / "strategy-audit.schema.json"),
            "--output-last-message",
            str(output),
            "--json",
            "-",
        ]
        result = subprocess.run(
            command,
            input=prompt.encode("utf8"),
            capture_output=True,
            env=model_environment(),
            timeout=240,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode or not output.is_file():
            raise ValidationError("独立审核未完成，请核对 Codex 登录与连接后重试")
        trace = [json.loads(line) for line in result.stdout.splitlines() if line.startswith(b"{")]
        threads = [r["thread_id"] for r in trace if r.get("type") == "thread.started"]
        if len(threads) != 1 or not any(r.get("type") == "turn.completed" for r in trace):
            raise ValidationError("独立审核没有完整会话记录")
        verdict = load_json(output)
        if (
            verdict.get("proposal_id") != proposal["id"]
            or verdict.get("evaluation_sha256") != evaluation["fingerprint"]
            or verdict.get("decision") not in {"clear", "block"}
            or (verdict["decision"] == "clear" and evaluation["verdict"] != "pass")
            or not verdict.get("findings")
        ):
            raise ValidationError("独立审核的版本、结论或证据存在冲突")
        return dict(verdict, thread_id=threads[0])


def pct(n):
    return f"{n:.2%}"


def render(proposal, test, audit, active):
    from html import escape

    f = proposal["diagnostics"]
    rows = []
    if test:
        for window in [*test["historical"], *test["forward"]]:
            for run in window["cases"]:
                a, b = run["baseline"], run["candidate"]
                rows.append(
                    (
                        window["label"],
                        f"{window['start']} 至 {window['end']}",
                        f'{run["cost_multiplier"]} 倍',
                        pct(a["gain"]),
                        pct(b["gain"]),
                        pct(a["dd"]),
                        pct(b["dd"]),
                        "通过" if run["passes"] else "未过",
                    )
                )
    state = (
        "已启用"
        if active == proposal["id"]
        else (
            {
                "pass": "前瞻检验通过",
                "failed": "前瞻检验未通过",
                "awaiting_forward": "等待前瞻样本",
            }.get(test.get("verdict"), "已冻结，待检验")
            if test
            else "已冻结，待检验"
        )
    )
    note = "课程示例" if proposal["demo"] else "本地私人复盘"
    actual = "待核对" if f["actual_pnl"] is None else f'{f["actual_pnl"]/100:,.2f}'
    loss = f["largest_loss"]
    loss_note = (
        f'贡献最小的基金为 {escape(loss["code"])}，贡献 {loss["pnl"]/100:,.2f} 元。' if loss else ""
    )
    findings = "".join(f"<li>{escape(x)}</li>" for x in audit.get("findings", [])) if audit else ""
    audit_text = (
        f"<p>{escape(audit['summary'])}</p><ul>{findings}</ul>"
        if audit
        else "<p>等待独立审核。</p>"
    )
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>FundPilot 策略提案</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2f6f7;color:#173b52;font:16px/1.65 "Microsoft YaHei UI",sans-serif}}
main{{max-width:1160px;margin:auto;padding:clamp(16px,4vw,54px)}}header{{background:#103350;color:white;padding:clamp(19px,4vw,40px);border-radius:14px}}
header p{{color:#d2e5ee}}h1,h2,p{{margin:0 0 12px}}p,li{{overflow-wrap:anywhere}}section{{padding:24px 0;border-bottom:1px solid #d2e1e5}}
.table-wrap{{overflow:auto}}table{{border-collapse:collapse;width:100%;background:white}}
td,th{{padding:9px 12px;border-bottom:1px solid #dfe9ec;text-align:left;white-space:nowrap}}th{{background:#e3eef1}}
strong{{color:#067461}}header strong{{color:#acf1df}}.note{{border-left:4px solid #ab7324;padding:12px 14px;background:#fff5e4}}
</style></head><body><main><header><h1>策略改进提案</h1>
<p>{note}　{escape(proposal["id"])}　冻结日 {proposal["frozen_on"]}</p>
<p><strong>{state}</strong>　比较保留行业轮动与暂缓行业 ETF 新增。</p></header>
<section><h2>这次复盘发现了什么</h2>
<p>{escape(f['finding'])}。区间 {escape(' 至 '.join(f['period']))}，账户盈亏 {actual} 元。{loss_note}</p>
<p>计划首笔金额有差异的基金 {len(f['first_mismatch'])} 只，未关联本计划的买卖 {f['unlinked_count']} 笔，费用待核对 {f['fees_unknown']} 笔。</p>
</section><section><h2>候选规则怎样检验</h2>
<p>保持核心组合的分批、择时和退出规则。对照组用 5% 预算做行业轮动，候选组保留同等现金预算。下面两个区间都属于已看过的历史。</p>
{table(["区间","日期","成本场景","基准收益","候选收益","基准回撤","候选回撤","是否双指标达标"],rows,"尚未执行历史验证。")}
<p class="note">冻结后已有 {test.get('observed',0) if test else 0} 个可用交易日，至少要求 {proposal['rule']['forward_sessions']} 个。基准成本和双倍成本下，候选都要达到收益不低于基准、最大回撤不高于基准的要求。</p>
</section><section><h2>独立审核</h2>{audit_text}</section>
<section><h2>启用与回退</h2><p>通过前瞻检验和独立审核后，用户可启用对应版本。启用后，新个人报告会展示本地采用版本，并将行业 ETF 新增上限收紧为零。课程 5% 现金情景与个人配置口径有差异。回退可恢复前一版；既有账本和报告仍按原版本保存。</p></section>
</main></body></html>"""


def main(argv=None, plugin=None):
    p = argparse.ArgumentParser(description="FundPilot 策略改进与版本管理")
    p.add_argument(
        "action", choices=("propose", "evaluate", "audit", "activate", "rollback", "status")
    )
    p.add_argument("--project-root", type=Path, required=True)
    p.add_argument("--account", default="personal")
    p.add_argument("--review", type=Path)
    p.add_argument("--id")
    p.add_argument("--panel", type=Path)
    p.add_argument("--snapshot", type=Path)
    p.add_argument("--confirm", action="store_true")
    args = p.parse_args(argv)
    try:
        root = args.project_root.resolve()
        path = database(root, args.account)
        state = status(path)
        item = args.id
        if args.action == "propose":
            if not args.review:
                raise ValidationError("请选择第十六步的 review.json")
            review = load_json(args.review)
            if review.get("demo") is not (args.account == "course"):
                raise ValidationError("课程复盘请选择 course，个人复盘请选择自己的账本")
            proposal = register(root, review, args.account)
            item = proposal["id"]
            state = write(path, "register", item, proposal)
        elif args.action in {"evaluate", "audit", "activate"}:
            if item not in state["proposals"]:
                raise ValidationError("请选择已有提案编号")
            proposal = state["proposals"][item]
            if args.action == "evaluate":
                state = write(
                    path, "evaluate", item, evaluate(root, proposal, args.panel, args.snapshot)
                )
            elif args.action == "audit":
                if item not in state["evaluations"]:
                    raise ValidationError("请先运行提案验证")
                state = write(
                    path,
                    "audit",
                    item,
                    audit_in_new_session(root, proposal, state["evaluations"][item], plugin),
                )
            elif args.confirm:
                state = write(path, "activate", item)
            else:
                raise ValidationError("请确认启用具体提案编号")
        elif args.action == "rollback":
            if not args.confirm:
                raise ValidationError("请确认回退已启用版本")
            item = state["active"]
            state = write(path, "rollback", item)
        if item and item in state["proposals"]:
            folder = path.parent / item
            if folder.resolve() != folder:
                raise ValidationError("提案路径必须位于本地 runs")
            folder.mkdir(exist_ok=True)
            proposal = state["proposals"][item]
            test = state["evaluations"].get(item)
            audit = state["audits"].get(item)
            report = folder / "report.html"
            dump_json(folder / "proposal.json", proposal)
            if test:
                dump_json(folder / "evaluation.json", test)
            if test:
                dump_json(
                    folder / "audit.json",
                    audit or dict(status="pending", evaluation_sha256=test["fingerprint"]),
                )
            report.write_bytes(render(proposal, test, audit, state["active"]).encode("utf8"))
            print(
                json.dumps(
                    dict(
                        id=item,
                        active=state["active"],
                        report=str(report),
                        verdict=test["verdict"] if test else None,
                    ),
                    ensure_ascii=True,
                )
            )
        else:
            print(
                json.dumps(
                    dict(
                        active=state["active"],
                        previous=state["previous"],
                        proposals=list(state["proposals"]),
                    ),
                    ensure_ascii=True,
                )
            )
        return 0
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        sqlite3.Error,
        subprocess.SubprocessError,
    ) as exc:
        print(f"策略操作失败。{exc}", file=sys.stderr)
        return 2
