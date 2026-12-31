"""Hold QQQ all the time and add one day-trade rule on top.

    python research/daytrade/overlay.py

Fixed before the first run: 100% QQQ held day and night, plus noise-area-tqqq at HALF its own size.
Half, because the full size (up to 1.33x equity in TQQQ, which brokers commonly margin at 75% or more)
would not fit next to a full QQQ position. One variant, no tuning.

Arithmetic on the saved daily returns, not a new simulation:
* the day's return is QQQ's close-to-close return + SIZE x the rule's return after its costs;
* bringing QQQ back to 100% each day costs 2 bp on the amount traded;
* the borrowed part is closed every evening, so no overnight interest is charged;
* drawdowns use daily closes for both, so intraday drops are deeper than shown.
Neither period is a clean test: the rule's 2024-2026 result was already known when this was written.
"""
from __future__ import annotations

import json

import numpy as np

import registry
from engine import DEV, FULL, HOLDOUT

SLUG, SIZE, REBALANCE_COST = "noise-area-tqqq", 0.5, 2 / 1e4
SITE = registry.HERE.parents[1] / "web" / "public" / "data" / "daytrade" / f"{SLUG}.json"


def daily(equity: list[float]) -> np.ndarray:
    e = np.r_[1.0, equity]
    return e[1:] / e[:-1] - 1


def stats(r: np.ndarray) -> dict:
    eq = np.cumprod(1 + r)
    return {"cagr": eq[-1] ** (252 / len(r)) - 1, "sharpe": r.mean() / r.std() * 252**0.5,
            "max_dd": (1 - eq / np.maximum.accumulate(np.r_[1.0, eq])[1:]).max()}


def main() -> None:
    curve = json.loads(SITE.read_text(encoding="utf-8"))["curve"]
    dates, rule, qqq = np.array(curve["dates"]), daily(curve["equity"]), daily(curve["qqq"])
    extra = SIZE * rule
    both = qqq + extra - REBALANCE_COST * np.abs(extra)
    for name, (a, b) in {"2016-2023": DEV, "2024-2026": HOLDOUT, "2016-2026": FULL}.items():
        k = (dates >= a) & (dates <= b)
        q, o = stats(qqq[k]), stats(both[k])
        beats = o["cagr"] > q["cagr"] and o["sharpe"] > q["sharpe"] and o["max_dd"] <= q["max_dd"]
        print(f"{name}  correlation {np.corrcoef(rule[k], qqq[k])[0, 1]:+.2f}  beats QQQ: {beats}")
        for label, s in (("QQQ", q), ("QQQ + rule", o)):
            print(f"  {label:11s} CAGR {s['cagr']:6.1%}  Sharpe {s['sharpe']:.2f}  max drawdown {s['max_dd']:.1%}")
    for y in np.unique([d[:4] for d in dates]):
        k = np.char.startswith(dates, y)
        print(f"  {y}  QQQ {np.prod(1 + qqq[k]) - 1:7.1%}   QQQ + rule {np.prod(1 + both[k]) - 1:7.1%}")


if __name__ == "__main__":
    main()
