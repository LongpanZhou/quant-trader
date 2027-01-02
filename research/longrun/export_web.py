"""Write the 1999-2026 long-run results for the website.

    python research/longrun/export_web.py

Reads data/longrun/results/{hybrid,pseudo}/<slug>.json (run.py) and writes:
  web/public/data/compare/long/<slug>.json   the long-run curve, TQQQ benchmark, accuracy check
  web/public/data/compare/long/index.json    one row per strategy (for the catalog)
  research/longrun/RESULTS.md                the same table for the repo

Accuracy grade. The 2016-2026 run on minutes reconstructed from daily bars
(`pseudo`) is compared with the published curve on real minutes. That is the
error the reconstruction causes where both exist; before 2016 only the
reconstruction exists, so the grade says how far to trust the long-run curve:

  close       CAGR within 3 points a year and daily returns correlated >= 0.90
  rough       CAGR within 10 points and correlation >= 0.70
  unreliable  anything worse: the strategy depends on real intraday prices
"""
from __future__ import annotations

import functools
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
from dates import LONG_START  # noqa: E402

RESULTS = ROOT / "data" / "longrun" / "results"
WEB = ROOT / "web" / "public" / "data" / "compare"
OUT = WEB / "long"
TQQQ_DAILY = ROOT / "data" / "longrun" / "hybrid" / "intraday-hf" / "TQQQ-1d-yahoo.parquet"


def stats(dates: list[str], values: list[float]) -> dict:
    v = np.asarray(values, dtype=float)
    days = (pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days
    years = days / 365.25
    with np.errstate(divide="ignore", invalid="ignore"):
        r = v[1:] / v[:-1] - 1
    r = r[np.isfinite(r)]
    sd = r.std() if len(r) else 0.0
    return {"cagr": float((v[-1] / v[0]) ** (1 / years) - 1) if years > 0 and v[0] > 0 else -1.0,
            "dd": float(-(v / np.maximum.accumulate(v) - 1).min()) if v[0] > 0 else 1.0,
            "sharpe": float(r.mean() / sd * np.sqrt(252)) if sd > 0 else 0.0,
            "multiple": float(v[-1] / v[0]) if v[0] > 0 else 0.0}


@functools.cache
def _published() -> tuple[list[str], dict]:
    # all.json, not curves/<slug>.json: those are made by the site build and do not exist in the daily job,
    # where every grade was silently empty.
    base = json.loads((WEB / "all.json").read_text(encoding="utf-8"))
    return base["dates"], {s["id"]: s["values"] for s in base["series"]}


def published(slug: str) -> tuple[list[str], list[float]] | None:
    dates, curves = _published()
    if slug not in curves:
        return None
    pairs = [(d, x) for d, x in zip(dates, curves[slug]) if x is not None]
    return [d for d, _ in pairs], [x for _, x in pairs]


def grade(real: dict, approx: dict, corr: float) -> str:
    gap = abs(approx["cagr"] - real["cagr"])
    if gap <= 0.03 and corr >= 0.90:
        return "close"
    if gap <= 0.10 and corr >= 0.70:
        return "rough"
    return "unreliable"


def write_compare(index: list[dict]) -> None:
    """compare/all-long.min.json: every long-run curve plus TQQQ and QQQ buy & hold on one
    1999-to-now calendar, in the all.min.json format (null before a strategy starts)."""
    # all.json is the committed source; all.min.json is derived from it by
    # web/scripts/split-compare.mjs at build time and is not in git (absent in CI).
    base = json.loads((WEB / "all.json").read_text(encoding="utf-8"))
    meta = {m["id"]: m for m in base["metrics"]}
    looks = {x["id"]: x for x in base["series"]}
    daily = {s: pd.read_parquet(ROOT / "data" / "longrun" / "hybrid" / "intraday-hf" / f"{s}-1d-yahoo.parquet")
             for s in ("QQQ", "TQQQ")}
    cal = [str(d) for d in pd.to_datetime(daily["QQQ"]["date"]).dt.strftime("%Y-%m-%d") if d >= LONG_START]
    pos = {d: i for i, d in enumerate(cal)}
    series, metrics = [], []
    for row in index:
        c = json.loads((OUT / f"{row['slug']}.json").read_text(encoding="utf-8"))
        vals: list = [None] * len(cal)
        for d, v in zip(c["dates"], c["values"]):
            if d in pos:
                vals[pos[d]] = round(float(v), 4)
        look = looks.get(row["slug"], {})
        # The default (2016-10-07+) view uses the run that starts 2016-01-04 on real
        # minutes only (run.py --dataset real), so it never depends on minutes
        # rebuilt from daily bars or on state learned from them before 2016.
        default_vals = None
        real_path = RESULTS / "real" / f"{row['slug']}.json"
        if real_path.exists():
            rc = json.loads(real_path.read_text(encoding="utf-8"))
            if rc.get("ok", True) and rc.get("values"):
                rmap = dict(zip(rc["dates"], rc["values"]))
                default_vals = [None if rmap.get(d) is None else round(float(rmap[d]), 4) for d in cal]
        series.append({"id": row["slug"], "name": look.get("name", row["slug"]), "color": look.get("color", "#9ae6a5"),
                       "values": vals, **({"default_values": default_vals} if default_vals else {})})
        m = dict(meta.get(row["slug"], {"id": row["slug"], "name": look.get("name", row["slug"]), "benchmark": False}))
        m.update({"cagr": row["cagr"], "dd": row["dd"], "sharpe": row["sharpe"], "start": row["start"],
                  "grade": row.get("grade"), "ruin": row.get("ruin")})
        metrics.append(m)
    for sym, sid in (("TQQQ", "tqqq"), ("QQQ", "qqq")):
        d = daily[sym]
        sr = pd.Series(d["adjclose"].to_numpy(), index=pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")).reindex(cal)
        v = sr / sr.iloc[0] * 100
        if sym == "TQQQ":
            # TQQQ did not exist before 2010-02-11. Do not use the synthetic
            # pre-2010 series for the benchmark or the Above TQQQ filter.
            v.loc[: "2010-02-10"] = np.nan
            first = v.first_valid_index()
            v = v / v.loc[first] * 100
        v = v.round(4)
        series.append({**{k: x for k, x in looks[sid].items() if k != "values"},
                       "values": [None if pd.isna(x) else float(x) for x in v]})
        clean = v.dropna()
        st = stats([str(x) for x in clean.index], list(clean.to_numpy()))
        metrics.append({**meta[sid], "cagr": st["cagr"], "dd": st["dd"], "sharpe": st["sharpe"],
                        "start": str(clean.index[0])})
    out = {"generated": f"{date.today()}", "start": cal[0], "end": cal[-1], "window": f"{cal[0][:4]}-{cal[-1][:4]}",
           "dates": cal, "series": series, "metrics": metrics,
           "note": ("Each strategy's own code from 1999 (or a year after its newest data series began) to the "
                    "newest session. Before 2016 the minutes are rebuilt from daily bars. TQQQ exposure "
                    "before 2010-02-11 uses a synthetic 3x daily-reset series built from the Nasdaq-100 "
                    "index; the TQQQ benchmark itself starts at the real fund's 2010-02-11 inception. "
                    "1 bp costs.")}
    (WEB / "all-long.min.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tq = pd.read_parquet(TQQQ_DAILY)
    tq = pd.Series(tq["adjclose"].to_numpy(), index=pd.to_datetime(tq["date"]).dt.strftime("%Y-%m-%d"))
    names = {s["slug"]: s["name"] for s in
             json.loads((ROOT / "web" / "public" / "data" / "catalog" / "strategies.json").read_text(encoding="utf-8"))["strategies"]}
    index, rows = [], []
    last_end = ""
    for path in sorted((RESULTS / "hybrid").glob("*.json")):
        slug = path.stem
        hy = json.loads(path.read_text(encoding="utf-8"))
        last_end = max(last_end, hy.get("end", ""))
        if not hy.get("ok") or "values" not in hy or slug not in names:
            rows.append((slug, None, None, None, hy.get("error", "not on the website")))
            continue
        ps_path = RESULTS / "pseudo" / f"{slug}.json"
        ps = json.loads(ps_path.read_text(encoding="utf-8")) if ps_path.exists() else {}
        pub = published(slug)
        check = None
        if pub and ps.get("values"):
            a = pd.Series(ps["values"], index=ps["dates"])
            b = pd.Series(pub[1], index=pub[0])
            common = a.index.intersection(b.index)
            a, b = a[common], b[common]
            real_s, approx_s = stats(list(common), list(b)), stats(list(common), list(a))
            corr = float(np.corrcoef(a.pct_change().dropna(), b.pct_change().dropna())[0, 1])
            check = {"window": [common[0], common[-1]], "real": real_s, "approx": approx_s,
                     "daily_corr": corr, "grade": grade(real_s, approx_s, corr)}
        dates, values = hy["dates"], hy["values"]
        long = stats(dates, values)
        # A $0 equity cannot recover. Stop the chart at the first zero so the
        # TQQQ benchmark does not float alone after the strategy is ruined.
        ruin = None
        last_positive = max((i for i, v in enumerate(values) if v > 0), default=len(values) - 1)
        if last_positive < len(values) - 1:
            ruin = {"date": dates[last_positive + 1], "last_positive": dates[last_positive]}
            dates = dates[: last_positive + 1]
            values = values[: last_positive + 1]
        bench = tq.reindex(dates).ffill()
        # The TQQQ benchmark starts at the real fund's 2010-02-11 inception.
        # Strategies' own pre-2010 TQQQ exposure uses the NDX synthetic, but the
        # benchmark line does not.
        bench = bench.copy()
        bench.loc[bench.index <= "2010-02-10"] = np.nan
        if bench.notna().any():
            bench = bench / bench.dropna().iloc[0] * 100.0
        payload = {
            "slug": slug, "start": dates[0], "end": dates[-1], "dates": dates, "values": values,
            "tqqq": [None if pd.isna(x) else round(float(x), 6) for x in bench.to_numpy()],
            "metrics": long, "check": check, "ruin": ruin,
            "late_series": hy.get("late_series") or {},
            "inputs": hy.get("inputs", {}),
            "pre2016_invested": hy.get("pre2016_invested"),
        }
        (OUT / f"{slug}.json").write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        index.append({"slug": slug, "start": dates[0], "end": dates[-1], **long,
                      "ruin": ruin,
                      "grade": check["grade"] if check else None,
                      "pre2016_invested": hy.get("pre2016_invested"),
                      "late_series": sorted(hy.get("late_series") or {})})
        rows.append((slug, long, check, dates[0], None))
    write_compare(index)
    (OUT / "index.json").write_text(json.dumps({"generated": f"{date.today()}", "strategies": index}, indent=1),
                                    encoding="utf-8")

    lines = ["# Long-run results, 1999-2026", "",
             f"Each strategy's own code on 1999-03-10..{last_end} data (see `README.md`).",
             "Before 2016 the minutes are reconstructed from daily bars, so these are approximations.",
             "Before 2010-02-11 TQQQ is a synthetic 3x daily-reset series built from the Nasdaq-100",
             "index (not the real fund); it is excluded from the TQQQ benchmark. The accuracy",
             "columns compare a 2016-2026 run on reconstructed minutes with the published",
             "real-minute curve. Generated by `export_web.py`.", "",
             "| strategy | from | CAGR | max DD | Sharpe | 2016-26 real CAGR | on made-up minutes | corr | grade |",
             "|---|---|---|---|---|---|---|---|---|"]
    order = sorted([r for r in rows if r[1]], key=lambda r: -r[1]["cagr"]) + [r for r in rows if not r[1]]
    for slug, long, check, start, err in order:
        if not long:
            lines.append(f"| {slug} | - | - | - | - | - | - | - | failed: {err[:80] if err else ''} |")
            continue
        c = check or {}
        lines.append(
            f"| {slug} | {start} | {long['cagr']:.1%} | {long['dd']:.1%} | {long['sharpe']:.2f} | "
            + (f"{c['real']['cagr']:.1%} | {c['approx']['cagr']:.1%} | {c['daily_corr']:.2f} | {c['grade']} |"
               if c else "- | - | - | no reference |"))
    grades = pd.Series([r[2]["grade"] for r in rows if r[2]]).value_counts().to_dict()
    if not grades and any(r[1] for r in rows):
        raise SystemExit("no strategy could be graded: compare/all.json or the pseudo runs are missing")
    lines += ["", f"Grades: {grades}"]
    (ROOT / "research" / "longrun" / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
