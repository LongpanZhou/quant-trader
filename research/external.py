"""Helpers for cross-asset daily series used by the new families.

Signals are computed on daily closes from `data/external/`; execution is on the
local 1-minute QQQ/TQQQ/BIL panel.  `daily_targets_to_weights` writes each
target at the last bar of its signal session, so `bt.run` fills it at the next
session's open.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "external"
# Sessions a daily value may be carried forward: enough for holidays and
# weekend/calendar mismatches (the committed files never miss more than 3 QQQ
# sessions in a row), not enough to hide a series that stopped updating.
FFILL_LIMIT = 5
# Set to 1 only to reproduce runs made before the bound existed (the published
# 2016-2026 record carried the 2026-09-21 values forward to 2026-10-23).
ALLOW_STALE_ENV = "QT_ALLOW_STALE_EXTERNAL"


def fill_to_sessions(s: pd.Series, idx: pd.DatetimeIndex, symbol: str,
                     limit: int = FFILL_LIMIT) -> pd.Series:
    """`s` reindexed to the session dates `idx`, forward-filled at most `limit` sessions.

    Sessions before the series' first value stay NaN, as before. A series whose
    last value is more than `limit` sessions before the end of `idx` raises:
    carrying it forward would feed the strategy a stale value as if it were new.
    """
    if os.environ.get(ALLOW_STALE_ENV) == "1":
        return s.reindex(idx).ffill()
    out = s.reindex(idx)
    # Last value the fill can carry: on a session date (reindexing drops
    # off-calendar rows, e.g. weekend crypto bars), or before the whole panel.
    last = out.last_valid_index()
    if last is None and s.last_valid_index() is not None and len(idx) and s.last_valid_index() < idx[0]:
        last = s.last_valid_index()
    if last is not None:
        behind = int((idx > last).sum())
        if behind > limit:
            raise ValueError(
                f"{symbol}: external series ends {last:%Y-%m-%d} but the panel runs to "
                f"{idx[-1]:%Y-%m-%d} ({behind} sessions later; forward fill is limited to "
                f"{limit}). Refresh it (python research/fetch_external.py --refresh, or "
                f"research/paper/live_data.py for data/live/), or set {ALLOW_STALE_ENV}=1 "
                f"to reproduce an old run.")
    return out.ffill(limit=limit)


def load(symbol: str, field: str = "adjclose", end=None) -> pd.Series:
    """Daily series indexed by tz-naive normalized date.

    `end`, when supplied, is pushed into the parquet reader so later rows are
    never materialised (used by development runs to exclude 2024-2026).
    """
    name = symbol.replace("^", "").replace("=", "_")
    p = EXT / f"{name}.parquet"
    if not p.exists():
        raise FileNotFoundError(p)
    if end is None:
        df = pd.read_parquet(p)
    else:
        df = pd.read_parquet(p, filters=[("date", "<=", pd.Timestamp(end))])
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    s = df.set_index("date")[field].astype(float).sort_index()
    return s[~s.index.duplicated(keep="last")]


def session_index(ts) -> pd.DatetimeIndex:
    import bt
    dates, first, _ = bt.day_bounds(ts)
    return pd.DatetimeIndex(dates[first]).tz_localize(None).normalize()


def align(ts, symbols: list[str], field: str = "adjclose",
          end=None) -> pd.DataFrame:
    """External closes reindexed to the QQQ session calendar, forward-filled at
    most FFILL_LIMIT sessions (see `fill_to_sessions`).

    `end` is forwarded to `load`, so a development run can prevent post-window
    parquet rows from being read at all.
    """
    idx = session_index(ts)
    cols = {}
    for sym in symbols:
        cols[sym] = fill_to_sessions(load(sym, field, end=end), idx, sym)
    return pd.DataFrame(cols, index=idx)


def daily_targets_to_weights(ts, targets, cols=(0, 1, 2)) -> np.ndarray:
    """Map one target row per session to minute weights.

    `targets[k]` is the target written at the close of session k; it fills at
    the next session's open.  Columns default to QQQ/TQQQ/BIL.
    """
    import bt
    dates, first, last = bt.day_bounds(ts)
    nd = len(first)
    t = np.asarray(targets, dtype=float)
    if t.ndim == 1:
        t2 = np.zeros((nd, 3))
        t2[:, cols[1]] = t
        t2[:, cols[2]] = 1.0 - t
        t = t2
    if t.shape != (nd, 3):
        raise ValueError(f"targets shape {t.shape}, expected {(nd, 3)}")
    w = np.zeros((len(ts), 3))
    prev = np.zeros(3)
    for k in range(nd):
        a, b = int(first[k]), int(last[k])
        w[a:b] = prev
        w[b] = t[k]
        prev = t[k]
    w[-1] = w[-2]
    return w
