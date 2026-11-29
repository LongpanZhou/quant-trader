"""Rehearse the live paper-trading loop on a past session, minute by minute.

For each minute t in the window, this does what `paper.py run` does live:
publish only the bars before t (plus the padded forming session), compute every
strategy's target in the worker pool, and trade a throwaway account at bar t's
open. At the end it checks each account against the research simulator
(bt.simulate_python) run on the same minutes with the full-data weights:
the equity must match.

    python research/paper/replay.py                                # 2026-11-25 09:30-09:45
    python research/paper/replay.py --date 2026-11-24 --start 15:45 --end 16:00 --only ratio-froth

Accounts go to data/paper-replay/ and are wiped at the start of every replay.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import paper  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-11-25")
    ap.add_argument("--start", default="09:30")
    ap.add_argument("--end", default="09:45", help="exclusive")
    ap.add_argument("--only")
    args = ap.parse_args()

    import numpy as np
    import pandas as pd
    import compute
    import live_data

    replay_dir = paper.ROOT / "data" / "paper-replay"
    shutil.rmtree(replay_dir, ignore_errors=True)
    paper.PAPER_DIR = replay_dir  # Account() and log() write here
    slugs = paper.select(args.only, None)
    modes = {s: paper.registry()[s]["mode"] for s in slugs}

    live_data.refresh_minutes()
    full = {s: live_data._store(s).copy() for s in paper.SYMBOLS}
    ny = "America/New_York"
    minutes = pd.date_range(pd.Timestamp(f"{args.date} {args.start}", tz=ny),
                            pd.Timestamp(f"{args.date} {args.end}", tz=ny), freq="1min", inclusive="left")
    by_ts = {s: full[s].set_index(full[s]["ts"].dt.tz_convert(ny)) for s in paper.SYMBOLS}
    targets = {s: [] for s in slugs}
    pool = mp.Pool(paper.WORKERS, initializer=paper._init_worker)
    try:
        for t in minutes:
            t0 = time.time()
            for s in paper.SYMBOLS:  # hide everything from t on
                live_data._STORE[s] = full[s][full[s]["ts"] < t.tz_convert("UTC")]
            px = {s: float(by_ts[s].loc[t, "open"]) for s in paper.SYMBOLS}
            live_data.publish({"ts": t, "prices": px})
            results = pool.map(paper._target, [(s, modes[s], args.date, str(t)) for s in slugs])
            fills = 0
            for r in results:
                if not r["ok"]:
                    raise SystemExit(f"{r['slug']} failed at {t}: {r['error']}\n{r['trace']}")
                acct = paper.Account(r["slug"])
                acct.s["created"] = "2000-01-01T00:00:00"  # no dividends inside a replay
                fills += len(acct.rebalance(r["weights"], px))
                acct.save()
                targets[r["slug"]].append(r["weights"])
            print(f"{t:%H:%M} {len(results)} targets, {fills} fills, {time.time() - t0:.1f}s", flush=True)
    finally:
        pool.close()
        for s in paper.SYMBOLS:
            live_data._STORE[s] = full[s]
        live_data.publish(None)

    # Reference: the research simulator on the same minutes, with weights from the full data.
    live_data.use_live_data()
    m, d = compute.panels(args.date, need_daily=True)
    ts, o, c = m
    i0 = int(ts.searchsorted(minutes[0]))
    i1 = int(ts.searchsorted(minutes[-1]))
    bad = 0
    print(f"\n{'strategy':40s} {'replay equity':>14s} {'simulator':>14s}  match")
    for s in slugs:
        w = compute.weights(s, compute.load(s, args.date), modes[s], args.date, m, d if modes[s] == "daily" else None)
        same_targets = np.allclose(np.array(targets[s]), w[i0 - 1:i1], atol=1e-12)
        # simulate_python trades row i at bar i+1's open: start one row before the window.
        sim = compute.bt.simulate_python(ts[i0 - 1:i1 + 1], o[i0 - 1:i1 + 1], c[i0 - 1:i1 + 1],
                                         w[i0 - 1:i1 + 1], band=paper.BAND, slippage_bps=paper.SLIPPAGE_BPS,
                                         start_equity=paper.START_EQUITY)
        a = paper.Account(s).s
        eq = a["cash"] + sum(a["shares"][k] * c[i1, j] for j, k in enumerate(paper.SYMBOLS))
        ok = same_targets and abs(eq / sim["equity"][-1] - 1) < 1e-9
        bad += not ok
        print(f"{s:40s} {eq:14,.2f} {sim['equity'][-1]:14,.2f}  {'ok' if ok else 'MISMATCH'}"
              f"{'' if same_targets else ' (targets differ)'}")
    print(f"\n{len(slugs) - bad}/{len(slugs)} replay accounts match the research simulator")
    json.dumps({})


if __name__ == "__main__":
    main()
