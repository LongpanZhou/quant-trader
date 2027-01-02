"""Leveraged-fund rebalancing: trade with it into the close.

Follows Barbon, Beckmeyer, Buraschi & Moerke, "Liquidity Provision to Leveraged ETFs and Equity
Options Rebalancing Flows", equation 6 and the HmL-Omega strategy of Table 6. A fund with leverage L
and assets A must trade L(L-1) x A x (the index's return to 15:30) before the close. Divide the sum over
funds by the average dollar volume of the last half hour. Long the top tenth from 15:30 to the close,
short the bottom tenth.

Differences from the paper: it ranks some 1,000 stocks against each other each day, using index weights we
do not have; this ranks QQQ's day against its own last 252 sessions (at least 60). Funds are ProShares' five
Nasdaq-100 funds. Out at the 15:59 open, because the engine has no closing auction. Early closes are skipped.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bt  # noqa: E402
import external  # noqa: E402

DECIDE, EXIT = 15 * 60 + 29, 15 * 60 + 58  # the bars whose close sends the order
WINDOW, MIN_DAYS, TAIL = 252, 60, 0.10
VOLUME_DAYS = 21  # the paper's last month


def fund_demand(days: pd.DatetimeIndex) -> np.ndarray:
    """Sum of L(L-1) x assets known before each session (the previous session's assets), in dollars."""
    df = pd.read_csv(external.EXT / "NDX_LETF.csv", parse_dates=["date"])
    s = df.set_index("date")["demand"].astype(float)
    return external.fill_to_sessions(s[s.index <= days[-1]], days, "NDX_LETF").shift().to_numpy()


def late_volume(days: pd.DatetimeIndex) -> np.ndarray:
    """QQQ's average dollar volume from 15:30 to the close over the month before each session."""
    q = bt.load_1m("QQQ")
    t = q["ts"].dt
    q = q[(t.hour * 60 + t.minute).to_numpy() > DECIDE]
    dollars = (q["close"] * q["volume"]).groupby(pd.to_datetime(q["date"]).to_numpy()).sum()
    return dollars.rolling(VOLUME_DAYS).mean().shift().reindex(days).ffill().to_numpy()


def build_weights(ts, opens, closes):
    """(n, 3) target weights for QQQ, TQQQ, BIL; a negative weight is a short."""
    _, first, last = bt.day_bounds(ts)
    t = pd.DatetimeIndex(ts).tz_convert("America/New_York")
    minute = np.asarray(t.hour * 60 + t.minute)
    days = external.session_index(ts)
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
    omega = fund_demand(days) * r / late_volume(days)
    past = pd.Series(omega).shift().rolling(WINDOW, min_periods=MIN_DAYS)
    side = np.where(omega > past.quantile(1 - TAIL), 1, np.where(omega < past.quantile(TAIL), -1, 0))
    w = np.zeros((len(ts), 3))
    for k in np.flatnonzero(side):
        w[at[k]:(out[k] if out[k] >= 0 else last[k]), 0] = side[k]
    return w, {"omega": omega, "side": side, "r": r}
