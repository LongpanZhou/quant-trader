"""Gap fade: trade an overnight gap back toward the previous close when volume is ordinary.

Stuebinger & Schneider (2019) fade the ten most extreme S&P 500 gaps for the first 120
minutes. Differences: gaps are ranked by size in daily volatilities instead of a jump
test, only gaps on ordinary opening volume are faded, entry waits for that volume to be
known instead of using the opening price, and there is no index hedge.
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import daily_vol, prev_close, relative_opening_volume

META = {
    "name": "Gap fade",
    "tagline": "Fade overnight gaps that open on ordinary volume, back to yesterday's close",
    "family": "The open",
    "hypothesis": "A gap without unusual volume carries no news: it is temporary order imbalance at the open, "
                  "so price drifts back toward the previous close during the first two hours.",
    "rules": [
        "At 9:35, keep members that opened at least 0.5 daily standard deviations (previous 20 days) away from the previous close.",
        "Their first-5-minute volume must be below its 14-day average, and the gap must still be open; take the 10 largest gaps in standard deviations.",
        "Enter at the 9:35 open against the gap: short a gap up, buy a gap down.",
        "Target the previous close; stop the same distance the other way; otherwise exit at 11:30.",
        "1/10 of equity per trade, no leverage.",
    ],
    "sources": [
        {"title": "Stübinger & Schneider (2019), Statistical Arbitrage with Mean-Reverting Overnight Price Gaps "
                  "on High-Frequency Data of the S&P 500", "url": "https://doi.org/10.3390/jrfm12020051"},
        {"title": "Chan (2003), Stock price reaction to news and no-news: drift and reversal after headlines",
         "url": "https://ideas.repec.org/a/eee/jfinec/v70y2003i2p223-260.html"},
        {"title": "Berkman, Koch, Tuttle & Zhang (2012), Paying Attention: Overnight Returns and the Hidden Cost "
                  "of Buying at the Open", "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1625495"},
    ],
}
PARAMS = {"minutes": 5, "min_gap_vol": 0.5, "max_rel_volume": 1.0, "top": 10, "stop_gap": 1.0, "exit_minute": 120}
NEIGHBOURS = {"min_gap_vol": [0.25, 0.5, 1.0], "exit_minute": [60, 120, 390]}
VARIANTS_TRIED = 8  # the first specification, kept, plus 7 one-parameter changes (see report.md)


def signals(panel, minutes: int, min_gap_vol: float, max_rel_volume: float, top: int, stop_gap: float,
            exit_minute: int) -> Orders:
    rel, pc = relative_opening_volume(panel, minutes), prev_close(panel)
    with np.errstate(all="ignore"):
        gap = panel.daily("open") / pc - 1  # today's open: known at 9:30
        size = np.abs(gap) / daily_vol(panel)
    rows = []
    for d in range(len(panel.dates)):
        # rel > 0: the stock has traded. Before its first trade the panel back-fills the open from the future.
        picks = np.flatnonzero(panel.tradable[d] & (size[d] >= min_gap_vol) & (rel[d] > 0) & (rel[d] < max_rel_volume))
        if not len(picks):
            continue
        px = np.asarray(panel.close[d][:, minutes - 1], dtype=np.float64)
        side = -np.sign(gap[d])
        room = side * (pc[d] - px)  # distance still to travel to the previous close
        picks = picks[room[picks] > 0]
        for s in picks[np.argsort(-size[d, picks], kind="stable")][:top]:
            rows.append({"day": d, "sym": s, "signal_bar": minutes - 1, "side": side[s], "weight": 1 / top,
                         "target": pc[d, s], "stop": px[s] - side[s] * stop_gap * room[s],
                         "exit_bar": exit_minute - 1})
    return Orders.from_rows(rows)
