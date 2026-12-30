"""Publish day-trade results to the website: web/public/data/daytrade/.

    python research/daytrade/export.py

index.json      one row per strategy, benchmarks, data quality and the method constants
<slug>.json     everything on a strategy page: result.json + report.md + strategy.py
"""
from __future__ import annotations

import json

import multi
import round5
import registry
from engine import COSTS, DEV, FULL, HEADLINE_COST, HOLDOUT, buy_hold, load_panel

ROOT = registry.HERE.parents[1]
OUT = ROOT / "web" / "public" / "data" / "daytrade"


def sample(x: list) -> list:
    """About 120 evenly spaced points, always ending on the last one."""
    step = max(1, len(x) // 120)
    return x[(len(x) - 1) % step :: step]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    # Paused strategies are not published, but their variants were tried and they carry the same benchmarks.
    trials = registry.trials()
    base = json.loads((registry.STRATEGIES / (registry.slugs() or registry.all_slugs())[0] / "result.json").read_text(encoding="utf-8"))
    qqq, dates = base["benchmarks"], base["curve"]["dates"]
    panel = load_panel(FULL[1])
    curves = {dates[-1]: [round(float(x), 5) for x in buy_hold(panel, "QQQ", dates[0], dates[-1])["equity"]]}
    for slug in registry.slugs():
        folder = registry.STRATEGIES / slug
        r = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        report = folder / "report.md"
        dates = r["curve"]["dates"]
        if dates[-1] not in curves:
            curves[dates[-1]] = [round(float(x), 5) for x in buy_hold(panel, "QQQ", dates[0], dates[-1])["equity"]]
        r["curve"]["qqq"] = curves[dates[-1]]
        r["report"] = report.read_text(encoding="utf-8") if report.exists() else ""
        r["code"] = (folder / "strategy.py").read_text(encoding="utf-8")
        (OUT / f"{slug}.json").write_text(json.dumps(r, separators=(",", ":")), encoding="utf-8")
        rows.append({"slug": slug, **{k: r["meta"][k] for k in ("name", "tagline", "family")}, "verdict": r["verdict"], "beats_qqq": r["beats_qqq"],
                     "periods": {p: x["costs"] for p, x in r["periods"].items()}, "tests": r["tests"],
                     "spark": sample(r["curve"]["equity"])})
    if len(curves) != 1:
        raise SystemExit(f"strategies cover different periods (ends {sorted(curves)}): rerun evaluate.py on all of them")
    main_period = "full" if all("full" in r["periods"] for r in rows) else "dev"
    rows.sort(key=lambda r: -r["periods"][main_period][f"{HEADLINE_COST:g}"]["sharpe"])
    q = json.loads((registry.HERE / "data_quality.json").read_text())
    quality = {k: q[k] for k in ("first", "last", "sessions", "symbols_with_prices", "member_day_coverage",
                                 "coverage_by_year", "missing_member_days")}
    index = {"costs": list(COSTS), "headline_cost_bps": HEADLINE_COST, "dev": DEV, "holdout": HOLDOUT, "full": FULL,
             "main_period": main_period, "variants_tried": trials, "benchmarks": qqq, "data": quality, "strategies": rows,
             "overlay": multi.main(), "switch": round5.site(), "spark_dates": sample(dates), "spark_qqq": sample(curves[dates[-1]])}
    (OUT / "index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    for old in OUT.glob("*.json"):
        if old.stem not in {"index", *registry.slugs()}:
            old.unlink()
    print(f"wrote {len(rows)} strategies to {OUT.relative_to(ROOT)}, {trials} variants tried")


if __name__ == "__main__":
    main()
