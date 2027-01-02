"""Shared 1-minute research backtester for the strategy agents.

Import from a script at the repo root:

    import sys
    sys.path.insert(0, "research")
    import bt

The data is the adjusted 1-minute QQQ/TQQQ/BIL archive under
`data/intraday-hf/`. Install requirements with:

    pip install -r scripts/requirements-intraday.txt

All fills are at the next bar's open. Weights are long-only fractions of
equity and must sum to <= 1. The remainder is cash. Slippage is charged on
traded notional.

Speed: `simulate` runs in compiled Rust (research/simcore) when its DLL is
built, which is about 100x faster than the Python loop and gives the same
results. Build it once with
    cargo build --release --manifest-path research/simcore/Cargo.toml
Without the DLL, or with BT_PURE_PYTHON=1, the original Python loop runs.
`simulate_many` runs a batch of weight matrices in parallel, for sweeps.
"""

from __future__ import annotations

import ctypes
import hashlib
import os
from datetime import date, time
from pathlib import Path

import numpy as np
import pandas as pd

from dates import RESEARCH_FREEZE, nyse_half_days

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "intraday-hf"
CACHE_DIR = ROOT / "data" / "cache" / "research_panels"
DEFAULT_START = "2021-10-25"
DEFAULT_END = RESEARCH_FREEZE
START_EQUITY = 100_000.0

_PANEL_CACHE: dict = {}

# NYSE half-days: keep bars through 13:00 and discard after-hours prints that
# leaked into the 2016-2020 files. Computed by rule (research/dates.py) from
# 2016 to next year; 2016-2025 is the same 21 dates the list used to spell out.
HALF_DAYS = nyse_half_days(2016, date.today().year + 1)


_LOAD_1M_CACHE: dict = {}


def _HM_NS(hour: int, minute: int) -> int:
    return (hour * 60 + minute) * 60 * 10**9


def _time_of_day_ns(ts: pd.Series) -> np.ndarray:
    """Nanoseconds since local midnight for a tz-aware timestamp Series."""
    local = ts.dt.tz_localize(None)
    return (local - local.dt.normalize()).to_numpy().astype("timedelta64[ns]").astype(np.int64)


def load_1m(symbol: str) -> pd.DataFrame:
    """Adjusted 1-minute bars in US/Eastern, regular session only."""
    src = DATA_DIR / f"{symbol}-1m.parquet"
    key = (symbol, int(src.stat().st_mtime) if src.exists() else 0)
    cached = _LOAD_1M_CACHE.get(key)
    if cached is not None:
        return cached
    df = pd.read_parquet(src)
    df["ts"] = pd.to_datetime(df["ts"], utc=True).dt.tz_convert("America/New_York")
    # Local time of day as integer ns: the same tests as comparing `.dt.time`
    # (minute bars), without building a Python `time` object per row.
    tod = _time_of_day_ns(df["ts"])
    keep = (tod >= _HM_NS(9, 30)) & (tod < _HM_NS(16, 0))
    df = df[keep].copy()
    tod = tod[keep]
    df["date"] = df["ts"].dt.date

    # Half-days: discard after-hours prints after 13:00.
    after_close = df["date"].isin(HALF_DAYS) & (tod > _HM_NS(13, 0))
    if after_close.any():
        df = df.loc[~after_close].copy()

    # BIL is raw in the source and had a 1:2 reverse split on 2017-11-30.
    if symbol == "BIL":
        before = df["date"] < pd.Timestamp("2017-11-30").date()
        for column in ("open", "high", "low", "close"):
            df.loc[before, column] *= 2.0

    daily = pd.read_parquet(DATA_DIR / f"{symbol}-1d-yahoo.parquet")
    daily["date"] = pd.to_datetime(daily["date"]).dt.date
    daily["factor"] = daily["adjclose"] / daily["close"]
    df = df.merge(daily[["date", "factor"]], on="date", how="left")
    df["factor"] = df["factor"].ffill().bfill()
    for column in ("open", "high", "low", "close"):
        df[column] = df[column] * df["factor"]
    out = df[["ts", "date", "open", "high", "low", "close", "volume"]]
    # One entry per symbol: strategies alternate QQQ/TQQQ/BIL, which made a
    # single-entry cache re-read every file.  Callers filter/copy, never mutate.
    for old in [k for k in _LOAD_1M_CACHE if k[0] == symbol]:
        del _LOAD_1M_CACHE[old]
    _LOAD_1M_CACHE[key] = out
    return out


def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Resample an indexed OHLCV frame. `rule` is '1min', '5min', '1h', '1D'."""
    if rule == "1min":
        return df
    out = df.resample(rule, origin="start_day").agg(
        {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
        }
    )
    return out.dropna(subset=["close"])


def panel(
    symbols: tuple[str, ...],
    start: str = DEFAULT_START,
    end: str = DEFAULT_END,
    rule: str = "1D",
    warmup_days: int = 500,
) -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
    """Aligned opens/closes for `symbols`, including pre-start warmup.

    QQQ is the base calendar: every other symbol is reindexed to it. A bar a
    symbol did not trade in (BIL often skips minutes) is flat at its previous
    close: open = high = low = close = previous close, volume 0. Only bars
    before a symbol's first trade are back-filled from that first bar.

    The returned frame starts `warmup_days` before `start` so indicators can
    warm up. Slice it with `bt.start_index(ts, start)` or use `bt.run`.

    Panels are cached under `data/cache/` keyed by the request and the source
    parquet mtimes. This keeps repeated agent runs from re-reading and
    re-resampling the same 1-minute data.
    """
    mtimes = []
    for symbol in symbols:
        path = DATA_DIR / f"{symbol}-1m.parquet"
        mtimes.append(int(path.stat().st_mtime) if path.exists() else 0)
    # "fill=close": missing bars are flat at the previous close (older cache
    # files used the previous bar's open and must not be reused).
    key_src = f"{symbols}|{start}|{end}|{rule}|{warmup_days}|{mtimes}|fill=close"
    key = hashlib.md5(key_src.encode("utf-8")).hexdigest()[:16]
    cache_path = CACHE_DIR / f"panel_{key}.npz"
    if key in _PANEL_CACHE:
        return _PANEL_CACHE[key]
    if cache_path.exists():
        try:
            z = np.load(cache_path)
            ts = pd.to_datetime(z["ts"], unit="ns", utc=True).tz_convert("America/New_York")
            out = (ts, np.array(z["opens"]), np.array(z["closes"]))
            _PANEL_CACHE.clear()
            _PANEL_CACHE[key] = out
            return out
        except Exception:
            pass

    start_ts = pd.Timestamp(start, tz="America/New_York")
    load_start = start_ts - pd.Timedelta(days=warmup_days)
    end_ts = pd.Timestamp(end, tz="America/New_York").normalize() + pd.Timedelta(days=1)
    frames: dict[str, pd.DataFrame] = {}
    for symbol in symbols:
        df = load_1m(symbol)
        df = df[(df["ts"] >= load_start) & (df["ts"] < end_ts)].set_index("ts")
        frames[symbol] = resample(df, rule)

    base = frames["QQQ"].index
    opens = []
    closes = []
    for symbol in symbols:
        f = flat_fill(frames[symbol].reindex(base))
        opens.append(f["open"].to_numpy())
        closes.append(f["close"].to_numpy())
    ts = base
    opens_arr = np.column_stack(opens)
    closes_arr = np.column_stack(closes)
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        ts_ns = ts.tz_convert("UTC").tz_localize(None).astype("datetime64[ns]").asi8
        np.savez(cache_path, ts=ts_ns, opens=opens_arr, closes=closes_arr)
    except Exception:
        pass
    _PANEL_CACHE.clear()
    _PANEL_CACHE[key] = (ts, opens_arr, closes_arr)
    return ts, opens_arr, closes_arr


def flat_fill(f: pd.DataFrame) -> pd.DataFrame:
    """Fill bars missing after reindexing (all-NaN rows) without look-back to an
    earlier bar's open: each becomes open = high = low = close = the previous
    close, volume 0. Rows before the first real bar are back-filled from it."""
    f = f.copy()
    missing = f["close"].isna()
    f["close"] = f["close"].ffill()
    for column in ("open", "high", "low"):
        if column in f:
            f[column] = f[column].where(~missing, f["close"])
    if "volume" in f:
        f["volume"] = f["volume"].where(~missing | f["close"].isna(), 0.0)
    return f.bfill()


def start_index(ts: pd.DatetimeIndex, start: str) -> int:
    """First bar at or after `start`."""
    return int(ts.searchsorted(pd.Timestamp(start, tz="America/New_York")))


_SESSION_DATE_CACHE: dict = {}


def session_dates(ts: pd.DatetimeIndex) -> np.ndarray:
    """Vectorized `np.array([t.date() for t in ts])`.

    The per-element conversion used to dominate strategy weight construction
    on the 780k-bar panel.  Normalising in one vectorized call is ~100x faster
    and returns the same Python `date` objects.  The one-entry cache matters
    for sweeps, which rebuild weights hundreds of times on the same panel.
    """
    i8 = ts.asi8
    key = (len(i8), int(i8[0]) if len(i8) else 0, int(i8[-1]) if len(i8) else 0,
           int(i8[::1000].sum()) if len(i8) else 0, str(ts.tz))
    cached = _SESSION_DATE_CACHE.get(key)
    if cached is not None:
        return cached
    local = ts.tz_localize(None) if getattr(ts, "tz", None) is not None else ts
    dates = local.normalize().values.astype("datetime64[D]").astype(object)
    # A few entries: evaluations alternate between window slices of one panel.
    while len(_SESSION_DATE_CACHE) >= 4:
        _SESSION_DATE_CACHE.pop(next(iter(_SESSION_DATE_CACHE)))
    _SESSION_DATE_CACHE[key] = dates
    return dates


def day_bounds_from_dates(dates: np.ndarray):
    """First/last bar index of each session from a session-date array."""
    if len(dates) == 0:
        return np.array([], dtype=int), np.array([], dtype=int)
    first = np.flatnonzero(np.r_[True, dates[1:] != dates[:-1]])
    last = np.r_[first[1:] - 1, len(dates) - 1]
    return first, last


_DAY_BOUNDS_CACHE: dict = {}


def day_bounds(ts: pd.DatetimeIndex):
    """Cached (dates, first, last) session bounds for a 1-minute panel."""
    dates = session_dates(ts)
    key = id(dates)
    cached = _DAY_BOUNDS_CACHE.get(key)
    if cached is not None and cached[0] is dates:
        return cached
    first, last = day_bounds_from_dates(dates)
    out = (dates, first, last)
    while len(_DAY_BOUNDS_CACHE) >= 4:
        _DAY_BOUNDS_CACHE.pop(next(iter(_DAY_BOUNDS_CACHE)))
    _DAY_BOUNDS_CACHE[key] = out
    return out


_DAY_ID_CACHE: dict = {}


def day_ids(ts: pd.DatetimeIndex) -> np.ndarray:
    """Cached per-bar session index (0..n_sessions-1)."""
    dates, first, _ = day_bounds(ts)
    key = id(dates)
    cached = _DAY_ID_CACHE.get(key)
    if cached is not None and cached[0] is dates:   # the entry pins `dates`,
        return cached[1]                            # so its id is not reused
    out = np.repeat(np.arange(len(first)), np.diff(np.r_[first, len(dates)]))
    while len(_DAY_ID_CACHE) >= 4:
        _DAY_ID_CACHE.pop(next(iter(_DAY_ID_CACHE)))
    _DAY_ID_CACHE[key] = (dates, out)
    return out


def daily_last(values, ts: pd.DatetimeIndex) -> pd.Series:
    """Last value of each session, indexed by session date."""
    values = np.asarray(values)
    dates = session_dates(ts)
    _, last = day_bounds_from_dates(dates)
    return pd.Series(values[last], index=pd.to_datetime(dates[last]))


def run(
    ts: pd.DatetimeIndex,
    opens: np.ndarray,
    closes: np.ndarray,
    weights: np.ndarray,
    start: str = DEFAULT_START,
    band: float = 0.02,
    slippage_bps: float = 1.0,
    start_equity: float = START_EQUITY,
    fill_log: bool = False,
) -> dict:
    """Slice a warmed-up panel to the test start and simulate it.

    `fill_log=True` also returns a per-fill log (see `simulate`).  The
    performance metrics still come from the compiled simulator when it is
    available; the Python pass is used only to produce the log.
    """
    i = start_index(ts, start)
    return simulate(
        ts[i:],
        opens[i:],
        closes[i:],
        weights[i:],
        band=band,
        slippage_bps=slippage_bps,
        start_equity=start_equity,
        fill_log=fill_log,
    )


def _load_simcore():
    if os.environ.get("BT_PURE_PYTHON") == "1":
        return None
    names = ("simcore.dll", "libsimcore.so", "libsimcore.dylib")
    base = Path(__file__).resolve().parent / "simcore" / "target" / "release"
    for name in names:
        path = base / name
        if not path.exists():
            continue
        lib = ctypes.CDLL(str(path))
        d, sz = ctypes.c_double, ctypes.c_size_t
        pd_, pi = ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_int64)
        lib.simcore_simulate.argtypes = [sz, sz, pd_, pd_, pd_, d, d, d, pd_, pd_, pi, pd_]
        lib.simcore_simulate.restype = ctypes.c_int32
        lib.simcore_simulate_many.argtypes = [sz, sz, sz, pd_, pd_, pd_, d, d, d,
                                              pd_, pd_, pi, pd_, sz]
        lib.simcore_simulate_many.restype = ctypes.c_int32
        # Newer entry points; an older DLL without them still works.
        if hasattr(lib, "simcore_check_weights"):
            lib.simcore_check_weights.argtypes = [sz, sz, pd_, pd_]
            lib.simcore_check_weights.restype = ctypes.c_int32
        if hasattr(lib, "simcore_simulate_many_ptrs"):
            lib.simcore_simulate_many_ptrs.argtypes = [
                sz, sz, sz, pd_, pd_, ctypes.POINTER(pd_), d, d, d, pd_, pd_, pi, pd_, sz]
            lib.simcore_simulate_many_ptrs.restype = ctypes.c_int32
        return lib
    return None


_SIMCORE = _load_simcore()


def _ptr(a: np.ndarray, ctype=ctypes.c_double):
    return a.ctypes.data_as(ctypes.POINTER(ctype))


def _weight_extremes(weights: np.ndarray) -> tuple[float, float]:
    """(min weight, max row sum) of a contiguous float64 array (..., k)."""
    k = weights.shape[-1]
    if (_SIMCORE is not None and hasattr(_SIMCORE, "simcore_check_weights")
            and weights.size and k):
        out = np.empty(2)
        rc = _SIMCORE.simcore_check_weights(weights.size // k, k, _ptr(weights), _ptr(out))
        if rc == 0:
            return float(out[0]), float(out[1])
    wmin = float(weights.min())
    if not np.isfinite(wmin) or wmin < -1e-9:
        return wmin, 0.0
    # Row sums by adding columns: the same left-to-right order as
    # `weights.sum(axis=-1)` for k <= 8, without numpy's slow short-axis reduce.
    rowsum = weights[..., 0].copy()
    for j in range(1, k):
        rowsum += weights[..., j]
    return wmin, (float(rowsum.max()) if rowsum.size else 0.0)


def _check_inputs(opens, closes, weights):
    weights = np.ascontiguousarray(weights, dtype=np.float64)
    n, k = weights.shape[-2:]
    if opens.shape != (n, k) or closes.shape != (n, k):
        raise ValueError("opens/closes/weights shapes do not match")
    wmin, rowmax = _weight_extremes(weights)
    if not np.isfinite(wmin):
        raise ValueError("weights contain non-finite values")
    if wmin < -1e-9:
        raise ValueError("weights must be non-negative and sum to <= 1")
    if not np.isfinite(rowmax) or rowmax > 1.001:
        raise ValueError("weights must be non-negative and sum to <= 1")
    return weights, n, k


# --------------------------------------------------------------------------- #
# Short positions
# --------------------------------------------------------------------------- #
BORROW_RATE = 0.005  # a year; QQQ usually costs about 0.25% at Interactive Brokers
MAX_SHORT = 2.0      # Regulation T: 50% initial margin


def signed_trades(shares, cash, px, target, band, slip) -> tuple[float, list[tuple[int, str, float, float]]]:
    """Move `shares` (changed in place) toward `target`, where a negative weight is a short.

    Sales and new shorts first, then purchases and covers; the same 2% band, slippage and order as
    `simulate_python`, and identical to it for long-only weights. Short proceeds stay with the broker
    as collateral: they never pay for purchases. Returns the cash and (column, side, shares, price)."""
    done = []
    book = cash
    for s in range(len(px)):
        book += shares[s] * px[s]
    if not book > 0:
        return cash, done
    want = []
    for s in range(len(px)):
        now, goal = shares[s] * px[s], target[s] * book
        if target[s] == 0:
            gap = -now
        else:
            gap = goal - now
            same_side = shares[s] * target[s] > 0
            if same_side and abs(gap) <= band * book:
                gap = 0.0
        want.append(gap)
    for s, gap in enumerate(want):
        if gap >= 0:
            continue
        qty = shares[s] if target[s] == 0 else -gap / px[s]
        price = px[s] * (1.0 - slip)
        cash += qty * price
        shares[s] -= qty
        if abs(shares[s]) < 1e-10:
            shares[s] = 0.0
        done.append((s, "sell", qty, price))
    for s, gap in enumerate(want):
        if gap <= 0:
            continue
        price = px[s] * (1.0 + slip)
        cover = min(-shares[s], gap / px[s]) if shares[s] < 0 else 0.0
        if cover:
            cash -= cover * price
            shares[s] += cover
            if abs(shares[s]) < 1e-10:
                shares[s] = 0.0
        rest = gap - cover * px[s]
        own = cash + sum(min(shares[j], 0.0) * px[j] for j in range(len(px)))  # without the short proceeds
        buy = min(rest / price, own / price) if target[s] > 0 else 0.0
        if buy > 1e-12:
            cash -= buy * price
            shares[s] += buy
        else:
            buy = 0.0
        if cover + buy > 0:
            done.append((s, "buy", cover + buy, price))
    return cash, done


def borrow_fee(short_value: float, days: int, rate: float = BORROW_RATE) -> float:
    """Fee for keeping a short overnight: 102% of its value, calendar days over 360 (the brokers' rule).
    A short opened and covered in one session pays none."""
    return 1.02 * short_value * rate * days / 360


def simulate_signed(ts, opens, closes, weights, band=0.02, slippage_bps=1.0, start_equity=START_EQUITY,
                    fill_log=False, borrow_rate=BORROW_RATE) -> dict:
    """`simulate` for weights with shorts. Costs of a short: slippage on the sale and on the cover, and
    the borrow fee each night. Prices include dividends, so a short already pays them. Its proceeds earn
    no interest. Longs may add up to 1, shorts to MAX_SHORT. The account stops at zero."""
    w = np.asarray(weights, dtype=float)
    n, k = w.shape
    if opens.shape != (n, k) or closes.shape != (n, k):
        raise ValueError("opens/closes/weights shapes do not match")
    if not np.isfinite(w).all():
        raise ValueError("weights contain non-finite values")
    if n and (np.clip(w, 0, None).sum(axis=1).max() > 1.001 or np.clip(w, None, 0).sum(axis=1).min() < -MAX_SHORT - 1e-9):
        raise ValueError(f"longs must sum to <= 1 and shorts to <= {MAX_SHORT:g}")
    day = pd.DatetimeIndex(ts).tz_localize(None).normalize().to_numpy().astype("datetime64[D]").astype(np.int64)
    slip = slippage_bps / 10_000.0
    nonzero = np.flatnonzero((w != 0).any(axis=1))
    o, c, rows = opens.tolist(), closes.tolist(), w.tolist()
    shares, cash = [0.0] * k, float(start_equity)
    equity, cash_curve = np.full(n, np.nan), np.full(n, np.nan)
    if n:
        equity[0] = cash_curve[0] = cash
    fills, traded, fees, log = 0, 0.0, 0.0, []
    i = 0
    while i < n - 1:
        if not any(shares) and not any(rows[i]):  # flat and staying flat: jump to the next order
            j = np.searchsorted(nonzero, i)
            stop = int(nonzero[j]) if j < len(nonzero) else n - 1
            equity[i + 1:stop + 1] = cash_curve[i + 1:stop + 1] = cash
            i = stop
            continue
        if day[i + 1] != day[i]:
            short = -sum(min(shares[s], 0.0) * c[i][s] for s in range(k))
            if short:
                fee = borrow_fee(short, int(day[i + 1] - day[i]), borrow_rate)
                cash -= fee
                fees += fee
        cash, done = signed_trades(shares, cash, o[i + 1], rows[i], band, slip)
        for s, side, qty, price in done:
            fills += 1
            traded += qty * price
            if fill_log:
                log.append({"ts": ts[i + 1], "notional": float(qty * price), "symbol": s, "side": side})
        value = cash
        for s in range(k):
            value += shares[s] * c[i + 1][s]
        if value <= 0:  # the broker closes the account
            equity[i + 1:] = cash_curve[i + 1:] = 0.0
            break
        equity[i + 1], cash_curve[i + 1] = value, cash
        i += 1
    out = {"ts": ts, "equity": equity, "cash": cash_curve, "fills": fills, "turnover": traded / start_equity,
           "borrow_fees": fees}
    if fill_log:
        out["fills_log"] = log
    return out


def simulate(
    ts: pd.DatetimeIndex,
    opens: np.ndarray,
    closes: np.ndarray,
    weights: np.ndarray,
    band: float = 0.02,
    slippage_bps: float = 1.0,
    start_equity: float = START_EQUITY,
    fill_log: bool = False,
) -> dict:
    """Next-open simulator. Weights with a short go to `simulate_signed`.

    `weights[i]` is the target set from the close of bar i and is executed at
    the open of bar i+1. Weights are fractions of current equity.

    With `fill_log=True`, the returned dict also has ``fills_log``: a list of
    ``{"ts", "notional", "symbol", "side"}`` dicts, one per trade, where
    ``symbol`` is the panel column index (0=QQQ, 1=TQQQ, 2=BIL) and
    ``notional`` is the post-slippage traded notional.  The metrics come from
    the compiled simulator when it is available; a Python pass is then used
    only for the log.  Without simcore, the Python result is used directly.
    """
    if np.size(weights) and np.min(weights) < -1e-9:
        return simulate_signed(ts, opens, closes, weights, band, slippage_bps, start_equity, fill_log)
    if _SIMCORE is None:
        return simulate_python(ts, opens, closes, weights, band, slippage_bps,
                               start_equity, fill_log=fill_log)
    weights, n, k = _check_inputs(opens, closes, weights)
    o = np.ascontiguousarray(opens, dtype=np.float64)
    c = np.ascontiguousarray(closes, dtype=np.float64)
    # simcore writes every element when n >= 1, so skip the NaN pre-fill.
    alloc = np.empty if n else (lambda shape: np.full(shape, np.nan))
    equity = alloc(n)
    cash = alloc(n)
    fills = np.zeros(1, dtype=np.int64)
    traded = np.zeros(1)
    rc = _SIMCORE.simcore_simulate(n, k, _ptr(o), _ptr(c), _ptr(weights), band,
                                   slippage_bps / 10_000.0, start_equity, _ptr(equity),
                                   _ptr(cash), _ptr(fills, ctypes.c_int64), _ptr(traded))
    if rc != 0:
        raise RuntimeError(f"simcore_simulate failed ({rc})")
    out = {"ts": ts, "equity": equity, "cash": cash, "fills": int(fills[0]),
           "turnover": float(traded[0]) / start_equity}
    if fill_log:
        out["fills_log"] = simulate_python(
            ts, opens, closes, weights, band, slippage_bps, start_equity,
            fill_log=True)["fills_log"]
    return out


def simulate_many(
    ts: pd.DatetimeIndex,
    opens: np.ndarray,
    closes: np.ndarray,
    weights_list,
    band: float = 0.02,
    slippage_bps: float = 1.0,
    start_equity: float = START_EQUITY,
    threads: int | None = None,
) -> list[dict]:
    """Simulate several weight matrices over the same prices, in parallel.

    Same results as calling `simulate` on each one. Memory: 8*n*k bytes per
    weight matrix plus 16*n per result (about 40 MB each on the 1-minute panel).
    """
    if any(np.size(w) and np.min(w) < -1e-9 for w in weights_list):
        return [simulate(ts, opens, closes, w, band, slippage_bps, start_equity) for w in weights_list]
    if _SIMCORE is None:
        return [simulate_python(ts, opens, closes, w, band, slippage_bps, start_equity)
                for w in weights_list]
    by_pointer = hasattr(_SIMCORE, "simcore_simulate_many_ptrs") and len(weights_list) > 0
    if by_pointer:
        # Validate each matrix in place and pass pointers: no stacked copy.
        mats = [_check_inputs(opens, closes, w)[0] for w in weights_list]
        n, k = mats[0].shape
        m = len(mats)
    else:
        W, n, k = _check_inputs(opens, closes,
                                np.stack([np.asarray(w, float) for w in weights_list]))
        m = W.shape[0]
    o = np.ascontiguousarray(opens, dtype=np.float64)
    c = np.ascontiguousarray(closes, dtype=np.float64)
    alloc = np.empty if n else (lambda shape: np.full(shape, np.nan))
    equity = alloc((m, n))
    cash = alloc((m, n))
    fills = np.zeros(m, dtype=np.int64)
    traded = np.zeros(m)
    threads = threads or int(os.environ.get("BT_THREADS", 0)) or os.cpu_count() or 1
    if by_pointer:
        ptrs = (ctypes.POINTER(ctypes.c_double) * m)(*[_ptr(w) for w in mats])
        rc = _SIMCORE.simcore_simulate_many_ptrs(
            m, n, k, _ptr(o), _ptr(c), ptrs, band, slippage_bps / 10_000.0, start_equity,
            _ptr(equity), _ptr(cash), _ptr(fills, ctypes.c_int64), _ptr(traded), threads)
    else:
        rc = _SIMCORE.simcore_simulate_many(m, n, k, _ptr(o), _ptr(c), _ptr(W), band,
                                            slippage_bps / 10_000.0, start_equity,
                                            _ptr(equity), _ptr(cash),
                                            _ptr(fills, ctypes.c_int64), _ptr(traded),
                                            threads)
    if rc != 0:
        raise RuntimeError(f"simcore_simulate_many failed ({rc})")
    return [{"ts": ts, "equity": equity[j], "cash": cash[j], "fills": int(fills[j]),
             "turnover": float(traded[j]) / start_equity} for j in range(m)]


def run_many(ts, opens, closes, weights_list, start=DEFAULT_START, band=0.02,
             slippage_bps=1.0, start_equity=START_EQUITY, threads=None) -> list[dict]:
    """`run` for a batch of weight matrices (see simulate_many)."""
    i = start_index(ts, start)
    return simulate_many(ts[i:], opens[i:], closes[i:], [np.asarray(w)[i:] for w in weights_list],
                         band, slippage_bps, start_equity, threads)


def simulate_python(
    ts: pd.DatetimeIndex,
    opens: np.ndarray,
    closes: np.ndarray,
    weights: np.ndarray,
    band: float = 0.02,
    slippage_bps: float = 1.0,
    start_equity: float = START_EQUITY,
    fill_log: bool = False,
) -> dict:
    """Reference pure-Python simulator (the original implementation).

    With `fill_log=True`, the result also contains ``fills_log``: one dict per
    trade with ``ts`` (the fill bar), ``notional`` (post-slippage), ``symbol``
    (panel column index) and ``side`` ("buy"/"sell").  The log is additive;
    the aggregate totals are this reference path's totals.
    """
    weights = np.asarray(weights, dtype=float)
    n, k = weights.shape
    if opens.shape != (n, k) or closes.shape != (n, k):
        raise ValueError("opens/closes/weights shapes do not match")
    if not np.isfinite(weights).all():
        raise ValueError("weights contain non-finite values")
    if (weights < -1e-9).any() or (weights.sum(axis=1) > 1.001).any():
        raise ValueError("weights must be non-negative and sum to <= 1")

    slip = slippage_bps / 10_000.0
    cash = start_equity
    shares = np.zeros(k)
    equity = np.full(n, np.nan)
    cash_curve = np.full(n, np.nan)
    fills = 0
    traded = 0.0
    fills_log: list[dict] = []

    def trade(i: int, target: np.ndarray) -> None:
        nonlocal cash, fills, traded
        px = opens[i]
        # Match the Rust simulator's sequential summation order.  Using
        # np.dot here can differ in the last bit and flip a borderline band
        # rebalance, which made the fill log disagree with the compiled count.
        book = cash
        for s in range(k):
            book += shares[s] * px[s]
        if not (book > 0):
            return
        # Sell side / exits first.
        for s in range(k):
            if shares[s] <= 0:
                continue
            if target[s] == 0:
                qty = shares[s]
            else:
                excess = shares[s] * px[s] - target[s] * book
                if excess <= band * book:
                    continue
                qty = excess / px[s]
            qty = min(qty, shares[s])
            if qty <= 0:
                continue
            price = px[s] * (1.0 - slip)
            notional = qty * price
            cash += notional
            traded += notional
            fills += 1
            if fill_log:
                fills_log.append({"ts": ts[i], "notional": float(notional),
                                  "symbol": int(s), "side": "sell"})
            shares[s] -= qty
            if shares[s] < 1e-10:
                shares[s] = 0.0
        # Buy side / resizes.
        for s in range(k):
            if target[s] <= 0:
                continue
            current = shares[s] * px[s]
            shortfall = target[s] * book - current
            is_new = shares[s] <= 0
            if not is_new and shortfall <= band * book:
                continue
            if shortfall <= 0:
                continue
            price = px[s] * (1.0 + slip)
            qty = min(shortfall / price, cash / price)
            if qty <= 1e-12:
                continue
            notional = qty * price
            cash -= notional
            traded += notional
            fills += 1
            if fill_log:
                fills_log.append({"ts": ts[i], "notional": float(notional),
                                  "symbol": int(s), "side": "buy"})
            shares[s] += qty

    equity[0] = start_equity
    cash_curve[0] = cash
    for i in range(n - 1):
        trade(i + 1, weights[i])
        equity[i + 1] = cash + float(np.dot(shares, closes[i + 1]))
        cash_curve[i + 1] = cash

    out = {
        "ts": ts,
        "equity": equity,
        "cash": cash_curve,
        "fills": fills,
        "turnover": traded / start_equity,
    }
    if fill_log:
        out["fills_log"] = fills_log
    return out


def _years(ts) -> float:
    return (ts[-1] - ts[0]).total_seconds() / (365.25 * 86400)


def _drawdown_buffer(eq: np.ndarray) -> np.ndarray:
    """eq / running peak - 1 (the drawdown curve), in one buffer."""
    tmp = np.maximum.accumulate(eq)
    np.divide(eq, tmp, out=tmp)
    np.subtract(tmp, 1.0, out=tmp)
    return tmp


def cagr_and_drawdown(result: dict) -> tuple[float, float]:
    """`stats(result)["cagr"]` and `["max_drawdown"]` without the rest."""
    eq = np.asarray(result["equity"], dtype=np.float64)
    years = _years(result["ts"])
    return (eq[-1] / eq[0]) ** (1.0 / years) - 1.0, float(-_drawdown_buffer(eq).min())


def stats(result: dict, bars_per_year: float) -> dict:
    # Same operations as the original one-liners, reusing scratch buffers
    # (allocating ~6 fresh 1-minute-length arrays per call dominated sweeps).
    eq = np.asarray(result["equity"], dtype=np.float64)
    rets = np.subtract(eq[1:], eq[:-1])          # np.diff(eq)
    np.divide(rets, eq[:-1], out=rets)
    years = _years(result["ts"])
    tmp = _drawdown_buffer(eq)
    max_drawdown = float(-tmp.min())
    mean_ret = float(np.mean(rets))
    std_ret = float(np.std(rets, ddof=0))
    downside = np.minimum(rets, 0.0)
    np.multiply(downside, downside, out=downside)  # downside**2
    downside_sq = float(np.mean(downside))
    np.subtract(eq, result["cash"], out=tmp)
    np.divide(tmp, eq, out=tmp)
    exposure = float(np.mean(tmp))
    return {
        "cagr": (eq[-1] / eq[0]) ** (1.0 / years) - 1.0,
        "total_return": eq[-1] / eq[0] - 1.0,
        "max_drawdown": max_drawdown,
        "volatility": std_ret * np.sqrt(bars_per_year),
        "sharpe": (
            mean_ret / std_ret * np.sqrt(bars_per_year)
        )
        if std_ret > 0
        else 0.0,
        "sortino": (
            mean_ret / np.sqrt(downside_sq) * np.sqrt(bars_per_year)
        )
        if downside_sq > 0
        else 0.0,
        "exposure": exposure,
        "fills": result["fills"],
        "turnover": result["turnover"],
        "ending_equity": float(eq[-1]),
        "years": years,
    }


def benchmark(close: np.ndarray, ts: pd.DatetimeIndex, bars_per_year: float) -> dict:
    rets = np.diff(close) / close[:-1]
    years = (ts[-1] - ts[0]).total_seconds() / (365.25 * 86400)
    peak = np.maximum.accumulate(close)
    return {
        "cagr": float((close[-1] / close[0]) ** (1.0 / years) - 1.0),
        "total_return": float(close[-1] / close[0] - 1.0),
        "max_drawdown": float(-(close / peak - 1.0).min()),
        "volatility": float(np.std(rets, ddof=0) * np.sqrt(bars_per_year)),
        "sharpe": float(np.mean(rets) / np.std(rets, ddof=0) * np.sqrt(bars_per_year)),
        "ending_equity": float(START_EQUITY * close[-1] / close[0]),
        "years": years,
    }


def yearly(ts: pd.DatetimeIndex, equity: np.ndarray, bench: np.ndarray) -> dict[int, dict]:
    out: dict[int, dict] = {}
    years = sorted(set(ts.year))
    for year in years:
        mask = ts.year == year
        e = equity[mask]
        b = bench[mask]
        if len(e) < 2:
            continue
        out[int(year)] = {
            "strategy": float(e[-1] / e[0] - 1.0),
            "benchmark": float(b[-1] / b[0] - 1.0),
        }
    return out


def print_summary(label: str, s: dict, b: dict) -> None:
    print(f"\n{label}")
    print(
        f"  CAGR {s['cagr']*100:6.2f}%  DD {s['max_drawdown']*100:5.2f}%  "
        f"vol {s['volatility']*100:5.2f}%  Sharpe {s['sharpe']:4.2f}  "
        f"end ${s['ending_equity']:,.0f}"
    )
    print(
        f"  bench CAGR {b['cagr']*100:6.2f}%  DD {b['max_drawdown']*100:5.2f}%  "
        f"vol {b['volatility']*100:5.2f}%  Sharpe {b['sharpe']:4.2f}  "
        f"end ${b['ending_equity']:,.0f}"
    )
    print(f"  fills {s['fills']:,}  turnover {s['turnover']:.1f}x  exposure {s['exposure']*100:.1f}%")
