"""5-minute opening range breakout on the Nasdaq-100 "stocks in play".

After Zarattini, Barbon & Aziz (2024). The first five minutes set the direction; the
stocks with the most unusual opening volume are traded once a day in that direction when
price leaves the opening range, with a tight ATR stop, and closed at the end of the day.
Difference from the paper: their entry is a resting stop order at the range edge. Here the
break must be seen on a closed 1-minute bar and fills at the next open. The paper also risks
1% of equity per position with up to 4x leverage; here positions are equal and unlevered.
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import atr, day_bars, relative_opening_volume

META = {
    "name": "ORB: stocks in play",
    "tagline": "First 5 minutes set the side; trade the 20 most unusual opens",
    "family": "Opening range",
    "hypothesis": "Abnormal opening volume marks stocks with news, whose first move tends to continue all day.",
    "rules": [
        "At 9:35, keep members whose first-5-minute volume is at least 1x its 14-day average and take the 20 highest.",
        "Long only if the first 5 minutes closed up, short only if they closed down.",
        "Enter at the next minute's open after a 1-minute close beyond the opening range.",
        "Stop 10% of the 14-day ATR from the signal price; no target; close at the end of the day.",
        "1/20 of equity per trade, less only when the stop is more than 1% away; no leverage.",
    ],
    "sources": [{"title": "Zarattini, Barbon & Aziz (2024), A Profitable Day Trading Strategy For The U.S. Equity Market",
                 "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284"}],
}
PARAMS = {"minutes": 5, "top": 20, "stop_atr": 0.10, "min_rel_volume": 1.0}
NEIGHBOURS = {"minutes": [5, 15, 30], "top": [10, 20, 30], "stop_atr": [0.05, 0.10, 0.20]}
VARIANTS_TRIED = 7  # the published rule (kept) and the six NEIGHBOURS runs


def signals(panel, minutes: int, top: int, stop_atr: float, min_rel_volume: float) -> Orders:
    rel, rng = relative_opening_volume(panel, minutes), atr(panel)
    rows = []
    for d in range(len(panel.dates)):
        ok = panel.tradable[d] & (rel[d] >= min_rel_volume) & (rng[d] > 0)
        picks = np.flatnonzero(ok)
        picks = picks[np.argsort(-rel[d, picks], kind="stable")][:top]
        if not len(picks):
            continue
        b = day_bars(panel, d)
        for s in picks:
            o, c = b["open"][s, 0], b["close"][s, minutes - 1]
            side = np.sign(c - o)
            if not side or np.isnan(side):
                continue
            hi, lo = b["high"][s, :minutes].max(), b["low"][s, :minutes].min()
            after = b["close"][s, minutes:]
            hit = np.flatnonzero(after > hi if side > 0 else after < lo)
            if not len(hit):
                continue
            t = minutes + int(hit[0])
            px, dist = b["close"][s, t], stop_atr * rng[d, s]
            rows.append({"day": d, "sym": s, "signal_bar": t, "side": side, "stop": px - side * dist,
                         "weight": min(0.01 / top / (dist / px), 1 / top)})
    return Orders.from_rows(rows)
