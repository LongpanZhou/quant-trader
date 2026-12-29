"""Noise-area momentum read on QQQ, traded in TQQQ, sized to a daily volatility target.

The entry and exit rule is the one in strategies/noise-area-momentum (Zarattini, Aziz & Barbon
2024). What changes is the instrument (3x the move per dollar traded, so a third of the cost per
unit of QQQ exposure), the size (volatility target instead of a fixed 100%) and the lookback (90
sessions, the best value in the paper's own table, so chosen in hindsight by its authors).
"""
from __future__ import annotations

import numpy as np

from engine import Orders
from features import daily_vol, prev_close, vwap

LEVERAGE = 3        # TQQQ moves 3x QQQ
MAX_GROSS = 4 / 3   # in TQQQ, so QQQ exposure is at most 4x equity

META = {
    "name": "Noise-area momentum in TQQQ, volatility-sized",
    "tagline": "Follow QQQ out of its normal range, through TQQQ, with more size on calm days",
    "family": "Intraday trend",
    "hypothesis": "A QQQ move from the open larger than usual for that time of day tends to continue. The edge is a few "
                  "basis points per trade, so it needs an instrument that moves more per dollar traded, and a size that "
                  "keeps risk level across calm and wild markets.",
    "rules": [
        "Noise = mean absolute QQQ move from the open to this minute over the previous 90 sessions.",
        "Upper band = max(open, previous close) x (1 + noise); lower band = min(open, previous close) x (1 - noise).",
        "Check on the hour and half hour, 10:00 to 15:30: buy TQQQ when QQQ is above both the upper band and VWAP, "
        "short TQQQ when QQQ is below both the lower band and VWAP.",
        "At the same checks, leave a long when QQQ is below max(upper band, VWAP) and a short when it is above "
        "min(lower band, VWAP). Re-entry is allowed.",
        "QQQ exposure = 3% / standard deviation of QQQ's last 14 daily returns, at most 4x equity. "
        "The TQQQ position is a third of that. Set once a day.",
        "Fill at the next minute's open, flat at the close.",
    ],
    "sources": [{"title": "Zarattini, Aziz & Barbon (2024), Beat the Market: An Effective Intraday Momentum Strategy "
                          "for S&P500 ETF (SPY)",
                 "url": "https://ssrn.com/abstract=4824172"},
                {"title": "Quantitativo (2025), Intraday momentum for ES and NQ (90-day lookback, 3% volatility target)",
                 "url": "https://www.quantitativo.com/p/intraday-momentum-for-es-and-nq"},
                {"title": "Zarattini & Aziz (2023), Can Day Trading Really Be Profitable? (TQQQ instead of QQQ)",
                 "url": "https://concretumgroup.com/wp-content/uploads/2026/02/Can-Day-Trading-Really-Be-Profitable.pdf"}],
}
PARAMS = {"lookback": 90, "band": 1.0, "every": 30, "vol_target": 0.03}
NEIGHBOURS = {"lookback": [60, 90, 120], "band": [0.75, 1.0, 1.5]}
VARIANTS_TRIED = 12  # listed in report.md; the 15 variants of three rejected ideas are extra


def signals(panel, lookback: int, band: float, every: int, vol_target: float) -> Orders:
    s, traded = panel.sym("QQQ"), panel.sym("TQQQ")
    pc, vol = prev_close(panel)[:, s], daily_vol(panel, 14)[:, s]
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
        weight = min(MAX_GROSS, vol_target / vol[d] / LEVERAGE)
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
                trade = {"day": d, "sym": traded, "signal_bar": t, "side": side, "weight": weight}
                rows.append(trade)
    return Orders.from_rows(rows)
