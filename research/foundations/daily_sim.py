"""Daily open/high/low/close simulator for testing the library's rules on other markets.

A market is one index fund, a daily-reset 3x fund built from it, and cash. Signals use the close, trades fill at the
next open. A stop is checked against the day's low and sells at the stop price less `gap`; the money stays in cash until
the next open. Only the order of the day's high and low is unknown, and no rule here depends on it.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FEE3, SPREAD = 0.0094, 0.0080  # the fund fee and financing spread used for the 1999 TQQQ (research/history)


def market(px: pd.DataFrame, rate: pd.Series) -> pd.DataFrame:
    """px: date index with adjusted o, h, l, c. rate: yearly cash rate by date (last known value is used)."""
    d = px[["o", "h", "l", "c"]].astype(float).copy()
    d["h"], d["l"] = d.max(axis=1), d.min(axis=1)
    pc = d.c.shift()
    days = pd.Series(d.index, index=d.index).diff().dt.days
    rf = rate.reindex(rate.index.union(d.index)).ffill().shift(1).reindex(d.index).fillna(0.0).clip(lower=0)
    d["cash"] = (rf * days / 365).fillna(0.0)
    carry = (2 * (rf + SPREAD) + FEE3) * days / 365
    for k in "ohl":
        d["f" + k] = 3 * (d[k] / pc - 1)  # fund move from its previous close
    d["fc"] = 3 * (d.c / pc - 1) - carry
    d = d.iloc[1:]
    d["f"] = (1 + d.fc).clip(lower=1e-6).cumprod()
    return d


def simulate(d: pd.DataFrame, w1, w3, stop=None, stop_index: bool = True, bps: float = 5.0, gap: float = 0.0005) -> pd.Series:
    """Daily returns. w1, w3: weights in the index and the 3x fund decided at each close. stop: fall of the 3x fund from
    its open that sells everything (an array known at the previous close; nan = no stop)."""
    n = len(d)
    w1, w3 = (np.nan_to_num(np.asarray(x, float)) for x in (w1, w3))
    stop = np.full(n, np.nan) if stop is None else np.asarray(stop, float)
    pc = d.c.shift().to_numpy()
    o1 = d.o.to_numpy() / pc - 1
    c1 = d.c.to_numpy() / d.o.to_numpy() - 1
    l1 = d.l.to_numpy() / d.o.to_numpy() - 1
    fo, fl, fc, cash = (d[k].to_numpy() for k in ("fo", "fl", "fc", "cash"))
    c3, l3 = (1 + fc) / (1 + fo) - 1, (1 + fl) / (1 + fo) - 1
    out = np.zeros(n)
    a = b = 0.0  # held overnight: share in the index and in the fund
    k_bps = bps / 1e4
    for i in range(1, n):
        night = a * o1[i] + b * fo[i] + (1 - a - b) * cash[i]
        na, nb = w1[i - 1], w3[i - 1]
        cost = (abs(na - a) + abs(nb - b)) * k_bps
        s = stop[i - 1]
        if s == s and (nb > 0 or (na > 0 and stop_index)) and l3[i] <= -s:
            day = nb * ((1 - s) * (1 - gap) - 1) + na * ((1 - s / 3) * (1 - gap) - 1)
            cost += (na + nb) * k_bps
            a = b = 0.0
        else:
            day = na * c1[i] + nb * c3[i]
            a, b = na, nb
        out[i] = (1 + night) * (1 + day) * (1 - cost) - 1
    return pd.Series(out, index=d.index)


# ------------------------------------------------------------------ rules (settings as published, or textbook)
def sma(x: pd.Series, n: int) -> pd.Series:
    return x.rolling(n).mean()


def froth(d: pd.DataFrame, trend=165, use_trend=True, use_froth=True, use_stop=True):
    """ratio-froth. The stop is armed when the open is below 1.01 x the 20-day average; the open is known when it is set,
    so it is passed for the coming day."""
    up = (d.c > sma(d.c, trend)) if use_trend else pd.Series(True, index=d.index)
    ratio = d.f / d.c
    hot = np.log(ratio / sma(ratio, 200)) > 0.18 if use_froth else pd.Series(False, index=d.index)
    armed = d.o.shift(-1) < sma(d.c, 20) * 1.01
    return (up & hot).astype(float), (up & ~hot).astype(float), np.where(armed & use_stop, 0.04, np.nan)


def hold_after(signal: pd.Series, days: int) -> pd.Series:
    return (signal.astype(float).rolling(days, min_periods=1).max() > 0).astype(float)


def close_location(d):
    return 0 * d.c, hold_after((2 * (d.c - d.l) / (d.h - d.l).replace(0, np.nan) - 1) < -0.80, 5), None


def short_reversal(d):
    r = d.c.pct_change()
    return 0 * d.c, hold_after(((r < 0) & (r.shift() < 0)) | (d.c / d.c.shift(3) - 1 <= -0.015), 5), None


def fund_vol(d, n=20):
    return np.log(d.f).diff().rolling(n).std(ddof=0) * 252 ** 0.5


def vol_target(d, target=0.40):
    return 0 * d.c, (target / fund_vol(d)).clip(upper=1).fillna(0), None


def trend_vol(d, trend=165, target=0.40):
    """nasdaq-leveraged-trend: exposure target / index volatility, up to 3x, held as index plus 3x fund."""
    x = (target / (np.log(d.c).diff().rolling(20).std() * 252 ** 0.5)).clip(upper=3).fillna(0) * (d.c > sma(d.c, trend))
    w3 = ((x - 1) / 2).clip(lower=0)
    return np.where(x > 1, 1 - w3, x), w3, None


def atr_stop(d, use_stop=True):
    """vol-scaled-crash-stop: size 4% / ATR(14), 40-100%; stop 0.7 ATR, 2.5-4%."""
    tr = np.maximum(d.fh, 0) - np.minimum(d.fl, 0)
    atr = tr.rolling(14).mean()
    return 0 * d.c, (0.04 / atr).clip(0.40, 1).fillna(0), (0.7 * atr).clip(0.025, 0.04).to_numpy() if use_stop else None


def regime_switch(d, vix: pd.Series | None = None):
    """Close location while calm, ratio-froth otherwise. Calm: above the 150-day average and VIX <= 25. Without a local
    VIX, 20-day volatility x 1.25 stands in (implied volatility runs about a quarter above realised)."""
    v = vix.reindex(d.index).ffill() if vix is not None else np.log(d.c).diff().rolling(20).std() * 252 ** 0.5 * 125
    calm = ((d.c > sma(d.c, 150)) & (v <= 25)).to_numpy()
    (a1, a3, _), (b1, b3, s) = close_location(d), froth(d)
    return np.where(calm, a1, b1), np.where(calm, a3, b3), np.where(calm, np.nan, s)


RULES = {
    "hold": lambda d: (0 * d.c + 1, 0 * d.c, None),
    "hold 3x": lambda d: (0 * d.c, 0 * d.c + 1, None),
    "trend": lambda d: froth(d, 200, use_froth=False, use_stop=False),
    "trend + stop": lambda d: froth(d, 200, use_froth=False),
    "trend + froth switch": lambda d: froth(d, 200, use_stop=False),
    "volatility target": vol_target,
    "ratio-froth": froth,
    "close-location": close_location,
    "family-short-reversal": short_reversal,
    "nasdaq-leveraged-trend": trend_vol,
    "vol-scaled-crash-stop": atr_stop,
    "vol-scaled, no stop": lambda d: atr_stop(d, False),
    "family-regime-switch": regime_switch,
}


def sharpe(x) -> float:
    x = np.asarray(x, float)
    return float(x.mean() / x.std() * 252 ** 0.5) if x.std() > 0 else 0.0
