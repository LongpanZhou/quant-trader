"""Round 6: three more session switches around QQQ, from published mechanisms.

    python research/daytrade/round6.py          # 2017-2023
    python research/daytrade/round6.py final    # the one run on 2024-2026

From families6.py (59 cells, 2016-2023 only). A cell goes forward if it beats QQQ (CAGR, Sharpe, no deeper drawdown) and the median
Sharpe of the cells next to it is above QQQ's; the Fed rule comes from its paper and has no setting to tune. Fixed before the final run:
  semis   2 if SMH gained more than 0.2% in the first 15 minutes, else 0   (industries lead the market: Hong, Torous & Valkanov 2007)
  relvol  1; from 9:45, when QQQ's first 15 minutes traded more than their 14-day average, 2 if they rose and 0 if they fell
          (relative volume: Zarattini, Barbon & Aziz 2024)
  fomc    1; 2 from 9:31 to 13:55 on days with a scheduled Fed decision    (Lucca & Moench 2015)
`semis` is close to the opening drive (correlation of the added returns 0.59), so it is a variation more than a new source of return.
Same shape, costs and winning conditions as round 5, plus the order-fill model of fills.py at $100,000.
"""
from __future__ import annotations

import sys

import numpy as np

import families6 as G
import fills
import round5
from engine import DEV, FULL, HOLDOUT
from overlay import stats

RULES = {"semis": (G.semis, (15, 0.002)), "relvol": (G.relvol, (1.0, 1)), "fomc": (G.events, ("F", 264))}


def exposures(D) -> dict[str, list[np.ndarray]]:
    return {r: [f(D, d, *a) if d >= 253 else np.ones(D.n[d]) for d in range(len(D.dates))] for r, (f, a) in RULES.items()}


def pair(want: dict) -> list[np.ndarray]:
    """Round 7: half noise area, half opening volume."""
    return [(a + b) / 2 for a, b in zip(want["noise"], want["relvol"])]


def main(final: bool) -> None:
    D = G.Data(FULL[1] if final else DEV[1])
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    vol = np.array([b[4].sum() for b in D.q])
    periods = {"2017-2023": (D.dates >= "2017") & (D.dates <= DEV[1])}
    if final:
        periods["2024-2026"] = (D.dates >= HOLDOUT[0]) & (D.dates <= HOLDOUT[1])
    show = lambda s: f"{s['cagr']:6.1%} / {s['sharpe']:4.2f} / {s['max_dd']:5.1%}"
    base = {p: stats(h[k]) for p, k in periods.items()}
    print("QQQ held  " + "   ".join(f"{p} {show(s)}" for p, s in base.items()))
    for r, want in exposures(D).items():
        x, late = round5.added(D, want, "QQQ"), round5.added(D, want, "QQQ", 1.0, 1)
        real = np.zeros(len(h))
        for d in range(253, len(h)):
            real[d] = fills.day(D.q[d], want[d] - 1, 1e5, D.vol[20][d] / 252**0.5, vol[d - 20: d].mean(), D.prev[d])[0]
        for p, k in periods.items():
            s, a = stats((h + x)[k]), x[k]
            win = s["cagr"] > base[p]["cagr"] and s["sharpe"] > base[p]["sharpe"] and s["max_dd"] <= base[p]["max_dd"]
            print(f"  {r:7s} {p} {show(s)}  {'BEATS' if win else '-    '}  added t {a.mean() / a.std() * len(a)**0.5:5.2f}"
                  f"  1 min later {show(stats((h + late)[k]))}  fill model {show(stats((h + real)[k]))}")


if __name__ == "__main__":
    main("final" in sys.argv[1:])
