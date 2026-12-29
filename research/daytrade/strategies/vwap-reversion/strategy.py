"""Fade a stock that is stretched far from its session VWAP on ordinary volume.

The stretch is measured in the stock's own 14-day ATR. Volume so far today is compared with
the same minutes of the previous 14 sessions: a move on normal volume is taken as a
temporary imbalance, a move on heavy volume as news, which is left alone.
"""
from __future__ import annotations

from collections import deque

import numpy as np

from engine import Orders
from features import atr, day_bars, vwap

META = {
    "name": "VWAP reversion",
    "tagline": "Fade a stretch from VWAP when volume is ordinary",
    "family": "Mean reversion",
    "hypothesis": "A large move away from VWAP without unusual volume is a temporary order imbalance, not news, "
                  "so the price drifts back towards VWAP.",
    "rules": [
        "From 10:01 to 15:01 (12:01 on half days), watch each index member's distance from its session VWAP in units of its 14-day ATR.",
        "Signal: the first 1-minute close at least 0.5 ATR from VWAP while volume so far is at most 1.2x its 14-day average for that time of day.",
        "Enter against the stretch at the next minute's open; one trade per stock per day.",
        "Target the VWAP seen at the signal; stop 0.25 ATR beyond the signal price; otherwise exit after 90 minutes.",
        "1/20 of equity per trade, first come first served, no leverage.",
    ],
    "sources": [
        {"title": "Llorente, Michaely, Saar & Wang (2002), Dynamic Volume-Return Relation of Individual Stocks",
         "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=272115"},
        {"title": "Heston, Korajczyk & Sadka (2010), Intraday Patterns in the Cross-section of Stock Returns",
         "url": "https://arxiv.org/abs/1005.3535"},
    ],
}
PARAMS = {"stretch_atr": 0.5, "stop_atr": 0.25, "hold": 90, "max_rel_volume": 1.2, "slots": 20}
NEIGHBOURS = {"stretch_atr": [0.35, 0.5, 0.75], "hold": [45, 90, 180]}
VARIANTS_TRIED = 7  # base; stretch 0.35, 0.75; hold 45, 180; no volume filter; stop 0.5 ATR
FIRST, LAST = 30, 330  # signals from 10:01 to 15:01


def signals(panel, stretch_atr: float, stop_atr: float, hold: int, max_rel_volume: float, slots: int) -> Orders:
    rng = atr(panel)
    shape = (len(panel.symbols), 390)
    past, total, count = deque(), np.zeros(shape), np.zeros(shape)  # cumulative volume, previous 14 sessions
    rows = []
    for d in range(len(panel.dates)):
        b, n = day_bars(panel, d), int(panel.nbars[d])
        so_far = np.full(shape, np.nan)
        so_far[:, :n] = np.cumsum(b["volume"], axis=1)
        with np.errstate(all="ignore"):
            rel = np.where(count >= 10, so_far / (total / count), np.nan)[:, :n]
            vw = vwap(b)
            gap = (b["close"] - vw) / rng[d][:, None]
        hit = (np.abs(gap) >= stretch_atr) & (rel <= max_rel_volume)
        hit[:, :FIRST] = False
        hit[:, min(LAST, n - 60) + 1:] = False
        hit[~panel.tradable[d]] = False
        for s in np.flatnonzero(hit.any(axis=1)):
            t = int(hit[s].argmax())
            side, px = -np.sign(gap[s, t]), b["close"][s, t]
            rows.append({"day": d, "sym": s, "signal_bar": t, "side": side, "weight": 1 / slots,
                         "stop": px - side * stop_atr * rng[d, s], "target": vw[s, t], "exit_bar": t + hold})
        past.append(so_far)
        total += np.nan_to_num(so_far)
        count += ~np.isnan(so_far)
        if len(past) > 14:
            old = past.popleft()
            total -= np.nan_to_num(old)
            count -= ~np.isnan(old)
    return Orders.from_rows(rows)
