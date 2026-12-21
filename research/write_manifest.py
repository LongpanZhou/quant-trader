"""Write web/public/data/manifest.json: what the published site data covers.

    python research/write_manifest.py

Reads only the published files in web/public/data/ (no data/ needed), so it can
run on a checkout without the minute archive. Run it last, after every export
(research/export_param_schema.py calls it at the end). Shape (schema 1):

  asOf             last session in the published compare curves (all-long.min.json)
  version          changes on every publish (cache busting); = generatedAt
  generatedAt      UTC time of this write
  defaultStart     default chart window start (dates.DEFAULT_START)
  longStart        earliest date in the long-run curves
  realMinutesStart first session with real 1-minute bars (dates.REAL_MINUTES_START)
  researchFreeze   end of the frozen research record (dates.RESEARCH_FREEZE)
  holdout          {start, end} of the one-shot holdout
  checks           {passed, notes}: consistency checks on the published files
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
from dates import (DEFAULT_START, HOLDOUT_END, HOLDOUT_START, REAL_MINUTES_START,  # noqa: E402
                   RESEARCH_FREEZE)

WEB = ROOT / "web" / "public" / "data"
OUT = WEB / "manifest.json"


def _read(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def build(web: Path = WEB) -> dict:
    long = _read(web / "compare" / "all-long.min.json")
    if not long or not long.get("dates"):
        raise SystemExit(f"{web / 'compare' / 'all-long.min.json'} is missing or empty: run the exports first")
    dates = long["dates"]
    as_of, long_start = dates[-1], dates[0]
    failed: list[str] = []
    notes: list[str] = []

    # Every curve must reach asOf, except a strategy whose long run went to zero
    # (its chart stops at the ruin; export_web.py records it in metrics[].ruin).
    ruined = {m["id"] for m in long.get("metrics", []) if m.get("ruin")}
    for s in long.get("series", []):
        values = s.get("values") or []
        if len(values) != len(dates):
            failed.append(f"{s['id']}: {len(values)} values for {len(dates)} dates")
        elif values[-1] is None and s["id"] not in ruined:
            last = max((i for i, v in enumerate(values) if v is not None), default=None)
            failed.append(f"{s['id']}: ends {dates[last] if last is not None else 'never'}, before {as_of}")
    ids = {s["id"] for s in long.get("series", [])}
    for bench in ("tqqq", "qqq"):
        if bench not in ids:
            failed.append(f"benchmark {bench} missing from all-long.min.json")
    if as_of < RESEARCH_FREEZE:
        failed.append(f"asOf {as_of} is before the research freeze {RESEARCH_FREEZE}")
    if DEFAULT_START not in dates:
        failed.append(f"defaultStart {DEFAULT_START} is not a session in all-long.min.json")

    frozen = _read(web / "compare" / "all.json")
    if frozen and frozen.get("end") != RESEARCH_FREEZE:
        notes.append(f"compare/all.json ends {frozen.get('end')}, not the research freeze {RESEARCH_FREEZE}")
    inverse = _read(web / "inverse" / "results.json")
    if inverse and inverse.get("window") != f"{DEFAULT_START}..{as_of}":
        notes.append(f"inverse/results.json window {inverse.get('window')} != {DEFAULT_START}..{as_of} "
                     "(rerun research/longrun/inverse_default.py)")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schema": 1,
        "asOf": as_of,
        "version": now,
        "generatedAt": now,
        "defaultStart": DEFAULT_START,
        "longStart": long_start,
        "realMinutesStart": REAL_MINUTES_START,
        "researchFreeze": RESEARCH_FREEZE,
        "holdout": {"start": HOLDOUT_START, "end": HOLDOUT_END},
        "checks": {"passed": not failed, "notes": failed + notes},
    }


def main() -> dict:
    manifest = build()
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    tmp.replace(OUT)
    print(f"wrote {OUT}: asOf {manifest['asOf']}, checks "
          f"{'passed' if manifest['checks']['passed'] else 'FAILED'}"
          + "".join(f"\n  - {n}" for n in manifest["checks"]["notes"]))
    return manifest


if __name__ == "__main__":
    main()
