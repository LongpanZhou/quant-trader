"""Load any strategy folder and compute its QQQ/TQQQ/BIL target weights.

This mirrors `research/strategies/run_holdout.py` (the code that produced every
published curve) but takes the panel end date as a parameter, so the same call
works on the frozen research data and on the live data from `live_data.py`.

A strategy is any folder `research/strategies/<slug>/strategy.py` with a
`build_weights(ts, opens, closes)` function. Its mode is either:

  minute  build_weights gets the 1-minute panel and returns one row per minute
  daily   build_weights gets the daily panel; row k (set at session k's close)
          is held during session k+1

`calibrate.py` finds the mode by reproducing the published holdout curve and
records it in research/paper/registry.json. A new strategy can also declare
`PAPER_MODE = "daily"` (or "minute") in its strategy.py.
"""
from __future__ import annotations

import importlib.util
import inspect
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STRATEGIES = ROOT / "research" / "strategies"
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(STRATEGIES))
import bt  # noqa: E402
from dates import RESEARCH_FREEZE, RESEARCH_START  # noqa: E402

START = RESEARCH_START
SYMBOLS = ("QQQ", "TQQQ", "BIL")

# Shape adapters, as in run_holdout.py.
TWO_COL_TQQQ_BIL = {"family-intraday-microstructure", "family-intraday-microstructure-day"}
ONE_COL_TQQQ = {"family-ml-microstructure"}


def discover() -> list[str]:
    """Every strategy folder that has a strategy.py."""
    return sorted(p.parent.name for p in STRATEGIES.glob("*/strategy.py"))


RESEARCH_END = RESEARCH_FREEZE  # last day of the frozen research data

# Scheduled calendars written into strategy files stop at the research end.
# These are the remaining dates the Federal Reserve and the options-expiry rule
# had already fixed in advance; they are only added for a live end date.
LIVE_SOURCE_PATCHES = {
    "fomc-opex-window": [
        ("2026-07-29 2026-09-16\n", "2026-07-29 2026-09-16 2026-10-28 2026-12-09\n"),
        ("2026-09-18 2026-10-16\n", "2026-09-18 2026-10-16 2026-11-20 2026-12-18 2027-01-15 2027-02-19\n"),
        ("CALENDAR_END = date(2026, 10, 23)", "CALENDAR_END = date(2027, 2, 19)"),
    ],
}


def _live_source(slug: str, source: str, end: str) -> str:
    """Move the frozen research end date to `end` (as capture_full.py did for the
    development end), so no strategy silently stops reading data at 2026-10-23."""
    e = pd.Timestamp(end)
    for old, new in LIVE_SOURCE_PATCHES.get(slug, []):
        if old not in source:
            raise RuntimeError(f"{slug}: live calendar patch no longer applies ({old[:30]!r})")
        source = source.replace(old, new)
    for q in ('"', "'"):
        source = source.replace(f"{q}{RESEARCH_END}{q}", f"{q}{e:%Y-%m-%d}{q}")
        day_after = pd.Timestamp(RESEARCH_END) + pd.Timedelta(days=1)
        source = source.replace(f"{q}{day_after:%Y-%m-%d}{q}", f"{q}{e + pd.Timedelta(days=1):%Y-%m-%d}{q}")
    return source


_SHARED_END_ATTRS: dict[tuple[str, str], str] = {}


def _move_shared_end(end: str) -> None:
    """Shared research modules (cross_asset, minute_marks, bt, ...) keep the frozen
    end in module constants; point them at `end` too."""
    research = str(ROOT / "research")
    own = str(Path(__file__).resolve().parent)  # never rewrite this package's own constants
    longrun = str(ROOT / "research" / "longrun")  # nor the long-run runner's
    dates_py = str(ROOT / "research" / "dates.py")  # nor the named research dates themselves
    for name, m in list(sys.modules.items()):
        path = getattr(m, "__file__", None) or ""
        if (not path.startswith(research) or path.startswith(own) or path.startswith(longrun)
                or path == dates_py or name.startswith("paper_")):
            continue
        for attr, value in list(vars(m).items()):
            key = (name, attr)
            if key not in _SHARED_END_ATTRS:
                if isinstance(value, str) and value == RESEARCH_END:
                    _SHARED_END_ATTRS[key] = "str"
                elif isinstance(value, pd.Timestamp) and value == pd.Timestamp(RESEARCH_END):
                    _SHARED_END_ATTRS[key] = "ts"
                else:
                    continue
            setattr(m, attr, end if _SHARED_END_ATTRS[key] == "str" else pd.Timestamp(end))


def load(slug: str, end: str | None = None):
    """Import a strategy. Legacy strategies (see ADAPTERS) whose published curve was
    made by moving their hard-coded development dates to the panel end get the same
    treatment here, as research/capture_full.py did."""
    path = STRATEGIES / slug / "strategy.py"
    if not path.exists():
        raise FileNotFoundError(f"missing {path}")
    name = "paper_" + slug.replace("-", "_")
    sys.path.insert(0, str(path.parent))  # some strategies keep a local harness.py
    live = bool(end) and pd.Timestamp(end) > pd.Timestamp(RESEARCH_END)
    shift = bool(end) and ADAPTERS.get(slug, {}).get("shift_dates")
    if live or shift:
        source = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        e = pd.Timestamp(end)
        if shift:
            for q in ('"', "'"):
                source = source.replace(f"{q}2023-12-29{q}", f"{q}{e:%Y-%m-%d}{q}")
                source = source.replace(f"{q}2023-12-30{q}", f"{q}{e + pd.Timedelta(days=1):%Y-%m-%d}{q}")
                source = source.replace(f"{q}2023-12-01{q}", f"{q}{e:%Y-%m}-01{q}")
        if live:
            source = _live_source(slug, source, end)
            _move_shared_end(end)  # before exec, for constants copied at import time
        mod = type(sys)(name)
        mod.__file__ = str(path)
        sys.modules[name] = mod
        exec(compile(source, str(path), "exec"), mod.__dict__)
        if live:
            _move_shared_end(end)
        return mod
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _align(ts_own: pd.DatetimeIndex, w: np.ndarray, ts: pd.DatetimeIndex) -> np.ndarray:
    """Re-index weights computed on a strategy's own panel onto the shared minute panel."""
    idx = pd.DatetimeIndex(ts_own).get_indexer(ts)
    if (idx < 0).any():
        raise RuntimeError(f"{int((idx < 0).sum())} shared-panel minutes missing from the strategy panel")
    return _to_three(np.asarray(w, dtype=float), len(ts_own))[idx]


def _dual_speed(mod, end, ts, o, c):
    ts2, o2, c2 = bt.panel(mod.SYMS, START, end, "1min", warmup_days=500)
    out = mod.build_weights(ts2, o2, c2)
    return _align(ts2, out[0] if isinstance(out, tuple) else out, ts)


def _ml_classifier(mod, end, ts, o, c):
    from minute_marks import to_minutes
    ts5, o5, c5 = bt.panel(mod.SYMBOLS, START, end, "5min")
    tsd, od, cd = bt.panel(mod.SYMBOLS, START, end, "1D")
    ts1, _, _ = bt.panel(mod.SYMBOLS, START, end, "1min")
    feats = mod.build_features(ts5, o5, c5, tsd, od, cd)
    w, _ = mod.build_weights(tsd, feats, od, cd)
    return _align(ts1, to_minutes(tsd, w, ts1, "1D"), ts)


def _ml_crash(mod, end, ts, o, c):
    ts1, o1, c1 = bt.panel(mod.SYMS, START, end, "1min")
    tsd, od, cd = bt.panel(mod.SYMS, START, end, "1D")
    out = mod.build_weights(ts1, o1, c1, tsd, od, cd, last_year=pd.Timestamp(end).year)
    return _align(ts1, out[0], ts)


def _time_of_day(mod, end, ts, o, c):
    return mod.build_weights(ts, o, c, mod.Params())[0]


# Legacy strategies whose build_weights needs more than (ts, opens, closes).
# Each reproduces how the strategy's own main() built its published curve.
ADAPTERS = {
    "dual-speed-regime": {"fn": _dual_speed},
    "ml-classifier": {"fn": _ml_classifier, "shift_dates": True},
    "ml-crash-overlay-winner": {"fn": _ml_crash},
    "time-of-day": {"fn": _time_of_day},
}


def _to_three(w, n: int) -> np.ndarray:
    w = np.asarray(w, dtype=float)
    if w.shape == (n, 3):
        return w
    if w.shape == (n, 2):
        out = np.zeros((n, 3))
        out[:, :2] = w
        return out
    raise ValueError(f"build_weights returned {w.shape}, expected {(n, 3)} or {(n, 2)}")


def _one_col_to_three(w, n: int) -> np.ndarray:
    w = np.asarray(w, dtype=float).reshape(-1)
    if len(w) != n:
        raise ValueError(f"expected {n} TQQQ weights, got {len(w)}")
    out = np.zeros((n, 3))
    out[:, 1] = np.clip(w, 0.0, 1.0)
    out[:, 2] = 1.0 - out[:, 1]
    return out


def _tqqq_bil_to_three(w, n: int) -> np.ndarray:
    w = np.asarray(w, dtype=float)
    if w.shape != (n, 2):
        raise ValueError(f"expected {(n, 2)} TQQQ/BIL weights, got {w.shape}")
    out = np.zeros((n, 3))
    out[:, 1] = w[:, 0]
    out[:, 2] = w[:, 1]
    return out


def _lift_end(mod, end: str) -> None:
    """Strategies that carry a dev-window guard read END/DEV_END; point them at `end`."""
    if hasattr(mod, "END"):
        mod.END = end
    if hasattr(mod, "DEV_END"):
        mod.DEV_END = pd.Timestamp(end)


def _build_full(mod, ts, o, c, end: str):
    if hasattr(mod, "build_holdout_weights"):
        return mod.build_holdout_weights(ts, o, c)
    try:
        return mod.build_weights(ts, o, c)
    except (ValueError, RuntimeError, AssertionError) as exc:
        msg = str(exc).lower()
        if ("development window" not in msg and "past the development" not in msg
                and "holdout" not in msg):
            raise
        _lift_end(mod, end)
        return mod.build_weights(ts, o, c)


def expand_daily_weights(wd, tsd: pd.DatetimeIndex, ts1: pd.DatetimeIndex) -> np.ndarray:
    """Daily row k (set at session k's close) is held during session k+1.

    bt fills weights[i] at bar i+1's open, so row k is written on session k's last
    bar as well: it fills at session k+1's first open (09:30), the "next open"
    the strategies describe, not at 09:31."""
    wd = np.asarray(wd, dtype=float)
    if wd.ndim != 2 or wd.shape[1] != 3 or len(wd) != len(tsd):
        raise ValueError(f"daily weights {wd.shape} do not match {len(tsd)} sessions")
    dates_d = bt.session_dates(tsd)
    dates_m_bar = bt.session_dates(ts1)
    first, last = bt.day_bounds_from_dates(dates_m_bar)
    dates_m = dates_m_bar[first]
    counts = last - first + 1
    idx = np.searchsorted(dates_d, dates_m)
    if (idx >= len(dates_d)).any() or not np.array_equal(dates_d[idx], dates_m):
        raise RuntimeError("daily and minute session calendars do not align")
    target = np.zeros_like(wd)
    target[1:] = wd[:-1]
    out = np.repeat(target[idx], counts, axis=0)
    out[last] = wd[idx]
    return out


def _build_daily(mod, tsd, od, cd, ts1, end: str) -> np.ndarray:
    kw = {}
    if "end" in inspect.signature(mod.build_weights).parameters:
        kw["end"] = end
    out = mod.build_weights(tsd, od, cd, **kw)
    states = out[0] if isinstance(out, tuple) else out
    if np.asarray(states).ndim == 2 and np.asarray(states).shape[1] == 3:
        return expand_daily_weights(states, tsd, ts1)
    return _to_three(mod.minute_weights(states, tsd, ts1), len(ts1))


def weights(slug: str, mod, mode: str, end: str, minute_panel, daily_panel=None) -> np.ndarray:
    """(n_minutes, 3) target weights over the minute panel, exactly as published."""
    ts, o, c = minute_panel
    if mode == "custom":
        w = ADAPTERS[slug]["fn"](mod, end, ts, o, c)
        return _check(_to_three(np.asarray(w, dtype=float), len(ts)))
    if slug == "cross-asset-momentum":
        mod.DEV_END = pd.Timestamp(end)
    if mode == "daily":
        tsd, od, cd = daily_panel
        if slug == "family-ml-microstructure":
            _lift_end(mod, end)
            feats = mod.build_feature_panel(end=end)
            out = mod.build_weights(tsd, od, cd, features=feats)
            states = out[0] if isinstance(out, tuple) else out
            w = mod.minute_weights(states, ts)
            if slug in ONE_COL_TQQQ:
                w = _one_col_to_three(w, len(ts))
        else:
            w = _build_daily(mod, tsd, od, cd, ts, end)
    elif slug in TWO_COL_TQQQ_BIL:
        out = _build_full(mod, ts, o[:, [1, 2]], c[:, [1, 2]], end)
        w = _tqqq_bil_to_three(out[0] if isinstance(out, tuple) else out, len(ts))
    else:
        out = _build_full(mod, ts, o, c, end)
        w = out[0] if isinstance(out, tuple) else out
    return _check(_to_three(np.asarray(w, dtype=float), len(ts)))


def _check(w: np.ndarray) -> np.ndarray:
    if not np.isfinite(w).all():
        raise ValueError("weights contain non-finite values")
    if (np.clip(w, 0, None).sum(axis=1) > 1.001).any() or (np.clip(w, None, 0).sum(axis=1) < -bt.MAX_SHORT - 1e-9).any():
        raise ValueError(f"longs must sum to <= 1 and shorts to <= {bt.MAX_SHORT:g}")
    return w


def panels(end: str, need_daily: bool = True):
    minute = bt.panel(SYMBOLS, START, end, "1min", warmup_days=0)
    daily = bt.panel(SYMBOLS, START, end, "1D", warmup_days=0) if need_daily else None
    return minute, daily
