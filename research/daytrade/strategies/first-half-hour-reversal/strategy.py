"""First half-hour, cross-sectional: buy the weakest stocks and short the strongest.

The direction (reversal, not continuation) was chosen before any result was seen, because Heston, Korajczyk & Sadka (2010) find that US stocks which beat the others
in one half-hour lag them over the next hours. `direction` = +1 would trade continuation.
"""
from __future__ import annotations

import numpy as np

from engine import Orders

META = {
    "name": "First half-hour reversal",
    "tagline": "At 10:00 buy the ten weakest stocks, short the ten strongest",
    "family": "The open",
    "hypothesis": "Early moves relative to the index are partly temporary price pressure, so the first half-hour's "
                  "winners lag its losers over the rest of the day. Direction chosen from the literature before "
                  "seeing results; the source itself doubts that it pays after costs.",
    "rules": [
        "At 10:00, rank members by their return since the 9:30 open minus QQQ's (the ranking is the same without QQQ).",
        "Buy the 10 weakest and short the 10 strongest at the 10:00 open, 5% of equity each: 50% long, 50% short.",
        "No stop and no target; close everything at the end of the day.",
    ],
    "sources": [{"title": "Heston, Korajczyk & Sadka (2010), Intraday Patterns in the Cross-section of Stock Returns",
                 "url": "https://arxiv.org/abs/1005.3535"}],
}
PARAMS = {"minutes": 30, "names": 10, "exit_minute": 390, "direction": -1}
NEIGHBOURS = {"names": [5, 10, 20], "exit_minute": [60, 150, 390]}
VARIANTS_TRIED = 7  # the first specification, kept, plus 6 one-parameter changes (see report.md)


def signals(panel, minutes: int, names: int, exit_minute: int, direction: int) -> Orders:
    q = panel.sym("QQQ")
    rows = []
    for d in range(len(panel.dates)):
        o = np.asarray(panel.open[d][:, 0], dtype=np.float64)
        c = np.asarray(panel.close[d][:, minutes - 1], dtype=np.float64)
        with np.errstate(all="ignore"):
            rel = c / o - 1
        rel = rel - rel[q]
        picks = np.flatnonzero(panel.tradable[d] & np.isfinite(rel))
        if len(picks) < 2 * names:
            continue
        ranked = picks[np.argsort(-rel[picks], kind="stable")]
        for strong, weak in zip(ranked[:names], ranked[::-1][:names]):
            for s, side in ((strong, direction), (weak, -direction)):
                rows.append({"day": d, "sym": s, "signal_bar": minutes - 1, "side": side,
                             "weight": 0.5 / names, "exit_bar": exit_minute - 1})
    return Orders.from_rows(rows)
