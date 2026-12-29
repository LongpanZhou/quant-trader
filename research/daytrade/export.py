"""Publish day-trade results to the website: web/public/data/daytrade/.

    python research/daytrade/export.py

index.json      one row per strategy, benchmarks, data quality and the method constants
<slug>.json     everything on a strategy page: result.json + report.md + strategy.py
"""
from __future__ import annotations

import json

import registry
from engine import COSTS, DEV, FULL, HEADLINE_COST, HOLDOUT

ROOT = registry.HERE.parents[1]
OUT = ROOT / "web" / "public" / "data" / "daytrade"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, qqq = [], None
    trials = 0
    for slug in registry.slugs():
        folder = registry.STRATEGIES / slug
        r = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        report = folder / "report.md"
        r["report"] = report.read_text(encoding="utf-8") if report.exists() else ""
        r["code"] = (folder / "strategy.py").read_text(encoding="utf-8")
        (OUT / f"{slug}.json").write_text(json.dumps(r, separators=(",", ":")), encoding="utf-8")
        trials += r["variants_tried"]
        qqq = r["benchmarks"]
        step = max(1, len(r["curve"]["dates"]) // 120)
        rows.append({"slug": slug, **{k: r["meta"][k] for k in ("name", "tagline", "family")}, "verdict": r["verdict"],
                     "periods": {p: x["costs"] for p, x in r["periods"].items()}, "tests": r["tests"],
                     "spark": r["curve"]["equity"][::step]})
    main_period = "full" if all("full" in r["periods"] for r in rows) else "dev"
    rows.sort(key=lambda r: -r["periods"][main_period][f"{HEADLINE_COST:g}"]["sharpe"])
    q = json.loads((registry.HERE / "data_quality.json").read_text())
    quality = {k: q[k] for k in ("first", "last", "sessions", "symbols_with_prices", "member_day_coverage",
                                 "coverage_by_year", "missing_member_days")}
    index = {"costs": list(COSTS), "headline_cost_bps": HEADLINE_COST, "dev": DEV, "holdout": HOLDOUT, "full": FULL,
             "main_period": main_period, "variants_tried": trials, "benchmarks": qqq, "data": quality, "strategies": rows}
    (OUT / "index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    for old in OUT.glob("*.json"):
        if old.stem not in {"index", *registry.slugs()}:
            old.unlink()
    print(f"wrote {len(rows)} strategies to {OUT.relative_to(ROOT)}, {trials} variants tried")


if __name__ == "__main__":
    main()
