"""Leveraged-fund rebalancing: join it into the close, or buy what it pushed down.

Follows Barbon, Beckmeyer, Buraschi & Moerke, "Liquidity Provision to Leveraged ETFs and Equity
Options Rebalancing Flows": leveraged funds must trade in the direction of the day's move, this
moves prices in the last 30 minutes (Table 6), and the effect is gone by 10:00 the next day (Table 4).

Own adaptations: the paper ranks single stocks against each other, this ranks QQQ's day against its
own last 252 sessions; the required trade is L(L-1) x assets x the day's return, and assets are taken
as constant within that year, so the ranking is by the return to 15:30; no short side.

Return to 15:30 in the top tenth: TQQQ from 15:30 to 15:59.
Return to 15:30 in the bottom tenth: TQQQ from 15:59 to 10:00 the next session.
Cash otherwise. Early-close days are skipped.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bt  # noqa: E402

DECIDE, LATE, MORNING = 15 * 60 + 29, 15 * 60 + 58, 9 * 60 + 59  # the bars whose close sends the order
WINDOW, MIN_DAYS, TAIL = 252, 60, 0.10


def day_table(ts, closes):
    """Per session: first and last bar, the bars at 15:29 and 15:58 (-1 if missing), return to 15:30,
    and +1 / -1 when it is in the top / bottom tenth of the sessions before it."""
    _, first, last = bt.day_bounds(ts)
    t = pd.DatetimeIndex(ts).tz_convert("America/New_York")
    minute = np.asarray(t.hour * 60 + t.minute)
    at, late, r = (np.full(len(first), v) for v in (-1, -1, np.nan))
    for k, (a, b) in enumerate(zip(first, last)):
        day = minute[a:b + 1]
        i, j = np.searchsorted(day, (DECIDE, LATE))
        if i < len(day) and day[i] == DECIDE:
            at[k] = a + i
            if k:
                r[k] = closes[a + i, 0] / closes[last[k - 1], 0] - 1
        if j < len(day) and day[j] == LATE:
            late[k] = a + j
    past = pd.Series(r).shift().rolling(WINDOW, min_periods=MIN_DAYS)
    side = np.where((r > past.quantile(1 - TAIL)) & (r > 0), 1, np.where((r < past.quantile(TAIL)) & (r < 0), -1, 0))
    return first, last, minute, at, late, r, side


def build_weights(ts, opens, closes):
    """(n, 3) target weights for QQQ, TQQQ, BIL."""
    first, last, minute, at, late, r, side = day_table(ts, closes)
    w = np.zeros((len(ts), 3))
    for k in np.flatnonzero(side):
        if side[k] > 0:
            w[at[k]:(late[k] if late[k] >= 0 else last[k]), 1] = 1.0
        elif late[k] >= 0:
            w[late[k]:last[k] + 1, 1] = 1.0
            if k + 1 < len(first):
                a, b = first[k + 1], last[k + 1]
                w[a:a + np.searchsorted(minute[a:b + 1], MORNING), 1] = 1.0
    return w, {"r": r, "side": side}
