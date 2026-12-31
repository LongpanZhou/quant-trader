"""Market intraday momentum on QQQ: the first half hour predicts the last one.

After Gao, Han, Li & Zhou (2018). The return from yesterday's close to 10:00 sets the side
of a trade held only for the last 30 minutes of the session.
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import prev_close

META = {
    "name": "Last half-hour momentum",
    "tagline": "The move to 10:00 sets the side for the final 30 minutes",
    "family": "Intraday trend",
    "hypothesis": "Investors who rebalance late, and traders who act late on the morning's news, push the last half "
                  "hour in the same direction as the overnight-plus-first-half-hour move.",
    "rules": [
        "At 10:00, measure QQQ's return since yesterday's close.",
        "30 minutes before the close (15:30; 12:30 on half days) buy QQQ if it was positive, short it if negative.",
        "100% of equity, no leverage, no stop. Close at the end of the session.",
    ],
    "sources": [{"title": "Gao, Han, Li & Zhou (2018), Market intraday momentum, Journal of Financial Economics 129(2)",
                 "url": "https://ideas.repec.org/a/eee/jfinec/v129y2018i2p394-414.html"}],
}
PARAMS = {"first": 30, "last": 30, "min_move": 0.0}
NEIGHBOURS = {"first": [15, 30, 60], "last": [15, 30, 60], "min_move": [0.0, 0.005, 0.01]}
VARIANTS_TRIED = 9  # published rule, its 6 neighbours, 12th-half-hour confirmation, stock cross-section


def signals(panel, first: int, last: int, min_move: float) -> Orders:
    s = panel.sym("QQQ")
    pc = prev_close(panel)[:, s]
    rows = []
    for d in range(1, len(panel.dates)):
        r = panel.close[d, s, first - 1] / pc[d] - 1
        if abs(r) > min_move:  # also false when r is NaN
            rows.append({"day": d, "sym": s, "signal_bar": int(panel.nbars[d]) - last - 1, "side": np.sign(r),
                         "weight": 1.0})
    return Orders.from_rows(rows)
