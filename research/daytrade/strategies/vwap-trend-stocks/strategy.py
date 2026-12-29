"""VWAP trend on Nasdaq-100 stocks, one entry a day.

Zarattini & Aziz (2023) hold QQQ long above the session VWAP and short below it, and flip
on every cross. That is many trades a day. Here the same idea is spent only where it
should be strongest: the stocks furthest from VWAP after the first hour, once a day.
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import daily_vol, day_bars, vwap

META = {
    "name": "VWAP trend: strongest stocks",
    "tagline": "One trade a day in the 10 stocks stretched furthest from VWAP",
    "family": "Intraday trend",
    "hypothesis": "A stock far from its VWAP after an hour, relative to its own volatility, has a one-sided order flow "
                  "that is not finished; it keeps going until price crosses back through VWAP.",
    "rules": [
        "At 10:30, score each member: (price / session VWAP - 1) / its 20-day daily volatility.",
        "Take the 10 largest absolute scores: long above VWAP, short below.",
        "Enter at the next minute's open with 1/10 of equity each, no leverage.",
        "Exit after the first 1-minute close on the other side of VWAP, otherwise at the close. No re-entry.",
    ],
    "sources": [{"title": "Zarattini & Aziz (2023), Volume Weighted Average Price (VWAP) The Holy Grail for Day "
                          "Trading Systems",
                 "url": "https://ssrn.com/abstract=4631351"}],
}
PARAMS = {"minutes": 60, "top": 10}
NEIGHBOURS = {"minutes": [30, 60, 120], "top": [5, 10, 20]}
VARIANTS_TRIED = 7  # this rule, its 4 neighbours, hold-to-close, and the published always-in rule on QQQ


def signals(panel, minutes: int, top: int) -> Orders:
    vol = daily_vol(panel)
    t = minutes - 1
    rows = []
    for d in range(len(panel.dates)):
        if not panel.tradable[d].any():
            continue
        b = day_bars(panel, d)
        c, vw = b["close"], vwap(b)
        with np.errstate(all="ignore"):
            score = (c[:, t] / vw[:, t] - 1) / vol[d]
        picks = np.flatnonzero(panel.tradable[d] & np.isfinite(score) & (score != 0))
        picks = picks[np.argsort(-np.abs(score[picks]), kind="stable")][:top]
        for s in picks:
            side = np.sign(score[s])
            back = np.flatnonzero(side * (c[s, t + 1:] - vw[s, t + 1:]) < 0)
            rows.append({"day": d, "sym": s, "signal_bar": t, "side": side, "weight": 1 / top,
                         "exit_bar": t + 1 + back[0] if len(back) else 9999})
    return Orders.from_rows(rows)
