"""Earliest data date and earliest runnable date for every long-run strategy.

`data_from` is the latest first date among every series the strategy reads.
`run_from` is the date `run.py` actually starts, which is `data_from` plus the
warm-up the unchanged strategy code needs (usually one year, because rolling
signals are not defined before that).

    python research/longrun/earliest.py

Writes data/longrun/earliest.json and research/longrun/EARLIEST.md, and adds
`data_from` / `run_from` to web/public/data/compare/long/index.json for the
website.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "data" / "longrun" / "results" / "hybrid"
OUT = ROOT / "data" / "longrun" / "earliest.json"
MD = ROOT / "research" / "longrun" / "EARLIEST.md"
WEB_INDEX = ROOT / "web" / "public" / "data" / "compare" / "long" / "index.json"
ALL_LONG = ROOT / "web" / "public" / "data" / "compare" / "all-long.min.json"


def main() -> None:
    cal = pd.to_datetime(pd.read_parquet(
        ROOT / "data" / "longrun" / "hybrid" / "intraday-hf" / "QQQ-1d-yahoo.parquet",
        columns=["date"])["date"])
    rows = []
    for path in sorted(RESULTS.glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        if not d.get("ok"):
            continue
        inputs = d.get("inputs", {})
        data_from = max(inputs.values()) if inputs else d["start"]
        warm_days = int(((cal >= pd.Timestamp(data_from)) & (cal < pd.Timestamp(d["start"]))).sum())
        rows.append({
            "slug": d["slug"],
            "name": d["slug"],
            "data_from": data_from,
            "run_from": d["start"],
            "warmup_sessions": warm_days,
            "late_series": d.get("late_series") or {},
            "inputs": inputs,
        })
    rows.sort(key=lambda r: (r["data_from"], r["run_from"], r["slug"]))
    OUT.write_text(json.dumps({"generated": str(date.today()), "strategies": rows}, indent=1),
                   encoding="utf-8")

    lines = [
        "# Earliest data and run dates", "",
        "`data_from` is the first date on which every series the strategy reads exists.",
        "`run_from` is the date the unchanged strategy code can start: data_from plus its",
        "rolling-signal warm-up. A later run_from is a warm-up or a data limit, not missing data.",
        "", "| strategy | data_from | run_from | warm-up sessions | series that start late |",
        "|---|---|---|---:|---|",
    ]
    for r in rows:
        late = ", ".join(f"{k} {v}" for k, v in r["late_series"].items()) or "-"
        lines.append(f"| {r['slug']} | {r['data_from']} | {r['run_from']} | "
                     f"{r['warmup_sessions']} | {late} |")
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if WEB_INDEX.exists():
        web = json.loads(WEB_INDEX.read_text(encoding="utf-8"))
        by_slug = {r["slug"]: r for r in rows}
        for item in web.get("strategies", []):
            e = by_slug.get(item["slug"])
            if e:
                item["data_from"] = e["data_from"]
                item["run_from"] = e["run_from"]
        WEB_INDEX.write_text(json.dumps(web, indent=1), encoding="utf-8")

    if ALL_LONG.exists():
        data = json.loads(ALL_LONG.read_text(encoding="utf-8"))
        by_slug = {r["slug"]: r for r in rows}
        for item in data.get("metrics", []):
            e = by_slug.get(item["id"])
            if e:
                item["data_from"] = e["data_from"]
                item["run_from"] = e["run_from"]
        ALL_LONG.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")

    print(f"wrote {OUT} and {MD} ({len(rows)} strategies)")
    late = [r for r in rows if r["data_from"] != r["run_from"]]
    print(f"{len(rows) - len(late)} start on their first data date; {len(late)} need warm-up/later data")
    for r in late:
        print(f"  {r['slug']:38s} data {r['data_from']}  run {r['run_from']}  "
              f"({r['warmup_sessions']} sessions)")


if __name__ == "__main__":
    main()
