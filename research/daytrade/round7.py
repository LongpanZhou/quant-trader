"""Round 7: no single new rule qualified, two mixes of rules instead.

    python research/daytrade/round7.py          # 2017-2023
    python research/daytrade/round7.py final    # the one run on 2024-2026

families7.py tried 53 cells on 2016-2023; none beat QQQ on CAGR, Sharpe and drawdown. Fixed here before any mix was run:
  pair   half noise area, half opening volume (both already known on 2024-2026, so there this is arithmetic, not a test)
  trio   a third each of noise area, opening volume and ratesdown(60 minutes, 0.2%): more QQQ when Treasuries (TLT) rose in the first
         hour, none when they fell. Only that third is unseen on 2024-2026.
Equal weights, one netted order. A mix goes to the final run only if it beats QQQ on all three measures in 2017-2023. Full fill model, $100,000.
"""
from __future__ import annotations

import sys

import numpy as np

import families6 as G
import families7 as S
from engine import DEV, FULL
from luck import adjusted
from overlay import stats
from round4 import noise_on


def exposures(D) -> dict[str, list[np.ndarray]]:
    noise = [1 + x for x in noise_on(D.q)]
    relvol, rates = S.wanted(D, G.relvol, (1.0, 1)), S.wanted(D, S.ratesdown, (60, 0.002))
    return {"noise": noise, "relvol": relvol, "rates": rates,
            "pair": [(a + b) / 2 for a, b in zip(noise, relvol)],
            "trio": [(a + b + c) / 3 for a, b, c in zip(noise, relvol, rates)]}


def main(final: bool) -> None:
    D = S.Data(FULL[1] if final else DEV[1])
    h, added = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]], S.scorer(D)
    x = {r: added(w) for r, w in exposures(D).items()}
    for p, k in {"2017-2023": (D.dates >= "2017") & (D.dates < "2024"), "2024-2026": D.dates >= "2024"}.items():
        if not k.any():
            continue
        base = stats(h[k])
        print(f"{p}\n  {'QQQ':7s} {base['cagr']:6.1%} / {base['sharpe']:.2f} / {base['max_dd']:.1%}")
        for r, v in x.items():
            s = stats((h + v)[k])
            win = s["cagr"] > base["cagr"] and s["sharpe"] > base["sharpe"] and s["max_dd"] <= base["max_dd"]
            t, alone, _ = adjusted(v[k][:, None])
            print(f"  {r:7s} {s['cagr']:6.1%} / {s['sharpe']:.2f} / {s['max_dd']:.1%}  added t {t[0]:5.2f}, chance of luck alone {alone[0]:.1%}  {'BEATS' if win else ''}")


if __name__ == "__main__":
    main("final" in sys.argv[1:])
