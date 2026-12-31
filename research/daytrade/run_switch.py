"""Rerun one session switch around QQQ with custom dates, account size, delay and extra cost. Prints one JSON line.

    python research/daytrade/run_switch.py --slug pair --start 2024-01-02 --end 2024-12-31 --params '{"account": 100000, "late": 0}' --cost 0

Used by the website's day-trade lab, next to run.py. Same rules and order-fill model as realistic.py, so the default settings give the
published figures. The rules' own settings cannot be changed: they were fixed before the 2024-2026 run.
  account  dollars; sets how much of the market's volume each order needs
  late     minutes by which every order of the session is late; the return to 1x at the close is on time
  cost     basis points per side on top of the modelled spread, slippage, impact and fees
"""
from __future__ import annotations

import argparse
import json
from functools import cache

import numpy as np

import realistic
import registry
from engine import FULL, load_panel
from overlay import stats

PARAMS, FIRST = {"account": 100_000, "late": 0}, "2017-01-03"


@cache
def loaded():
    D = realistic.G.Data(FULL[1])
    return D, realistic.exposures(D, load_panel(FULL[1])), realistic.filler(D)


def summary(r: np.ndarray) -> dict:
    s = stats(r)
    return {"cagr": float(s["cagr"]), "sharpe": float(s["sharpe"]), "max_dd": float(s["max_dd"]), "total": float(np.prod(1 + r) - 1), "days": len(r)}


def main(args=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True, choices=realistic.ORDER)
    ap.add_argument("--start", default=FIRST)
    ap.add_argument("--end", default=FULL[1])
    ap.add_argument("--params", default="{}")
    ap.add_argument("--cost", type=float, default=0.0)
    a = ap.parse_args(args)
    given = json.loads(a.params)
    if unknown := set(given) - set(PARAMS):
        raise registry.BadInput(f"unknown parameter(s): {', '.join(sorted(unknown))}")
    p = PARAMS | given
    if not 1_000 <= p["account"] <= 10_000_000:
        raise registry.BadInput("account must be from $1,000 to $10,000,000")
    if p["late"] % 1 or not 0 <= p["late"] <= 60:
        raise registry.BadInput("late must be a whole number of minutes from 0 to 60")
    late = int(p["late"])
    if not a.cost >= 0:
        raise registry.BadInput("cost cannot be negative")
    D, exposures, fill = loaded()
    keep = (D.dates >= max(a.start, FIRST)) & (D.dates <= a.end)
    if keep.sum() < 2:
        raise registry.BadInput("the window needs at least two sessions")
    want = exposures[a.slug]
    if late:
        want = [np.r_[np.ones(late), w[:-late]] for w in want]
    held = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    x, orders = fill(want, p["account"], count=True)
    side = np.array([np.abs(np.diff(np.r_[0.0, w[:-1] - 1, 0.0])).sum() for w in want])
    x = x - np.where(x != 0, side * a.cost / 1e4 * np.array([b[0, 0] for b in D.q]) / D.prev, 0)
    r, h = (held + x)[keep], held[keep]
    return {"ok": True, "slug": a.slug, "params": p | {"late": late}, "cost": a.cost, "dates": D.dates[keep].tolist(),
            "equity": np.cumprod(1 + r).round(6).tolist(), "qqq": np.cumprod(1 + h).round(6).tolist(),
            "stats": summary(r) | {"trades": int(orders[keep].sum()), "days_traded": int((orders[keep] > 0).sum())}, "benchmark": summary(h)}


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (Exception, SystemExit) as e:  # the web route reads the error from stdout
        print(json.dumps({"ok": False, "error": str(e), "input": isinstance(e, registry.BadInput)}))
