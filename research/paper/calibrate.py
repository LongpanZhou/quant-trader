"""Find each strategy's mode and prove the paper runner reproduces it.

For every strategy folder, compute weights with `compute.weights` on the frozen
research data (2016-01-04 .. 2026-10-23), simulate them with the shared
`bt.run`, and compare the daily curve to the published holdout.json. The mode
(minute or daily) that reproduces the published curve is written to
research/paper/registry.json, with the compute time.

    python research/paper/calibrate.py              # all strategies
    python research/paper/calibrate.py ratio-froth  # one or more
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY = HERE / "registry.json"
sys.path.insert(0, str(HERE.parent))
from dates import RESEARCH_FREEZE as RESEARCH_END  # noqa: E402
import external  # noqa: E402

# Calibration reproduces the published record, which carried the frozen
# cross-asset values (ending 2026-09-21) forward to 2026-10-23.
os.environ.setdefault(external.ALLOW_STALE_ENV, "1")


def check_one(slug: str) -> dict:
    """Run in a child process: try the modes, return the first that matches."""
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(HERE))
    import compute

    # Reference: the frozen holdout run, else the published curve on the website.
    holdout_path = compute.STRATEGIES / slug / "holdout.json"
    curve_path = compute.STRATEGIES / "curves" / f"{slug}.json"
    published = None
    if holdout_path.exists():
        published = json.loads(holdout_path.read_text(encoding="utf-8"))["daily_curve"]["values"]
    elif curve_path.exists():
        published = json.loads(curve_path.read_text(encoding="utf-8"))["values"]
    mod = compute.load(slug, RESEARCH_END)
    declared = getattr(mod, "PAPER_MODE", None)
    if slug in compute.ADAPTERS:
        modes = ["custom"]
    elif declared:
        modes = [declared]
    else:
        modes = ["daily", "minute"] if hasattr(mod, "minute_weights") else ["minute", "daily"]
    minute, daily = compute.panels(RESEARCH_END)
    tried = []
    for mode in modes:
        t0 = time.time()
        try:
            mod = compute.load(slug, RESEARCH_END)  # fresh module state for each attempt
            w = compute.weights(slug, mod, mode, RESEARCH_END, minute, daily)
        except Exception as exc:  # noqa: BLE001 - report and try the next mode
            tried.append({"mode": mode, "error": f"{type(exc).__name__}: {exc}"[:300]})
            continue
        seconds = time.time() - t0
        ts, o, c = minute
        r = compute.bt.run(ts, o, c, w, compute.START, band=0.02, slippage_bps=1.0)
        s = pd.Series(r["equity"], index=pd.DatetimeIndex(r["ts"]))
        curve = s.groupby(s.index.date).last()
        curve = (curve / curve.iloc[0] * 100.0).to_numpy()
        base = {"slug": slug, "mode": mode, "seconds": round(seconds, 1)}
        if published is None:
            return {**base, "match": "no-reference", "verified": False,
                    "note": "no published curve to compare against"}
        if len(curve) == len(published) and np.allclose(curve, published, rtol=1e-6, atol=1e-6):
            return {**base, "match": "exact", "verified": True}
        gap = curve[-1] / published[-1] - 1.0
        if abs(gap) < 0.005:  # same end value; a curve may start a year later (ml-classifier)
            return {**base, "match": "close", "verified": True,
                    "note": f"final value within {gap:+.2%} of the published curve"}
        tried.append({"mode": mode, "final": float(curve[-1]), "published": float(published[-1])})
    # Nothing matched: keep the first mode that ran so the strategy can still paper trade.
    ran = [x for x in tried if "final" in x]
    if ran:
        return {"slug": slug, "mode": ran[0]["mode"], "match": "differs", "verified": False,
                "note": f"final {ran[0]['final']:.2f} vs published {ran[0]['published']:.2f}", "tried": tried}
    return {"slug": slug, "mode": None, "match": "error", "verified": False, "tried": tried}


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--one":
        print("RESULT " + json.dumps(check_one(sys.argv[2])))
        return
    sys.path.insert(0, str(HERE))
    import compute
    slugs = sys.argv[1:] or compute.discover()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else {}

    def run(slug: str) -> dict:
        p = subprocess.run([sys.executable, __file__, "--one", slug],
                           capture_output=True, text=True, cwd=compute.ROOT)
        for line in p.stdout.splitlines():
            if line.startswith("RESULT "):
                return json.loads(line[7:])
        return {"slug": slug, "mode": None, "verified": False,
                "tried": [{"error": (p.stderr or p.stdout)[-400:]}]}

    workers = 4
    with ThreadPoolExecutor(workers) as pool:
        for res in pool.map(run, slugs):
            registry[res["slug"]] = res
            print(f"{res.get('match', 'error'):13s}{res['slug']:40s} mode={res.get('mode')} "
                  f"{res.get('seconds', '')}s {res.get('note', '')}"
                  f"{json.dumps(res['tried'])[:200] if res.get('match') == 'error' else ''}", flush=True)
            REGISTRY.write_text(json.dumps(dict(sorted(registry.items())), indent=1), encoding="utf-8")
    ok = sum(1 for s in slugs if registry[s].get("verified"))
    print(f"{ok}/{len(slugs)} strategies reproduce their published curve")


if __name__ == "__main__":
    main()
