"""Paired historical experiments on a fixed reference allocation."""

from collections import Counter
from math import prod
from statistics import mean
from .backtest import INITIAL, TARGET, OLD, CASES, Portfolio, compile_signals, summary, tranches
from .execution import rebalance_review


def overweight(book, state, weights, previous):
    # Value positions at the latest *available* NAV for each fund, including QDII.
    rows = {}
    buckets = {}
    for k, v in book.q.items():
        asset = book.p["funds"][k]["asset"]
        value = round(v * book.price(k, state["funds"][k][-1]) * 100) if v else 0
        rows[k] = dict(asset=asset, current=value)
        b = buckets.setdefault(asset, dict(current=0, target=0))
        b["current"] += value
        b["target"] += round(weights.get(k, 0) * previous / INITIAL * 100)
    excess = rebalance_review(
        dict(rows=rows, buckets=buckets, cap=round(0.30 * previous * 100)), round(previous * 100)
    )
    return {k: v / rows[k]["current"] for k, v in excess.items() if v}


def simulate(p, signals, key, start=None, end=None, cost=1, legacy=False):
    if key not in CASES:
        raise ValueError(key)
    start = p["start"] if start is None else start
    end = len(p["days"]) if end is None else end
    book = Portfolio(p, start, legacy, cost)
    weights = {k: v * (0.8 if key == "passive" else 1) for k, v in TARGET.items()}
    satellite = key in ("full", "noheat", "nostop", "notrim", "profit", "cash5")
    rotation = satellite and key != "cash5"
    stops = key in ("stop", "base") or (satellite and key != "nostop")
    trim = key == "base" or (satellite and key != "notrim")
    timing = key not in ("hold", "passive", "dca", "split")
    if satellite:
        book.reserve = 5000
        book.cash -= 5000
        weights["110020"] -= 5000
    if legacy:
        weights["110020"] -= OLD["000051"]
        weights["000051"] = OLD["000051"]
    amounts = {k: v - (OLD.get(k, 0) if legacy else 0) for k, v in weights.items()}

    def schedule(k, amount):
        cents = round(amount * 100)
        if not cents:
            return []
        if key in ("hold", "passive"):
            return [amount]
        if key == "dca":
            return [cents // 12 / 100] * 11 + [(cents - 11 * (cents // 12)) / 100]
        return [v / 100 for v in tranches(cents, p["funds"][k]["asset"])]

    orders = {k: schedule(k, v) for k, v in amounts.items()}
    filled = Counter()
    ready = Counter()
    reduced = set()
    profit_taken = set()
    nav = []
    idle = []
    months = 0
    for i in range(start, end):
        state = signals[i]
        monthly = state["monthly"] or i == start
        months += monthly
        book.cash += sum(v for d, v in book.pending if d <= i)
        book.pending = [pair for pair in book.pending if pair[0] > i]
        prev = book.value(i - 1)
        # Overseas NAVs are reported later. Do not gate orders on an unpublished valuation.
        prev += book.q["050025"] * (book.price("050025", i - 3) - book.price("050025", i - 1))
        frozen = timing and prev <= 0.85 * INITIAL
        trims = overweight(book, state, weights, prev) if trim and monthly else {}
        if rotation:
            pick = state.get("unfiltered" if key == "noheat" else "pick")
            book.rotate(i, None if frozen else pick, state["monthly"])
        for k, queue in orders.items():
            trend, allowed, add_ok, signal, t = state["funds"][k]
            if signal == "hold":
                reduced.discard(k)
            if book.q[k]:
                if stops and signal == "exit":
                    if book.sell(k, i, t, 1, "回撤退出"):
                        # Re-stage no more than proceeds + the unspent original installments.
                        orders[k] = schedule(k, min(weights[k], sum(queue) + book.pending[-1][1]))
                        ready[k] = i + 20
                        filled[k] = 0
                        profit_taken.discard(k)
                    continue
                if stops and signal == "trim" and k not in reduced:
                    if book.sell(k, i, t, 0.25, "回撤减仓"):
                        reduced.add(k)
                    continue
                basis = sum(row[2] for row in book.lots[k])
                if (
                    key == "profit"
                    and k not in profit_taken
                    and book.q[k] * book.price(k, t) >= 1.2 * basis
                ):
                    if book.sell(k, i, t, 0.25, "实验止盈"):
                        profit_taken.add(k)
                    continue
                if k in trims:
                    book.sell(k, i, t, trims[k], "超配减持")
                    continue
            if not queue or frozen or i < ready[k]:
                continue
            if timing and (
                not (trend if key in ("trend", "noheat") else allowed) or (filled[k] and not add_ok)
            ):
                continue
            if key == "dca":
                n = min(12, months) - filled[k]
                if n < 1:
                    continue
            else:
                n = 1
            if book.buy(
                k,
                i,
                t,
                sum(queue[:n]),
                "定投" if key == "dca" else "首笔" if not filled[k] else "加仓",
            ):
                del queue[:n]
                filled[k] += n
                if key not in ("hold", "dca"):
                    ready[k] = i + (5 if filled[k] == 1 else 10)
        if min(book.cash, book.reserve) < -1e-6:
            raise ValueError("Borrowing")
        nav.append(book.value(i))
        idle.append((book.cash + book.reserve + sum(v for _, v in book.pending)) / nav[-1])
    stats = summary(nav, p["days"][start:end])
    stats.update(
        fee=sum(v["fee"] for v in book.events),
        orders=len(book.events),
        turnover=sum(v["gross"] for v in book.events) / INITIAL,
        idle=mean(idle),
        blocked=book.blocked,
    )
    return dict(stats=stats, nav=nav, events=book.events)


def regimes(nav, states):
    returns = [v / u - 1 for u, v in zip([INITIAL] + nav, nav)]
    return {
        r: prod(1 + x for x, s in zip(returns, states) if s == r) - 1 for r in sorted(set(states))
    }


def experiment(p):
    signals = compile_signals(p)
    days = p["days"]
    start = p["start"]
    states = [s["regime"] for s in signals.values()]
    runs = {}
    focus = ["hold", "dca", "base", "cash5", "full"]
    starts = [i for i, s in signals.items() if s["monthly"] and i + 242 <= len(days)]
    split = next(i for i, d in enumerate(days) if d >= "2025-01-01")
    longer = [i for i in starts if i + 484 <= len(days)]
    for k in CASES:
        run = simulate(p, signals, k)
        run["regimes"] = regimes(run["nav"], states)
        if k in focus:
            run["sensitivity"] = [simulate(p, signals, k, cost=c)["stats"] for c in (0, 2)]
            run["late"] = simulate(p, signals, k, start=split)["stats"]
            run["early"] = simulate(p, signals, k, end=split)["stats"]
            run["legacy"] = simulate(p, signals, k, legacy=True)["stats"]
            run["two_year"] = [
                simulate(p, signals, k, start=i, end=i + 484)["stats"] for i in longer
            ]
            run["rolling"] = [
                simulate(p, signals, k, start=i, end=i + 242)["stats"] for i in starts
            ]
        runs[k] = run
    monthly = [
        dict(
            date=days[i],
            signal=days[i - 1],
            coverage=s["coverage"],
            market=s["market"],
            pick=s["pick"],
            unfiltered=s["unfiltered"],
        )
        for i, s in signals.items()
        if s["monthly"]
    ]
    return dict(
        days=days[start:],
        states=states,
        labels=CASES,
        initial=INITIAL,
        months=monthly,
        coverage=[s["coverage"] for s in signals.values()],
        runs=runs,
        windows=[days[i] for i in starts],
        long_windows=[days[i] for i in longer],
        funds={k: f["name"] for k, f in p["funds"].items()},
        etfs={
            k: {field: v[field] for field in ("name", "theme", "tracks")}
            for k, v in p["etfs"].items()
        },
    )
