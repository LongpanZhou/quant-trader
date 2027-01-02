"""The permanent portfolio against the "stable" bar of PLAN4.md in 1972-2000, before the book. Points 2 to 4 of the bar, unchanged.
The years 1972-1986 had not been looked at for it; 1987-2000 had (Sharpe 0.38 on slightly different data).

    python research/foundations/stress_early.py
"""
import json
from pathlib import Path

import pandas as pd

import batch_test as B
import mix_test as M

d, rf = M.legs()
out = {}
for name, lo, hi in (("1972-2000", "1972-01", "2000-08"), ("1975-2000, gold legal to own", "1975-01", "2000-08"), ("1972-2026", "1972-01", "2026-10")):
    r = d[["mkt", "bond", "gold"]].loc[lo:hi]
    x = M.portfolio(r, {"mkt": .25, "bond": .25, "gold": .25})
    s, pos = B.stable(x)
    g, dd = M.growth(x, rf)
    gm, dm = M.growth(r.mkt, rf)
    worst = min(B.sharpe(x.iloc[i:i + 120]) for i in range(len(x) - 119))
    out[name] = {"sharpe": s[0], "halves": s[1:], "stocks_sharpe": B.sharpe(r.mkt), "5y_positive": pos, "worst_10y_sharpe": worst, "cagr": g, "drawdown": dd,
                 "stocks_cagr": gm, "stocks_drawdown": dm, "points_2_3_4": [s[0] >= .5 and min(s[1:]) >= .3, pos >= .95, dd >= dm / 2]}
    print(name, {k: ([round(z, 3) for z in v] if isinstance(v, list) else round(v, 3)) for k, v in out[name].items()})
(Path(__file__).parent / "stress_early.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
