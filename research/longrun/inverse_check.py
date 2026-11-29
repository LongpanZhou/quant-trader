"""Re-run the published inversion tests on the corrected long-run panel.

    python research/longrun/inverse_check.py                 # all four
    python research/longrun/inverse_check.py dual-speed-regime

The inversion is the long-only signal complement used in docs/inverse_test.md:
for a (QQQ, TQQQ, BIL) book, risk = w_QQQ + w_TQQQ, and the inverse holds
    w_QQQ = 0, w_TQQQ = 1 - risk, w_BIL = risk.
It is not a short. The original strategy code is unchanged; only the target
weights are transformed before the same 2% band / 1 bp simulator.

Writes data/longrun/inverse/<dataset>/<slug>.json and prints a summary.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import run as R  # noqa: E402

SLUGS = ["dual-speed-regime", "family-intraday-microstructure-day",
         "family-session-timing", "family-financials-rotation"]
OUT = ROOT / "data" / "longrun" / "inverse"


def invert(w: np.ndarray) -> np.ndarray:
    w = np.asarray(w, dtype=float)
    out = np.zeros_like(w)
    if w.shape[1] == 3:
        risk = np.clip(w[:, 0] + w[:, 1], 0.0, 1.0)
        out[:, 1] = 1.0 - risk
        out[:, 2] = risk
    elif w.shape[1] == 2:  # TQQQ, BIL
        out[:, 0] = 1.0 - w[:, 0]
        out[:, 1] = w[:, 0]
    else:  # TQQQ only; the rest is cash
        out[:, 0] = 1.0 - w[:, 0]
    return out


def stats(dates: list[str], values: list[float]) -> dict:
    v = np.asarray(values, dtype=float)
    years = (pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days / 365.25
    r = v[1:] / v[:-1] - 1
    return {"cagr": float((v[-1] / v[0]) ** (1 / years) - 1), "dd": float(-(v / np.maximum.accumulate(v) - 1).min()),
            "sharpe": float(r.mean() / r.std() * np.sqrt(252)), "multiple": float(v[-1] / v[0])}


def run_one(slug: str, dataset: str = "hybrid") -> dict:
    import warnings
    warnings.filterwarnings("ignore")
    reads: list = []
    R.use_dataset(dataset, reads)
    sys.path.insert(0, str(ROOT / "research" / "paper"))
    import compute
    mode = json.loads((ROOT / "research" / "paper" / "registry.json").read_text(encoding="utf-8"))[slug]["mode"]
    original = json.loads((ROOT / "data" / "longrun" / "results" / dataset / f"{slug}.json").read_text(encoding="utf-8"))
    start, warm = original["start"], original["warm"]
    end = R.hybrid_end() if dataset == "hybrid" else R.PSEUDO_END
    if dataset == "hybrid":
        mod = R.load_long(slug, start, warm, end)
    else:
        mod = compute.load(slug, end)
    minute, daily = compute.panels(end, need_daily=(mode == "daily"))
    w = compute.weights(slug, mod, mode, end, minute, daily)
    ts, o, c = minute
    r = compute.bt.run(ts, o, c, invert(w), start, band=0.02, slippage_bps=1.0)
    s = pd.Series(r["equity"], index=pd.DatetimeIndex(r["ts"]))
    curve = s.groupby(s.index.date).last()
    curve = curve / curve.iloc[0] * 100.0
    dates = [str(d) for d in curve.index]
    values = [round(float(v), 6) for v in curve.to_numpy()]
    return {"slug": slug, "dataset": dataset, "start": dates[0], "end": dates[-1], "dates": dates, "values": values,
            "original": {"cagr": original["values"][-1] / original["values"][0], "start": original["start"]},
            **stats(dates, values)}


def main() -> None:
    slugs = sys.argv[1:] or SLUGS
    for slug in slugs:
        p = subprocess.run([sys.executable, __file__, "--one", slug], capture_output=True, text=True, cwd=ROOT)
        line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT ")), None)
        if not line:
            print("ERR", slug, (p.stderr or p.stdout)[-800:])
            continue
        row = json.loads(line[7:])
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "hybrid").mkdir(parents=True, exist_ok=True)
        (OUT / "hybrid" / f"{slug}.json").write_text(json.dumps(row), encoding="utf-8")
        orig = json.loads((ROOT / "data" / "longrun" / "results" / "hybrid" / f"{slug}.json").read_text(encoding="utf-8"))
        o = stats(orig["dates"], orig["values"])
        print(f"{slug:38s} original {o['cagr']:7.2%}/{o['dd']:6.2%}/{o['sharpe']:5.2f}  "
              f"inverse {row['cagr']:7.2%}/{row['dd']:6.2%}/{row['sharpe']:5.2f}  "
              f"{row['start']}..{row['end']}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--one":
        print("RESULT " + json.dumps(run_one(sys.argv[2])))
    else:
        main()
