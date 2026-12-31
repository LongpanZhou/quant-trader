"""Rerun one day-trade strategy with custom dates, cost and parameters. Prints one JSON line.

    python research/daytrade/run.py --slug orb-stocks-in-play --start 2020-01-02 --end 2020-12-31 \
        --params '{"top": 10}' --cost 2

Used by the website's day-trade lab (web/app/api/daytrade-backtest).
"""
from __future__ import annotations

import argparse
import json

import registry
from engine import FULL, buy_hold, load_panel, simulate, stats


def main() -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--start", default=FULL[0])
    ap.add_argument("--end", default=FULL[1])
    ap.add_argument("--params", default="{}")
    ap.add_argument("--cost", type=float, default=2.0)
    a = ap.parse_args()
    s = registry.load(a.slug)
    given = json.loads(a.params)
    unknown = set(given) - set(s.PARAMS)
    if unknown:
        raise registry.BadInput(f"unknown parameter(s): {', '.join(sorted(unknown))}")
    if broken := [k for k, v in s.PARAMS.items() if isinstance(v, int) and float(given.get(k, v)) % 1]:
        raise registry.BadInput(f"{', '.join(broken)} must be a whole number")   # cutting 0.5 to 0 would give a made-up result
    params = {k: type(v)(given.get(k, v)) for k, v in s.PARAMS.items()}
    panel = load_panel(min(a.end, FULL[1]))
    res = simulate(panel, s.signals(panel, **params), a.start, a.end, a.cost, s.MAX_GROSS)
    if len(res["dates"]) < 2:
        raise registry.BadInput("the window needs at least two sessions")
    q = buy_hold(panel, "QQQ", a.start, a.end)
    return {"ok": True, "slug": a.slug, "params": params, "cost": a.cost, "dates": res["dates"].tolist(),
            "equity": [round(float(x), 6) for x in res["equity"]], "qqq": [round(float(x), 6) for x in q["equity"]],
            "stats": stats(res), "benchmark": stats(q)}


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (Exception, SystemExit) as e:  # the web route reads the error from stdout
        print(json.dumps({"ok": False, "error": str(e), "input": isinstance(e, registry.BadInput)}))
