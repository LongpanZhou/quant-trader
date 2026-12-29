"""Causal building blocks. Each returns values known BEFORE the open of day d in row d,
unless the docstring says otherwise."""
from __future__ import annotations

import numpy as np
import pandas as pd


def prior(x: np.ndarray) -> np.ndarray:
    """Shift a (day, symbol) array so row d holds day d-1."""
    return np.vstack([np.full((1, x.shape[1]), np.nan), x[:-1]])


def prev_close(panel) -> np.ndarray:
    return prior(panel.daily("close"))


def atr(panel, days: int = 14) -> np.ndarray:
    """Mean true range of the previous `days` sessions."""
    h, l, pc = panel.daily("high"), panel.daily("low"), prev_close(panel)
    tr = np.fmax(h, pc) - np.fmin(l, pc)
    return prior(pd.DataFrame(tr).rolling(days, min_periods=days).mean().to_numpy())


def daily_vol(panel, days: int = 20) -> np.ndarray:
    """Standard deviation of the previous `days` close-to-close returns."""
    r = panel.daily("close") / prev_close(panel) - 1
    return prior(pd.DataFrame(r).rolling(days, min_periods=days).std().to_numpy())


def opening_volume(panel, minutes: int) -> np.ndarray:
    """Volume of the first `minutes` bars of day d (known at the close of bar minutes-1)."""
    out = np.empty((len(panel.dates), len(panel.symbols)))
    for d in range(len(out)):
        out[d] = np.asarray(panel.volume[d, :, :minutes], dtype=np.float64).sum(axis=1)
    return out


def relative_opening_volume(panel, minutes: int, days: int = 14) -> np.ndarray:
    """Today's first-`minutes` volume over its mean in the previous `days` sessions
    (known at the close of bar minutes-1). Raw volume is not comparable across years."""
    v = opening_volume(panel, minutes)
    base = prior(pd.DataFrame(v).rolling(days, min_periods=days).mean().to_numpy())
    with np.errstate(all="ignore"):
        return np.where(base > 0, v / base, np.nan)


def day_bars(panel, d: int) -> dict[str, np.ndarray]:
    """All fields of day d as float64 (symbol, minute), cut to the session length. Later
    minutes ARE visible here: only use columns up to your signal bar."""
    n = int(panel.nbars[d])
    return {f: np.asarray(getattr(panel, f)[d, :, :n], dtype=np.float64)
            for f in ("open", "high", "low", "close", "volume")}


def vwap(bars: dict[str, np.ndarray]) -> np.ndarray:
    """Running session VWAP; column t uses bars 0..t."""
    typical = (bars["high"] + bars["low"] + bars["close"]) / 3
    typical_volume = np.nan_to_num(typical) * bars["volume"]  # NaN before the first trade
    v = np.cumsum(bars["volume"], axis=1)
    with np.errstate(all="ignore"):
        return np.where(v > 0, np.cumsum(typical_volume, axis=1) / v, typical)
