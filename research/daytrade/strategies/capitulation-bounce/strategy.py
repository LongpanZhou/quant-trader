"""Buy the first sign of stabilisation after a violent intraday sell-off on extreme volume."""
from __future__ import annotations

from collections import deque

import numpy as np
import pandas as pd

from engine import Orders
from features import atr, day_bars

META = {
    "name": "Capitulation bounce",
    "tagline": "Buy the first turn up after a high-volume sell-off",
    "family": "Mean reversion",
    "hypothesis": "Forced sellers push a falling stock below fair value; when their volume climaxes and the price "
                  "stops falling, part of the drop comes back.",
    "rules": [
        "Sell-off: the price falls at least 2 ATR (14-day) from its high of the last 60 minutes, on at least 3x the usual volume for those minutes.",
        "Stabilisation: within 60 minutes of the sell-off, the first 1-minute close above the high of the previous 5 minutes. No entry in the last 30 minutes.",
        "Buy at the next minute's open, 10% of equity per trade, one trade per stock per day, no leverage.",
        "Stop at the low of the last two hours (or since the open); otherwise exit after 120 minutes.",
    ],
    "sources": [
        {"title": "Zawadowski, Andor & Kertesz (2004), Short-term market reaction after extreme price changes of liquid stocks",
         "url": "https://arxiv.org/abs/cond-mat/0406696"},
        {"title": "Nagel (2012), Evaporating Liquidity",
         "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1988706"},
    ],
}
PARAMS = {"drop_atr": 2.0, "min_rel_volume": 3.0, "hold": 120, "window": 60, "slots": 10}
NEIGHBOURS = {"drop_atr": [1.5, 2.0, 3.0], "hold": [60, 120, 240]}
VARIANTS_TRIED = 7  # base; drop 1.5, 3 ATR; hold 60, 240; no volume filter; a first version that waited for the sell-off to end
TURN = 5   # a close above the high of the previous TURN minutes counts as stabilisation
WAIT = 60  # and must come within WAIT minutes of the sell-off


def lag(x: np.ndarray, k: int) -> np.ndarray:
    """Column t holds column t-k; the first k columns are 0."""
    return np.hstack([np.zeros((len(x), k)), x[:, :-k]])


def signals(panel, drop_atr: float, min_rel_volume: float, hold: int, window: int, slots: int) -> Orders:
    rng = atr(panel)
    shape = (len(panel.symbols), 390)
    past, total, count = deque(), np.zeros(shape), np.zeros(shape)  # rolling-window volume, previous 14 sessions
    rows = []
    for d in range(len(panel.dates)):
        b, n = day_bars(panel, d), int(panel.nbars[d])
        so_far = np.cumsum(b["volume"], axis=1)
        recent = np.full(shape, np.nan)
        recent[:, :n] = so_far - lag(so_far, window)
        with np.errstate(all="ignore"):
            rel = np.where(count >= 10, recent / (total / count), np.nan)[:, :n]
        for s in np.flatnonzero(panel.tradable[d] & (rng[d] > 0)):
            hi, lo, c = b["high"][s], b["low"][s], b["close"][s]
            # Cheap test first: most stock-days never fall this far.
            if not np.fmax.accumulate(np.fmax(hi, 0))[-1] - np.nanmin(np.r_[lo, np.inf]) >= drop_atr * rng[d, s]:
                continue
            top = pd.Series(hi).rolling(window, min_periods=1).max().to_numpy()
            crash = (top - lo >= drop_atr * rng[d, s]) & (rel[s] >= min_rel_volume)
            if not crash.any():
                continue
            since = pd.Series(np.where(crash, np.arange(n), np.nan)).ffill().shift(1).to_numpy()  # an earlier bar
            turn = c > pd.Series(hi).rolling(TURN).max().shift(1).to_numpy()
            hit = turn & (np.arange(n) - since <= WAIT) & (np.arange(n) <= n - 30)
            if not hit.any():
                continue
            t = int(hit.argmax())
            rows.append({"day": d, "sym": s, "signal_bar": t, "side": 1, "weight": 1 / slots,
                         "stop": lo[max(0, t - window - WAIT): t + 1].min(), "exit_bar": t + hold})
        past.append(recent)
        total += np.nan_to_num(recent)
        count += ~np.isnan(recent)
        if len(past) > 14:
            old = past.popleft()
            total -= np.nan_to_num(old)
            count -= ~np.isnan(old)
    return Orders.from_rows(rows)
