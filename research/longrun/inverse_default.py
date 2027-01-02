"""Inversion test on the site's default window: dates.DEFAULT_START (2016-10-07)
to the last session in the published long-run curves (compare/all-long.min.json).

Original curves are data/longrun/results/hybrid/<slug>.json (each strategy's
long run). Inverse curves are data/longrun/inverse/hybrid/<slug>.json (the
long-only signal complement run by research/longrun/inverse_check.py). Both
are sliced to the default window.

Opening-drive is the exception: its 1999 long run is wiped out before 2016, so
it uses the published 2016-2026 curve (the all-long `default_values` series)
and is not inverted.

    python research/longrun/inverse_default.py

Writes web/public/data/inverse/results.json.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
from dates import DEFAULT_START  # noqa: E402

RESULTS = ROOT / "data" / "longrun" / "results" / "hybrid"
INVERSE = ROOT / "data" / "longrun" / "inverse" / "hybrid"
ALL_LONG = ROOT / "web" / "public" / "data" / "compare" / "all-long.min.json"
OUT = ROOT / "web" / "public" / "data" / "inverse" / "results.json"
START = DEFAULT_START
END = ""  # set in main(): the last date of all-long.min.json, i.e. the newest session


def stats(dates: list[str], values: list[float]) -> dict:
    v = np.asarray(values, dtype=float)
    days = (pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days
    years = days / 365.25
    with np.errstate(divide="ignore", invalid="ignore"):
        r = v[1:] / v[:-1] - 1
    r = r[np.isfinite(r)]
    sd = r.std() if len(r) else 0.0
    return {
        "cagr": float((v[-1] / v[0]) ** (1 / years) - 1) if years > 0 and v[0] > 0 else -1.0,
        "dd": float(-(v / np.maximum.accumulate(v) - 1).min()) if v[0] > 0 else 1.0,
        "sharpe": float(r.mean() / sd * np.sqrt(252)) if sd > 0 else 0.0,
        "multiple": float(v[-1] / v[0]) if v[0] > 0 else 0.0,
    }


def slice_pairs(pairs: list[tuple[str, float]]) -> tuple[list[str], list[float]]:
    picked = [(d, float(v)) for d, v in pairs if START <= d <= END and v is not None and float(v) > 0]
    return [d for d, _ in picked], [v for _, v in picked]


def main() -> None:
    global END
    all_long = json.loads(ALL_LONG.read_text(encoding="utf-8"))
    dates = all_long["dates"]
    END = dates[-1]
    series = {c["id"]: c for c in all_long["series"]}
    meta = {m["id"]: m for m in all_long["metrics"]}
    tqqq_pairs = [
        (d, v) for d, v in zip(dates, series["tqqq"]["values"]) if v is not None
    ]
    qqq_pairs = [
        (d, v) for d, v in zip(dates, series["qqq"]["values"]) if v is not None
    ]

    rows = []
    for path in sorted(RESULTS.glob("*.json")):
        slug = path.stem
        if slug in ("family-close-location", "overnight-crash-filter", "intraday-momentum", "letf-rebalance-flow") or slug not in meta:
            continue
        original = json.loads(path.read_text(encoding="utf-8"))
        if not original.get("ok") or "values" not in original:
            continue
        if slug == "family-intraday-microstructure-day":
            # The 1999 long run is wiped out before 2016. Use the published
            # 2016-2026 curve, which is what the default window shows.
            row = series.get(slug, {})
            pairs = list(zip(dates, row.get("default_values") or row.get("values") or []))
            inv = None
        else:
            pairs = list(zip(original["dates"], original["values"]))
            inv = None
            inv_path = INVERSE / f"{slug}.json"
            if inv_path.exists():
                d = json.loads(inv_path.read_text(encoding="utf-8"))
                if d.get("values"):
                    inv = list(zip(d["dates"], d["values"]))

        od, ov = slice_pairs(pairs)
        if len(od) < 2:
            continue
        idates, ivalues = ([], [])
        if inv:
            idates, ivalues = slice_pairs(inv)
        # Benchmark over the same dates as the original curve.
        tq = slice_pairs([(d, v) for d, v in tqqq_pairs if od[0] <= d <= od[-1]])
        qq = slice_pairs([(d, v) for d, v in qqq_pairs if od[0] <= d <= od[-1]])
        tq_stats = stats(*tq) if len(tq[0]) >= 2 else None
        qq_stats = stats(*qq) if len(qq[0]) >= 2 else None
        o = stats(od, ov)
        i = stats(idates, ivalues) if len(idates) >= 2 else None
        m = meta[slug]
        row = {
            "slug": slug,
            "name": m.get("name", slug),
            "family": m.get("family", "other"),
            "start": od[0],
            "end": od[-1],
            "original": o,
            "inverse": i,
            "tqqq": tq_stats,
            "qqq": qq_stats,
            "below_tqqq": bool(tq_stats and o["cagr"] < tq_stats["cagr"]),
            "below_qqq": bool(qq_stats and o["cagr"] < qq_stats["cagr"]),
            "improved": bool(i and i["cagr"] > o["cagr"]),
            "inverse_above_tqqq": bool(i and tq_stats and i["cagr"] > tq_stats["cagr"]),
            "inverse_above_qqq": bool(i and qq_stats and i["cagr"] > qq_stats["cagr"]),
            "artifact": bool(i and (i["multiple"] > 100 or o["multiple"] < 0.01)),
        }
        rows.append(row)

    # Benchmark metrics over the common default window.
    tq_all = stats(*slice_pairs(tqqq_pairs))
    qq_all = stats(*slice_pairs(qqq_pairs))
    below = [r for r in rows if r["below_tqqq"]]
    above = [r for r in rows if not r["below_tqqq"]]
    below_qqq = [r for r in rows if r["below_qqq"]]
    inv_tq = [r for r in rows if r["inverse_above_tqqq"]]
    inv_qq = [r for r in rows if r["inverse_above_qqq"]]
    improved = [r for r in rows if r["improved"]]
    credible = [r for r in inv_tq if not r["artifact"] and r["inverse"] and r["inverse"]["dd"] < 0.90]

    payload = {
        "generated": str(date.today()),
        "window": f"{START}..{END}",
        "benchmark": {"tqqq": tq_all, "qqq": qq_all},
        "summary": {
            "tested": len(rows),
            "below_tqqq": len(below),
            "below_qqq": len(below_qqq),
            "inverse_above_tqqq": len(inv_tq),
            "inverse_above_qqq": len(inv_qq),
            "improved": len(improved),
            "credible": len(credible),
        },
        "below_tqqq": sorted(below, key=lambda r: r["original"]["cagr"], reverse=True),
        "above_tqqq": sorted(above, key=lambda r: r["original"]["cagr"], reverse=True),
        "inverse_winners": sorted(inv_tq, key=lambda r: r["inverse"]["cagr"], reverse=True),
        "improved": sorted(improved, key=lambda r: r["inverse"]["cagr"], reverse=True),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(f"wrote {OUT}")
    print("window", payload["window"], "tested", len(rows))
    print("TQQQ", {k: round(v * 100, 2) for k, v in tq_all.items()})
    print("QQQ ", {k: round(v * 100, 2) for k, v in qq_all.items()})
    print("below TQQQ", len(below), "below QQQ", len(below_qqq))
    print("inverse above TQQQ", len(inv_tq), "above QQQ", len(inv_qq), "improved", len(improved), "credible", len(credible))
    for r in inv_tq[:10]:
        i = r["inverse"]
        print(f"  {r['slug']:38s} orig {r['original']['cagr']:7.2%}  inv {i['cagr']:7.2%}  "
              f"DD {i['dd']:6.2%}  sharpe {i['sharpe']:5.2f}  artifact={r['artifact']}")


if __name__ == "__main__":
    main()
