"""Last half hour follows the day.

Follows Baltussen, Da, Lammers & Martens (2021), "Hedging demand and market intraday momentum",
Journal of Financial Economics 142(1): the return from the previous close to 30 minutes before the
close predicts the last 30 minutes with the same sign.

The rule is the paper's equation 12: if QQQ's 15:29 bar closes above the previous session's close, buy
QQQ at 15:30, otherwise short it, with the whole account. Out at the 15:59 open, because the engine has no
closing auction. Cash the rest of the day. Early-close days are skipped. The paper uses futures.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bt  # noqa: E402

DECIDE, EXIT = 15 * 60 + 29, 15 * 60 + 58  # the bars whose close sends the order


def rest_of_day(ts, closes):
    """Per session: bar index at 15:29 and at 15:58 (-1 if missing) and the return so far."""
    _, first, last = bt.day_bounds(ts)
    t = pd.DatetimeIndex(ts).tz_convert("America/New_York")
    minute = np.asarray(t.hour * 60 + t.minute)
    at, out, r = (np.full(len(first), v) for v in (-1, -1, np.nan))
    for k, (a, b) in enumerate(zip(first, last)):
        day = minute[a:b + 1]
        i, j = np.searchsorted(day, (DECIDE, EXIT))
        if i < len(day) and day[i] == DECIDE:
            at[k] = a + i
            if k:
                r[k] = closes[a + i, 0] / closes[last[k - 1], 0] - 1
        if j < len(day) and day[j] == EXIT:
            out[k] = a + j
    return at, out, r


def build_weights(ts, opens, closes):
    """(n, 3) target weights for QQQ, TQQQ, BIL; a negative weight is a short."""
    at, out, r = rest_of_day(ts, closes)
    _, _, last = bt.day_bounds(ts)
    w = np.zeros((len(ts), 3))
    for k in np.flatnonzero(np.isfinite(r)):
        w[at[k]:(out[k] if out[k] >= 0 else last[k]), 0] = 1.0 if r[k] > 0 else -1.0
    return w, {"r": r, "at": at, "out": out}
