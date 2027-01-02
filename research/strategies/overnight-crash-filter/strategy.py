"""Slow overnight average: long the market after years of low overnight returns, short after high ones.

Follows Lou, Polk & Skouras, "The Day Destroys the Night, Night Extends the Day", section 5.2 and
Table V, Panel B. Their investment in the market is minus the standardised, exponentially weighted
average of monthly overnight returns (lambda = 1/121, a half-life of about 7 years), standardised
with past data only and after a four-year burn-in.

The exposure is the paper's -z. Only the account's limits change it: at most 3 long (TQQQ) and
2 short (50% margin). It trades QQQ; the paper's market is all US stocks. Equity not in QQQ or TQQQ
sits in T-bills.

On the first session of each quarter, after the close, use the months up to the end of the last
quarter; the order fills at the next open. SPY gives the signal, as in the paper.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import external  # noqa: E402

LAMBDA = 1 / 121      # the paper's value
BURN_IN = 48          # months, the paper's four years
MAX_LONG, MAX_SHORT = 3.0, 2.0
EARLY = HERE / "spy_overnight_1993_2015.csv"  # before data/external/SPY.parquet begins


def monthly_overnight(end=None) -> pd.Series:
    """SPY's compounded overnight return per month; dividends count as overnight, as in the paper."""
    early = pd.read_csv(EARLY)
    early = pd.Series(early["overnight"].to_numpy(), index=pd.PeriodIndex(early["month"], freq="M"))
    o, c, a = (external.load("SPY", k, end=end) for k in ("open", "close", "adjclose"))
    night = ((a / a.shift()) / (c / o) - 1).dropna()
    late = (1 + night).groupby(night.index.to_period("M")).prod() - 1
    return pd.concat([early, late[late.index > early.index[-1]]])


def z_score(monthly: pd.Series) -> pd.Series:
    """Standardised average after each month, from that month and earlier ones only."""
    avg = np.empty(len(monthly))
    prev = 0.0
    for i, r in enumerate(monthly.to_numpy()):
        prev = avg[i] = LAMBDA * r + (1 - LAMBDA) * prev
    avg = pd.Series(avg, index=monthly.index)
    past = avg.expanding(min_periods=BURN_IN)
    return (avg - past.mean()) / past.std()


def build_weights(ts, opens, closes, end=None):
    """(n, 3) target weights for QQQ, TQQQ, BIL; a negative weight is a short."""
    days = external.session_index(ts)
    z = z_score(monthly_overnight(end))
    quarter = days.to_period("Q")
    targets = np.zeros((len(days), 3))
    exposure = np.empty(len(days))
    e = np.nan
    for k in range(len(days)):
        if k == 0 or quarter[k] != quarter[k - 1]:
            known = z[z.index <= (quarter[k] - 1).asfreq("M", "end")]
            if len(known) and known.index[-1] != (quarter[k] - 1).asfreq("M", "end"):
                raise ValueError(f"SPY months stop at {known.index[-1]}, needed for {quarter[k]}")
            e = float(np.clip(-known.iloc[-1], -MAX_SHORT, MAX_LONG)) if len(known) and np.isfinite(known.iloc[-1]) else 0.0
        exposure[k] = e
        targets[k] = (e, 0, 1 - max(e, 0)) if e <= 1 else ((3 - e) / 2, (e - 1) / 2, 0)
    return external.daily_targets_to_weights(ts, targets), {"exposure": exposure, "days": days}
