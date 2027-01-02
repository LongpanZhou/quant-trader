"""Which part of the best strategies earns the return? Each part is switched off in turn, real minutes, 1 bp a side.

    python research/foundations/ablation.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
import bt  # noqa: E402

START, END, SPLIT = "2016-01-04", "2026-10-23", "2024-01-01"


def load(path: str):
    spec = importlib.util.spec_from_file_location("m_" + str(abs(hash(path))), ROOT / path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def daily_returns(ts, o, c, w, bps=1.0) -> pd.Series:
    r = bt.run(ts, o, c, w, START, band=0.02, slippage_bps=bps)
    s = pd.Series(r["equity"], index=pd.DatetimeIndex(r["ts"]))
    s = s.groupby(s.index.date).last()
    return pd.Series(s.to_numpy(), index=pd.to_datetime(s.index)).pct_change().dropna()


def main() -> None:
    ts, o, c = bt.panel(("QQQ", "TQQQ", "BIL"), START, END, "1min", warmup_days=0)
    one = lambda col: np.tile(np.eye(3)[col], (len(ts), 1))
    rf = daily_returns(ts, o, c, one(2), 0.0)
    froth = load("research/agents2/ratio-pairs/strategy.py")
    close = load("research/strategies/family-close-location/strategy.py")
    stop = load("research/strategies/vol-scaled-crash-stop/base_strategy.py")
    adapter = load("research/strategies/vol-scaled-crash-stop/strategy.py")
    fast = load("research/strategies/fast-trend-vol/strategy.py")
    get = lambda out: np.asarray(out[0] if isinstance(out, tuple) else out, float)

    def vscs(**kw):
        keep = adapter.base.build_weights
        adapter.base.build_weights = lambda *a: keep(*a, **kw)
        try:
            return get(adapter.build_weights(ts, o, c))
        finally:
            adapter.base.build_weights = keep

    books = {
        "QQQ": one(0), "TQQQ": one(1),
        "ratio-froth: as published": get(froth.build_weights(ts, o, c)),
        "ratio-froth: no stop": get(froth.build_weights(ts, o, c, use_stop=False)),
        "ratio-froth: no froth switch": get(froth.build_weights(ts, o, c, use_overlay=False)),
        "ratio-froth: trend only": get(froth.build_weights(ts, o, c, use_overlay=False, use_stop=False)),
        "close-location: as published": get(close.build_weights(ts, o, c)),
        "vol-scaled-crash-stop: as published": vscs(),
        "vol-scaled-crash-stop: no stop": vscs(atr_mult=99.0, dist_floor=0.99, dist_cap=0.99),
        "fast-trend-vol: as published": get(fast.build_weights(ts, o, c)),
    }
    out = {}
    for name, w in books.items():
        if w.shape[1] == 2:
            w = np.column_stack([np.zeros(len(w)), w])
        row = {}
        for bps in (1.0, 5.0):
            x = (daily_returns(ts, o, c, w, bps) - rf).dropna()
            sh = lambda v: round(float(v.mean() / v.std() * 252 ** 0.5), 2)
            row[f"{bps:g}bp"] = [sh(x), sh(x[x.index < SPLIT]), sh(x[x.index >= SPLIT])]
        out[name] = row
        print(f"{name:38s} 1bp full/2016-23/2024+ {row['1bp']}   5bp {row['5bp']}", flush=True)
    (Path(__file__).parent / "ablation.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
