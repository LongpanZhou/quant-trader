"""Cross-sectional intraday reversal: long the morning's laggards, short its leaders.

Every stock's return from the open is ranked against the other index members at one fixed
time. Equal money goes into both tails, so the market move cancels and what is left is the
pay for taking the other side of one-sided order flow.
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import day_bars

META = {
    "name": "Relative reversal",
    "tagline": "Long the morning's laggards, short its leaders",
    "family": "Relative value",
    "hypothesis": "Stocks pushed furthest from the group by one-sided order flow give part of it back once the flow "
                  "ends; the reversal pays whoever supplied the liquidity.",
    "rules": [
        "At 10:30, rank all tradable index members by their return since the 9:30 open.",
        "Buy the 10 weakest and short the 10 strongest at the next minute's open, 5% of equity each.",
        "Long and short money are equal, so the book is dollar neutral; no stop and no target.",
        "Exit everything after 120 minutes; one round trip per day, no leverage.",
    ],
    "sources": [
        {"title": "Nagel (2012), Evaporating Liquidity",
         "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1988706"},
        {"title": "Heston, Korajczyk & Sadka (2010), Intraday Patterns in the Cross-section of Stock Returns",
         "url": "https://arxiv.org/abs/1005.3535"},
    ],
}
PARAMS = {"window": 60, "hold": 120, "per_side": 10}
NEIGHBOURS = {"window": [30, 60, 120], "hold": [60, 120, 240]}
VARIANTS_TRIED = 7  # base; window 30, 120; hold 60, 240; 5 per side; window 30 with hold 30


def signals(panel, window: int, hold: int, per_side: int) -> Orders:
    rows = []
    t = window - 1
    for d in range(len(panel.dates)):
        b = day_bars(panel, d)
        with np.errstate(all="ignore"):
            move = b["close"][:, t] / b["open"][:, 0] - 1
        ok = np.flatnonzero(panel.tradable[d] & np.isfinite(move))
        if len(ok) < 4 * per_side:
            continue
        order = ok[np.argsort(move[ok], kind="stable")]
        for lag, lead in zip(order[:per_side], order[::-1][:per_side]):
            for s, side in ((lag, 1), (lead, -1)):
                rows.append({"day": d, "sym": s, "signal_bar": t, "side": side, "weight": 0.5 / per_side,
                             "exit_bar": t + hold})
    return Orders.from_rows(rows)
