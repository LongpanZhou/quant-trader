"""Intraday momentum out of the "noise area", on QQQ.

After Zarattini, Aziz & Barbon (2024). The noise area is the average absolute move from
the open to this time of day over the previous 14 sessions, drawn around the open and
widened by the overnight gap. Every half hour: go with a break of the area, leave when
price falls back through the band or the session VWAP, whichever is tighter.
Differences from the paper: QQQ instead of SPY, and no volatility-targeted leverage.
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import prev_close, vwap

META = {
    "name": "Noise-area momentum",
    "tagline": "Follow QQQ when it leaves its normal range for the time of day",
    "family": "Intraday trend",
    "hypothesis": "A move from the open larger than usual for that time of day shows a real supply/demand imbalance, "
                  "which tends to continue; moves inside the usual range are noise.",
    "rules": [
        "Noise = mean absolute move from the open to this minute over the previous 14 sessions.",
        "Upper band = max(open, previous close) x (1 + noise); lower band = min(open, previous close) x (1 - noise).",
        "Check on the hour and half hour, 10:00 to 15:30: long QQQ above both the upper band and VWAP, "
        "short below both the lower band and VWAP.",
        "At the same checks, leave a long below max(upper band, VWAP) and a short above min(lower band, VWAP). "
        "Re-entry is allowed.",
        "Fill at the next minute's open, 100% of equity, no leverage, flat at the close.",
    ],
    "sources": [{"title": "Zarattini, Aziz & Barbon (2024), Beat the Market: An Effective Intraday Momentum Strategy "
                          "for S&P500 ETF (SPY)",
                 "url": "https://ssrn.com/abstract=4824172"}],
}
PARAMS = {"lookback": 14, "band": 1.0, "every": 30}
NEIGHBOURS = {"lookback": [7, 14, 28], "band": [0.75, 1.0, 1.5], "every": [15, 30, 60]}
VARIANTS_TRIED = 8  # published rule, its 6 neighbours, and the paper's opposite-band exit


def signals(panel, lookback: int, band: float, every: int) -> Orders:
    s = panel.sym("QQQ")
    pc = prev_close(panel)[:, s]
    move = np.full((len(panel.dates), 390), np.nan)
    rows = []
    for d in range(len(panel.dates)):
        n = int(panel.nbars[d])
        b = {f: np.asarray(getattr(panel, f)[d, s], dtype=np.float64)[None, :n]
             for f in ("open", "high", "low", "close", "volume")}
        o, c = b["open"][0, 0], b["close"][0]
        move[d, :n] = np.abs(c / o - 1)
        if d < lookback:
            continue
        # Half days have no afternoon: average the sessions that reached this minute.
        noise = band * np.nanmean(move[d - lookback:d, :n], axis=0)
        up, dn = max(o, pc[d]) * (1 + noise), min(o, pc[d]) * (1 - noise)
        vw = vwap(b)[0]
        trade = None
        for t in range(every - 1, n - 1, every):
            if trade and (c[t] < max(up[t], vw[t]) if trade["side"] > 0 else c[t] > min(dn[t], vw[t])):
                trade["exit_bar"] = t
                trade = None
            side = 1 if c[t] > up[t] else -1 if c[t] < dn[t] else 0
            # Outside the band but on the wrong side of VWAP would be stopped at once.
            if side and not trade and side * (c[t] - vw[t]) > 0:
                trade = {"day": d, "sym": s, "signal_bar": t, "side": side, "weight": 1.0}
                rows.append(trade)
    return Orders.from_rows(rows)
