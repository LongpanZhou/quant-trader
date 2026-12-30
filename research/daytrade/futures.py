"""Would noise-area-momentum work in Nasdaq futures, alone or next to the repo's trend strategy?

    python research/daytrade/futures.py

Fixed before the first run. The signal and its settings are the frozen round-1 rule (14 days, band 1, half-hourly).
Only the instrument changes: micro Nasdaq futures (MNQ) instead of QQQ, so costs fall and size can exceed the account.
* Headline cost 1 bp per side. Fees (about $0.61) plus half a spread are far below that at today's index level,
  but were near it in 2017, when a contract was worth a fifth as much. 0.5 bp and 2 bp are shown for scale.
* QQQ's own minutes stand in for the future. No futures data was used: basis, roll and margin are ignored.
* The core is nasdaq-leveraged-trend, from the site's saved daily curve (real QQQ, TQQQ and BIL).
* QQQ includes dividends. Everything is compared from 2016-12-28, when the core's record starts.
* Adding parts is arithmetic on daily returns; drawdowns use daily closes.
Target: higher CAGR and Sharpe than QQQ with no deeper drawdown, in both periods. "Core + rule" is also compared
with the core alone, since that is what it would replace.
Not a clean test: 2024-2026 results of this rule and of the core were known when this was written.
"""
from __future__ import annotations

import json

import numpy as np

import registry
from engine import DEV, FULL, HOLDOUT, load_bars, load_panel, simulate
from evaluate import take
from overlay import stats

CORE = registry.HERE.parents[1] / "web" / "public" / "data" / "nasdaq-leveraged-trend" / "10y.json"
COSTS = (1.0, 0.5, 2.0)


def main() -> None:
    s = registry.load("noise-area-momentum")
    panel = load_panel(FULL[1])
    orders = s.signals(panel, **s.PARAMS)
    bars = load_bars(panel, orders)
    series = json.loads(CORE.read_text(encoding="utf-8"))["series"]
    dates = np.array([x["date"] for x in series])[1:]
    core, qqq = (np.diff([x[k] for x in series]) / np.array([x[k] for x in series])[:-1] for k in ("strategy", "qqq"))
    keep = dates <= HOLDOUT[1]
    dates, core, qqq = dates[keep], core[keep], qqq[keep]
    for cost in COSTS:
        runs = {n: simulate(panel, take(orders, weight=orders.weight * n), *FULL, cost, max_gross=n, bars=bars) for n in (1, 2)}
        at = np.searchsorted(runs[1]["dates"], dates)
        assert (runs[1]["dates"][at] == dates).all(), "the core and the panel have different sessions"
        rule = {n: r["ret"][at] for n, r in runs.items()}
        rows = {"QQQ": qqq, "rule 1x": rule[1], "rule 2x": rule[2], "QQQ + rule 1x": qqq + rule[1],
                "core": core, "core + rule 1x": core + rule[1]}
        for name, (a, b) in {"2017-2023": DEV, "2024-2026": HOLDOUT}.items():
            k = (dates >= a) & (dates <= b)
            q = stats(qqq[k])
            print(f"\n{name}, {cost:g} bp per side; correlation of rule with QQQ {np.corrcoef(rule[1][k], qqq[k])[0, 1]:+.2f}, "
                  f"with core {np.corrcoef(rule[1][k], core[k])[0, 1]:+.2f}")
            for label, r in rows.items():
                x = stats(r[k])
                beats = x["cagr"] > q["cagr"] and x["sharpe"] > q["sharpe"] and x["max_dd"] <= q["max_dd"]
                print(f"  {label:15s} CAGR {x['cagr']:6.1%}  Sharpe {x['sharpe']:.2f}  max drawdown {x['max_dd']:5.1%}  {'beats QQQ' if beats else ''}")
        if cost == COSTS[0]:
            print("\nyear     QQQ    rule    core  core+rule")
            for y in np.unique([d[:4] for d in dates]):
                k = np.char.startswith(dates, y)
                if k.sum() > 20:
                    print(y, *(f"{np.prod(1 + rows[r][k]) - 1:7.1%}" for r in ("QQQ", "rule 1x", "core", "core + rule 1x")))


if __name__ == "__main__":
    main()
