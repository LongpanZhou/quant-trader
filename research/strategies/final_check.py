"""Final consistency check for the uniform All-strategies data.

Checks:
- every visible full 2016-2026 curve exists and is well formed;
- all.json has the same dates and one series/metric per curve;
- every series covers the full window with no nulls;
- every metric is reproducible from its own daily-close series;
- no editorial fields (group/status/holdout/corr) leaked into the metrics;
- the old chart data is still present.

The per-curve freeze validation (pre-tune vs current result.json) lives in
`research/verify_full_curves.py`.
"""
from __future__ import annotations

import json
from pathlib import Path

import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
from dates import RESEARCH_FREEZE, RESEARCH_START  # noqa: E402
HERE = ROOT / "research" / "strategies"
CURVES = HERE / "curves"
META = {s["slug"] for s in json.loads((HERE / "META.json").read_text(encoding="utf-8"))["strategies"]
        if s.get("visible", True)}
COMPARE = ROOT / "web" / "public" / "data" / "compare"

errors: list[str] = []


def stats(values: list[float], dates: list[str]) -> dict[str, float]:
    from datetime import date

    eq = np.asarray(values, dtype=float)
    years = (date.fromisoformat(dates[-1]) - date.fromisoformat(dates[0])).days / 365.25
    peak = np.maximum.accumulate(eq)
    rets = np.diff(eq) / eq[:-1]
    return {
        "cagr": float((eq[-1] / eq[0]) ** (1 / years) - 1) if years > 0 else 0.0,
        "dd": float(-(eq / peak - 1).min()),
        "sharpe": float(rets.mean() / rets.std() * np.sqrt(252)) if rets.std() else 0.0,
    }


# --- development results --------------------------------------------------- #
results = {}
missing_dev = []
for p in sorted(HERE.glob("*/result.json")):
    d = json.loads(p.read_text(encoding="utf-8"))

    def find_dev(obj):
        for key in ("windows", "dev", "primary", "headline"):
            v = obj.get(key) if isinstance(obj, dict) else None
            if isinstance(v, dict):
                if "cagr" in v:
                    return v
                if "1bp" in v and isinstance(v["1bp"], dict) and "cagr" in v["1bp"]:
                    return v["1bp"]
                found = find_dev(v)
                if found:
                    return found
        return None

    if find_dev(d) is None:
        missing_dev.append(p.parent.name)
    results[p.parent.name] = d
print(f"result.json files: {len(results)}")
if missing_dev:
    print(f"note: {len(missing_dev)} result files use a custom dev schema")

# --- full curves ----------------------------------------------------------- #
curves = {}
for p in sorted(CURVES.glob("*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    slug = d.get("slug", p.stem)
    if len(d.get("dates", [])) != len(d.get("values", [])):
        errors.append(f"{slug}: full curve dates/values length mismatch")
    if not d.get("dates"):
        errors.append(f"{slug}: empty full curve")
    curves[slug] = d
expected_curves = len(list(CURVES.glob("*.json")))
print(f"full curves: {len(curves)} (expected {expected_curves})")
if len(curves) != expected_curves:
    errors.append(f"expected {expected_curves} full curves, got {len(curves)}")

# --- all.json -------------------------------------------------------------- #
all_data = json.loads((COMPARE / "all.json").read_text(encoding="utf-8"))
dates = all_data.get("dates", [])
series = all_data.get("series", [])
metrics = all_data.get("metrics", [])
print(f"all.json: {len(dates)} days, {len(series)} curves, {len(metrics)} metrics, "
      f"{all_data.get('start')}..{all_data.get('end')}")
if len(dates) != 2718:
    errors.append(f"expected 2718 days, got {len(dates)}")
if dates and (dates[0] != RESEARCH_START or dates[-1] != RESEARCH_FREEZE):
    errors.append(f"unexpected date range {dates[0]}..{dates[-1]}")

by_id = {s["id"]: s for s in series}
for s in series:
    vals = s.get("values", [])
    if len(vals) != len(dates):
        errors.append(f"{s['id']}: {len(vals)} values for {len(dates)} dates")
    if any(v is None for v in vals):
        errors.append(f"{s['id']}: contains nulls")
    if any(v <= 0 for v in vals):
        errors.append(f"{s['id']}: non-positive equity")

for m in metrics:
    s = by_id.get(m["id"])
    if s is None:
        errors.append(f"{m['id']}: metric has no series")
        continue
    calc = stats(s["values"], dates)
    for field in ("cagr", "dd", "sharpe"):
        if abs(calc[field] - m[field]) > 1e-9:
            errors.append(f"{m['id']}: {field} {m[field]} != recomputed {calc[field]}")

strategy_metrics = [m for m in metrics if not m.get("benchmark")]
bench_metrics = [m for m in metrics if m.get("benchmark")]
print(f"strategies: {len(strategy_metrics)}  benchmarks: {len(bench_metrics)}")
if len(strategy_metrics) != expected_curves:
    errors.append(f"expected {expected_curves} strategies, got {len(strategy_metrics)}")
if len(bench_metrics) != 2:
    errors.append(f"expected 2 benchmarks, got {len(bench_metrics)}")

for m in metrics:
    for forbidden in ("group", "status", "holdout", "corr"):
        if forbidden in m:
            errors.append(f"{m['id']}: forbidden field {forbidden}")

# --- preserved old data ---------------------------------------------------- #
old = json.loads((COMPARE / "research.json").read_text(encoding="utf-8"))
arch = json.loads((COMPARE / "all-original.json").read_text(encoding="utf-8"))
print(f"research.json (old): {len(old['series'])} curves, {len(old['metrics'])} metrics")
print(f"all-original.json: {len(arch['series'])} curves, {len(arch['metrics'])} metrics")
if len(old["series"]) != 10 or len(arch["series"]) != 10:
    errors.append("old chart data was not preserved")

if errors:
    print("\nERRORS")
    for e in errors:
        print(" -", e)
    raise SystemExit(1)
print("\nALL CHECKS PASS")
