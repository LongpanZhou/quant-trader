"""Check that every strategy behaves on the live data exactly as in research.

For each strategy, in its own process:
  1. seam:   weights on the frozen research data (through 2026-10-23) must equal
             the weights computed on the live data, minute for minute, up to
             2026-10-23 -- the live extension changed nothing that came before it
  2. causal: weights computed with live data through a mid date must equal the
             full live run up to that date -- no look-ahead on the new data
  3. month:  a backtest of just the new data (2026-10-26 onward), with the
             same simulator and costs, as a sanity check

    python research/paper/verify_live.py            # all strategies
    python research/paper/verify_live.py ratio-froth
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "verify_live.json"


def check(slug: str) -> dict:
    warnings.filterwarnings("ignore")
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(HERE))
    import compute
    import live_data

    mode = json.loads((HERE / "registry.json").read_text(encoding="utf-8"))[slug]["mode"]
    research_end = compute.RESEARCH_END

    # The frozen run reproduces research, which carried the frozen cross-asset
    # values (ending 2026-09-21) forward to the research end; the live runs below
    # use the bounded forward fill.
    import external
    os.environ[external.ALLOW_STALE_ENV] = "1"
    minute, daily = compute.panels(research_end, need_daily=(mode == "daily"))
    w_res = compute.weights(slug, compute.load(slug, research_end), mode, research_end, minute, daily)
    ts_res = minute[0]
    os.environ.pop(external.ALLOW_STALE_ENV, None)

    live_data.use_live_data()
    live_end = live_data.last_session_end()
    sessions = pd.DatetimeIndex(sorted(set(pd.read_parquet(
        live_data.LIVE / "intraday-hf" / "QQQ-1m.parquet", columns=["ts"])["ts"]
        .dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d"))))
    new_sessions = sessions[sessions > pd.Timestamp(research_end)]
    mid_end = f"{new_sessions[len(new_sessions) // 2]:%Y-%m-%d}"

    out = {"slug": slug, "mode": mode, "live_end": live_end, "mid_end": mid_end}
    # A "cut" run sees only the bars before `cut`, then the rest of that session
    # padded flat at the cut bar's open -- exactly what the runner publishes at
    # that minute (live_data.publish). Its rows before `cut` must equal the full run.
    nxt = new_sessions[len(new_sessions) // 2 + 1]
    load_1m = compute.bt.load_1m

    def run_cut(cut):
        def cut_load(symbol):
            df = load_1m(symbol)
            done = df[df["ts"] < cut]
            price = float(df[df["ts"] == cut]["open"].iloc[0])
            pad = live_data.synthetic_session(
                symbol, cut, price, ["ts", "symbol", "open", "high", "low", "close", "volume"],
                {"open": float, "high": float, "low": float, "close": float, "volume": float})
            pad["ts"] = pad["ts"].dt.tz_convert("America/New_York")
            pad["date"] = pad["ts"].dt.date
            return pd.concat([done, pad[done.columns]], ignore_index=True)

        compute.bt.load_1m = cut_load
        compute.bt._PANEL_CACHE.clear()
        try:
            end = f"{cut:%Y-%m-%d}"
            m, d = compute.panels(end, need_daily=(mode == "daily"))
            w = compute.weights(slug, compute.load(slug, end), mode, end, m, d)
        finally:
            compute.bt.load_1m = load_1m
            compute.bt._PANEL_CACHE.clear()
        keep = m[0] < cut
        return m[0][keep], w[keep]

    cuts = {"open": pd.Timestamp(f"{nxt:%Y-%m-%d} 09:30", tz="America/New_York"),
            "intraday": pd.Timestamp(f"{nxt:%Y-%m-%d} 11:17", tz="America/New_York")}
    cut_runs = {name: run_cut(c) for name, c in cuts.items()}
    m_live, d_live = compute.panels(live_end, need_daily=(mode == "daily"))
    w_live = compute.weights(slug, compute.load(slug, live_end), mode, live_end, m_live, d_live)
    ts_live = m_live[0]

    def max_diff(ts_a, w_a, ts_b, w_b):
        idx = pd.DatetimeIndex(ts_b).get_indexer(ts_a)
        if (idx < 0).any():
            return float("inf"), int((idx < 0).sum()), None
        d = np.abs(w_a - w_b[idx])
        bad = d.max(axis=1) > 1e-9
        return float(d.max()), int(bad.sum()), (str(ts_a[bad][0]) if bad.any() else None)

    # The research panel's own last bar had no next bar (see live_data.publish); skip it.
    out["seam_max_diff"], out["seam_rows_differ"], out["seam_first_diff"] = max_diff(ts_res[:-1], w_res[:-1], ts_live, w_live)
    worst = (0.0, 0, None)
    for name, (ts_c, w_c) in cut_runs.items():
        res = max_diff(ts_c, w_c, ts_live, w_live)
        out[f"causal_{name}"] = {"max_diff": res[0], "rows": res[1], "first": res[2]}
        if res[0] > worst[0]:
            worst = res
    out["causal_max_diff"], out["causal_rows_differ"], out["causal_first_diff"] = worst

    i0 = int(np.searchsorted(ts_live, pd.Timestamp(research_end, tz="America/New_York") + pd.Timedelta(days=1)))
    new_w = w_live[i0:]
    out["new_minutes"] = int(len(new_w))
    out["weight_changes_new"] = int((np.abs(np.diff(new_w, axis=0)).max(axis=1) > 1e-9).sum())
    out["weight_changes_per_day_research"] = float(
        (np.abs(np.diff(w_res, axis=0)).max(axis=1) > 1e-9).sum() / max(1, len(set(ts_res.date))))
    _, o, c = m_live
    r = compute.bt.run(ts_live, o, c, w_live, f"{new_sessions[0]:%Y-%m-%d}", band=0.02, slippage_bps=1.0)
    eq = np.asarray(r["equity"])
    eq = eq[~np.isnan(eq)]
    out["month_return"] = float(eq[-1] / eq[0] - 1)
    out["last_target"] = [round(float(x), 4) for x in w_live[-1]]
    # The frozen cross-asset files end 2026-09-21; research carried those values
    # forward to 2026-10-23, the live files have the real ones. Differences that
    # start after that date are the live data being right, not a seam error.
    seam_ok = out["seam_max_diff"] < 1e-6 or (out["seam_first_diff"] or "") > "2026-09-22"
    out["seam_note"] = None if out["seam_max_diff"] < 1e-6 else (
        "differs only after 2026-09-21 (stale frozen cross-asset data)" if seam_ok else "SEAM ERROR")
    out["ok"] = seam_ok and out["causal_max_diff"] < 1e-6
    return out


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--one":
        print("RESULT " + json.dumps(check(sys.argv[2])))
        return
    sys.path.insert(0, str(HERE))
    import compute
    reg = json.loads((HERE / "registry.json").read_text(encoding="utf-8"))
    slugs = sys.argv[1:] or [s for s in compute.discover() if reg.get(s, {}).get("mode")]
    results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

    def run(slug: str) -> dict:
        p = subprocess.run([sys.executable, __file__, "--one", slug], capture_output=True, text=True,
                           cwd=compute.ROOT)
        for line in p.stdout.splitlines():
            if line.startswith("RESULT "):
                return json.loads(line[7:])
        return {"slug": slug, "ok": False, "error": (p.stderr or p.stdout)[-600:]}

    import pandas as pd  # noqa: F401
    with ThreadPoolExecutor(4) as pool:
        for r in pool.map(run, slugs):
            results[r["slug"]] = r
            if "error" in r:
                print(f"ERROR {r['slug']}: {r['error'][-300:]}", flush=True)
            else:
                print(f"{'ok ' if r['ok'] else 'BAD'} {r['slug']:38s} seam {r['seam_max_diff']:.1e} "
                      f"({r['seam_rows_differ']} rows)  causal {r['causal_max_diff']:.1e} "
                      f"({r['causal_rows_differ']} rows)  new-month {r['month_return']:+7.2%}  "
                      f"changes {r['weight_changes_new']:4d} (research {r['weight_changes_per_day_research']:.1f}/day)",
                      flush=True)
            OUT.write_text(json.dumps(dict(sorted(results.items())), indent=1), encoding="utf-8")
    good = sum(1 for s in slugs if results[s].get("ok"))
    print(f"{good}/{len(slugs)} strategies pass both checks")


if __name__ == "__main__":
    main()
