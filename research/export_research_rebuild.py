"""Build the uniform Research-library cards from the All-strategies data."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "research" / "strategies"
NEW = HERE
ALL = ROOT / "web" / "public" / "data" / "compare" / "all.json"
OUT = ROOT / "web" / "public" / "data" / "research" / "rebuild.json"
META = {s["slug"]: s for s in json.loads((NEW / "META.json").read_text(encoding="utf-8"))["strategies"]}

SCREEN = json.loads((NEW / "SCREEN.json").read_text(encoding="utf-8"))["strategies"]


def main():
    all_data = json.loads(ALL.read_text())
    rows = []
    for m in all_data["metrics"]:
        if m.get("benchmark"):
            continue
        slug = m["id"]
        if slug in META:
            tagline = META[slug]["tagline"]
            summary = META[slug]["summary"]
        elif slug == "ratio-froth":
            tagline = (
                "Holds TQQQ while QQQ is above its 165-day average, plain QQQ when the "
                "TQQQ/QQQ ratio is stretched, and T-bills below the average."
            )
            summary = (
                "TQQQ while QQQ closed above its 165-day average, T-bills otherwise. When the "
                "TQQQ/QQQ price ratio is more than 0.18 (in logs) above its 200-day average, QQQ "
                "replaces TQQQ. If QQQ opens the day below 1.01 times its 20-day average, a 4% fall "
                "of TQQQ from its open moves everything to T-bills until the next day."
            )
        else:
            d = json.loads((HERE / slug / "result.json").read_text())
            tagline = d.get("idea", "")
            summary = d.get("hypothesis", "")
        rows.append({
            "slug": slug,
            "name": m["name"],
            "tagline": tagline,
            "summary": summary,
            "cagr": m["cagr"],
            "dd": m["dd"],
            "sharpe": m["sharpe"],
            "archived": SCREEN.get(slug, {}).get("archived", False),
        })
    rows.sort(key=lambda r: -r["cagr"])
    OUT.write_text(json.dumps({
        "generated": str(date.today()),
        "window": "2016-2026",
        "strategies": rows,
    }, indent=1), encoding="utf-8")
    print(f"wrote {OUT} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

