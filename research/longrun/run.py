"""Run every strategy over 1999-2026 on the long-run data (see build_data.py).

    python research/longrun/run.py                   # all strategies, both datasets
    python research/longrun/run.py ratio-froth       # one or more
    python research/longrun/run.py --dataset pseudo  # only the accuracy check

Each strategy runs its own build_weights, unchanged, the way the paper trader
and the published curves do (research/paper/compute.py), with:

  hybrid  data from 1999-03-10; its hard-coded 2016-01-04 start moved to 1999-03-10.
          A strategy that needs a series that started later (HYG in 2007, MTUM in
          2013, ...) starts one year after its latest series begins, the same
          one-year warm-up the research used before 2016.
  real    2016-01-04 .. the newest session on real minutes only (data/live/): the
          research setup extended. The site's 2016-10-07+ view uses this curve, so it
          never depends on minutes rebuilt from daily bars.
  pseudo  the research window 2016-01-04..2026-10-23 (dates.RESEARCH_FREEZE) exactly
          as published, but on minutes reconstructed from daily bars. Compared with the published
          curve, this shows how much the reconstruction changes the strategy.

Same simulator and costs as research (bt.run: 2% band, 1 bp slippage).
Results: data/longrun/results/<dataset>/<slug>.json, summary in data/longrun/results/summary.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import traceback
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data" / "longrun"
RESULTS = OUT / "results"
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "research" / "strategies"))
from dates import LONG_START, RESEARCH_FREEZE, RESEARCH_START  # noqa: E402

PSEUDO_END = RESEARCH_FREEZE  # the accuracy check uses the published window


def hybrid_end() -> str:
    """Last session in the long-run data: 'now' (the paper trader's live data, see build_data.py)."""
    import pandas as pd
    d = pd.read_parquet(OUT / "hybrid" / "intraday-hf" / "QQQ-1d-yahoo.parquet", columns=["date"])["date"]
    return str(pd.to_datetime(d).max().date())
# Dates a strategy derives from the 2016 start: ml-classifier trains for a year
# and refits monthly from 2017-01. In the long run that year is 1999-2000.
LONG_SOURCE_PATCHES = {
    "ml-classifier": [('"2017-01-01"', '"2000-03-01"'), ('"2017-01-03"', '"2000-03-10"')],
}


def use_dataset(dataset: str, reads: list) -> None:
    """Point every research read of data/... at data/longrun/<dataset>/... where it exists."""
    import pandas as pd
    import bt

    base = OUT / dataset
    bt.DATA_DIR = base / "intraday-hf"
    bt.CACHE_DIR = OUT / "cache" / dataset
    data = (ROOT / "data").resolve()
    original = pd.read_parquet

    def read_parquet(path, *args, **kwargs):
        p = Path(path)
        try:
            rel = p.resolve().relative_to(data)
        except (ValueError, OSError):
            rel = None
        if rel is not None and rel.parts and rel.parts[0] in ("intraday-hf", "external", "round3"):
            alt = base / rel
            if alt.exists():
                p = alt
        try:
            reads.append(str(p.resolve().relative_to(OUT.resolve())))
        except ValueError:
            reads.append(str(p))
        return original(p, *args, **kwargs)

    pd.read_parquet = read_parquet
    sys.path.insert(0, str(HERE))
    import build_data
    days = [d for d in original(bt.DATA_DIR / "QQQ-1d-yahoo.parquet")["date"]]
    bt.HALF_DAYS |= build_data.half_days(days)


def first_dates(reads: list, dataset: str) -> dict:
    """First date of every long-run series the strategy read."""
    import pandas as pd
    out = {}
    for r in sorted(set(reads)):
        p = OUT / r
        if not p.exists() or not r.startswith(dataset) or "-1m" in r:
            continue
        d = pd.read_parquet(p, columns=["date"])["date"]
        out[r.split("\\")[-1].split("/")[-1]] = str(pd.to_datetime(d).min().date())
    return out


READS: list = []


def load_long(slug: str, start: str, warm: str, end: str):
    """Import a strategy for a long run: its 2016-01-04 start (and 2015 warm-up) moved
    to `start` / `warm`, its RESEARCH_FREEZE end moved to `end` (as the paper trader does
    live), in the strategy file and the shared helpers. Call use_dataset() first."""
    import pandas as pd
    sys.path.insert(0, str(ROOT / "research" / "paper"))
    import compute
    compute.START = start
    for name in ("cross_asset", "ext_harness", "ext_alt", "ext_sector", "ext_style", "external", "minute_marks"):
        try:
            __import__(name)
        except Exception:  # noqa: BLE001 - a helper only some strategies use
            pass
    for name, m in list(sys.modules.items()):  # shared helpers keep the start in constants
        file = getattr(m, "__file__", None) or ""
        # Never this runner, the paper package or research/dates.py: they hold RESEARCH_START itself.
        if (not file.startswith(str(ROOT / "research")) or file.startswith(str(HERE))
                or file.startswith(str(ROOT / "research" / "paper"))
                or file == str(ROOT / "research" / "dates.py")):
            continue
        for attr, value in list(vars(m).items()):
            if isinstance(value, str) and value == RESEARCH_START:
                setattr(m, attr, start)
            elif isinstance(value, pd.Timestamp) and value == pd.Timestamp("2015-01-02"):
                setattr(m, attr, pd.Timestamp(warm))
    path = compute.STRATEGIES / slug / "strategy.py"
    source = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    for q in ('"', "'"):
        source = source.replace(f"{q}{RESEARCH_START}{q}", f"{q}{start}{q}")
        source = source.replace(f"{q}2015-01-02{q}", f"{q}{warm}{q}")
    if compute.ADAPTERS.get(slug, {}).get("shift_dates"):  # as compute.load does
        e = pd.Timestamp(end)
        for q in ('"', "'"):
            source = source.replace(f"{q}2023-12-29{q}", f"{q}{e:%Y-%m-%d}{q}")
            source = source.replace(f"{q}2023-12-30{q}", f"{q}{e + pd.Timedelta(days=1):%Y-%m-%d}{q}")
            source = source.replace(f"{q}2023-12-01{q}", f"{q}{e:%Y-%m}-01{q}")
    if pd.Timestamp(end) > pd.Timestamp(compute.RESEARCH_END):
        source = compute._live_source(slug, source, end)  # end dates and calendars, as live
        compute._move_shared_end(end)
    for old, new in LONG_SOURCE_PATCHES.get(slug, []):
        if old not in source:
            raise RuntimeError(f"{slug}: long-run patch no longer applies ({old})")
        source = source.replace(old, new)
    modname = "paper_" + slug.replace("-", "_")
    sys.path.insert(0, str(path.parent))
    mod = type(sys)(modname)
    mod.__file__ = str(path)
    sys.modules[modname] = mod
    exec(compile(source, str(path), "exec"), mod.__dict__)
    left = [a for a, v in vars(mod).items() if isinstance(v, str) and v == RESEARCH_START]
    if left:
        raise RuntimeError(f"start constants not moved: {left}")
    if pd.Timestamp(end) > pd.Timestamp(compute.RESEARCH_END):
        compute._move_shared_end(end)
    return mod


def run_one(slug: str, dataset: str, start: str | None, warm: str | None) -> dict:
    warnings.filterwarnings("ignore")
    import numpy as np
    import pandas as pd

    sys.path.insert(0, str(ROOT / "research" / "paper"))
    reads = READS
    if dataset == "real":
        # The research setup on real data only: minutes from 2016-01-04 (data/live/,
        # the frozen files extended to the newest session), nothing rebuilt.
        sys.path.insert(0, str(ROOT / "research" / "paper"))
        import live_data
        live_data.use_live_data()
    else:
        use_dataset(dataset, reads)
    import compute

    mode = json.loads((ROOT / "research" / "paper" / "registry.json").read_text(encoding="utf-8"))[slug]["mode"]
    t0 = time.time()
    if dataset == "hybrid":
        start = start or LONG_START
        warm = warm or start
        end = hybrid_end()
        mod = load_long(slug, start, warm, end)
    elif dataset == "real":
        start, end = RESEARCH_START, hybrid_end()
        mod = compute.load(slug, end)
    else:
        start, end = RESEARCH_START, PSEUDO_END
        mod = compute.load(slug, end)
    minute, daily = compute.panels(end, need_daily=(mode == "daily"))
    w = compute.weights(slug, mod, mode, end, minute, daily)
    ts, o, c = minute
    r = compute.bt.run(ts, o, c, w, start, band=0.02, slippage_bps=1.0)
    s = pd.Series(r["equity"], index=pd.DatetimeIndex(r["ts"]))
    curve = s.groupby(s.index.date).last()
    curve = curve / curve.iloc[0] * 100.0
    i0 = int(np.searchsorted(ts, pd.Timestamp(start, tz="America/New_York")))
    i16 = int(np.searchsorted(ts, pd.Timestamp(RESEARCH_START, tz="America/New_York")))
    held = w[i0:]
    pre = w[i0:i16]  # before real minutes: how invested the strategy was
    pre_invested = float((pre[:, :2].sum(axis=1) > 1e-9).mean()) if len(pre) else None
    return {"slug": slug, "dataset": dataset, "mode": mode, "start": str(curve.index[0]), "warm": warm,
            "end": str(curve.index[-1]), "seconds": round(time.time() - t0, 1),
            "inputs": first_dates(reads, dataset) if dataset != "real" else {},
            "avg_weights": [round(float(x), 4) for x in held.mean(axis=0)],
            "pre2016_invested": pre_invested,
            "dates": [str(d) for d in curve.index], "values": [round(float(v), 6) for v in curve.to_numpy()]}


def child(slug: str, dataset: str, start: str | None, warm: str | None) -> None:
    try:
        print("RESULT " + json.dumps(run_one(slug, dataset, start, warm)))
    except Exception as exc:  # noqa: BLE001
        try:
            inputs = first_dates(READS, dataset)
        except Exception:  # noqa: BLE001
            inputs = {}
        print("FAILED " + json.dumps({"slug": slug, "error": f"{type(exc).__name__}: {exc}"[:500],
                                      "trace": traceback.format_exc()[-1500:], "inputs": inputs}))


def spawn(slug: str, dataset: str, start=None, warm=None) -> dict:
    args = [sys.executable, __file__, "--one", slug, dataset, start or "", warm or ""]
    p = subprocess.run(args, capture_output=True, text=True, cwd=ROOT)
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
        if line.startswith("FAILED "):
            return {**json.loads(line[7:]), "ok": False}
    return {"slug": slug, "ok": False, "error": (p.stderr or p.stdout)[-800:]}


def run_strategy(slug: str, datasets: list[str]) -> list[dict]:
    import pandas as pd
    out = []
    for dataset in datasets:
        t0 = time.time()
        r = spawn(slug, dataset)
        if dataset == "hybrid" and not r.get("ok", True) and not r.get("inputs", {}).keys() - {
                "QQQ-1d-yahoo.parquet", "TQQQ-1d-yahoo.parquet", "BIL-1d-yahoo.parquet"}:
            # Some strategies read a year of daily closes before their first session
            # (research had 2015 for that): keep 1999 as that warm-up year.
            first_error = r.get("error")
            r = spawn(slug, dataset, "2000-03-10", LONG_START)
            r["first_try"] = first_error
        if dataset == "hybrid":
            # A series that begins after the start would be filled backwards (or fail):
            # start one year after the latest series begins instead.
            start = r.get("start", LONG_START)
            late = {k: v for k, v in r.get("inputs", {}).items()
                    if (pd.Timestamp(v) - pd.Timestamp(start)).days > 7}
            if late:
                warm = max(late.values())
                cal = pd.to_datetime(pd.read_parquet(OUT / "hybrid" / "intraday-hf" / "QQQ-1d-yahoo.parquet",
                                                     columns=["date"])["date"])
                warm_day = cal[cal >= pd.Timestamp(warm)].iloc[0]
                start_day = cal[cal >= warm_day + pd.Timedelta(days=365)].iloc[0]
                r2 = spawn(slug, dataset, f"{start_day:%Y-%m-%d}", f"{warm_day:%Y-%m-%d}")
                r2["first_try"] = r.get("error")
                r2["late_series"] = late
                r = r2
        r.setdefault("ok", True)
        r["wall_seconds"] = round(time.time() - t0, 1)
        folder = RESULTS / dataset
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{slug}.json").write_text(json.dumps(r), encoding="utf-8")
        out.append(r)
    return out


def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--one":
        child(sys.argv[2], sys.argv[3], sys.argv[4] or None, sys.argv[5] or None)
        return
    args = sys.argv[1:]
    datasets = ["hybrid", "pseudo", "real"]
    if "--dataset" in args:
        i = args.index("--dataset")
        datasets = [args[i + 1]]
        args = args[:i] + args[i + 2:]
    workers = 3
    if "--workers" in args:
        i = args.index("--workers")
        workers = int(args[i + 1])
        args = args[:i] + args[i + 2:]
    sys.path.insert(0, str(ROOT / "research" / "paper"))
    import compute
    reg = json.loads((ROOT / "research" / "paper" / "registry.json").read_text(encoding="utf-8"))
    slugs = args or [s for s in compute.discover() if reg.get(s, {}).get("mode")]
    with ThreadPoolExecutor(workers) as pool:
        for rows in pool.map(lambda s: run_strategy(s, datasets), slugs):
            for r in rows:
                if r.get("ok") and "values" in r:
                    v = r["values"]
                    print(f"ok  {r['slug']:38s} {r['dataset']:6s} {r['start']}..{r['end']} x{v[-1] / v[0]:10.2f} "
                          f"{r['wall_seconds']:6.0f}s" + (f"  late series {r['late_series']}" if r.get("late_series") else ""),
                          flush=True)
                else:
                    print(f"ERR {r['slug']:38s} {r.get('dataset', '')} {r.get('error', '')[:300]}", flush=True)


if __name__ == "__main__":
    main()
