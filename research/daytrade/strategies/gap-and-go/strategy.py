"""Gap and go: follow a large overnight gap when opening volume says there is news.

The gap is measured in units of the stock's own daily volatility. The first minutes must
be unusually busy and must close beyond the open in the gap's direction. The exact rule is
ours; the cited papers support its two ingredients (volume marks news, news drifts).
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import daily_vol, prev_close, relative_opening_volume

META = {
    "name": "Gap and go",
    "tagline": "Follow big overnight gaps that open on unusual volume",
    "family": "The open",
    "hypothesis": "A large gap on unusual opening volume is a reaction to news; investors absorb news slowly, "
                  "so if the first minutes confirm the gap the move continues for the rest of the day.",
    "rules": [
        "At 9:35, keep members that opened at least 1 daily standard deviation (previous 20 days) away from the previous close.",
        "Their first-5-minute volume must be at least 2x its 14-day average, and the 9:35 price must be beyond the open in the gap's direction.",
        "Of those, trade the 10 with the highest relative volume, in the gap's direction.",
        "Enter at the 9:35 open. Stop at the far end of the first 5 minutes' range; no target; close at the end of the day.",
        "1/10 of equity per trade, no leverage.",
    ],
    "sources": [
        {"title": "Chan (2003), Stock price reaction to news and no-news: drift and reversal after headlines",
         "url": "https://ideas.repec.org/a/eee/jfinec/v70y2003i2p223-260.html"},
        {"title": "Zarattini, Barbon & Aziz (2024), A Profitable Day Trading Strategy For The U.S. Equity Market",
         "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284"},
    ],
}
PARAMS = {"minutes": 5, "min_gap_vol": 1.0, "min_rel_volume": 2.0, "top": 10}
NEIGHBOURS = {"min_gap_vol": [0.5, 1.0, 2.0], "min_rel_volume": [1.5, 2.0, 3.0]}
VARIANTS_TRIED = 7  # the first specification, kept, plus 6 one-parameter changes (see report.md)


def signals(panel, minutes: int, min_gap_vol: float, min_rel_volume: float, top: int) -> Orders:
    rel = relative_opening_volume(panel, minutes)
    with np.errstate(all="ignore"):
        gap = panel.daily("open") / prev_close(panel) - 1  # today's open: known at 9:30
        size = np.abs(gap) / daily_vol(panel)
    rows = []
    for d in range(len(panel.dates)):
        picks = np.flatnonzero(panel.tradable[d] & (size[d] >= min_gap_vol) & (rel[d] >= min_rel_volume))
        if not len(picks):
            continue
        o, h, lo, c = (np.asarray(x[d][:, :minutes], dtype=np.float64)
                       for x in (panel.open, panel.high, panel.low, panel.close))
        side = np.sign(gap[d])
        picks = picks[side[picks] * (c[picks, -1] - o[picks, 0]) > 0]
        for s in picks[np.argsort(-rel[d, picks], kind="stable")][:top]:
            rows.append({"day": d, "sym": s, "signal_bar": minutes - 1, "side": side[s], "weight": 1 / top,
                         "stop": lo[s].min() if side[s] > 0 else h[s].max()})
    return Orders.from_rows(rows)
