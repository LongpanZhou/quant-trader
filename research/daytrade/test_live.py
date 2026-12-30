"""Rehearsal of live.py on raw minute files, with the research cut short. Run: python research/daytrade/test_live.py"""
import copy
import json
import tempfile
from pathlib import Path

import numpy as np

import live
from engine import ROOT

CUT = "2026-08-31"
folder = Path(tempfile.mkdtemp())
(folder / "QQQ-1m.parquet").symlink_to(ROOT / "data" / "daytrade" / "raw" / "QQQ.parquet")
(folder / "SMH-1m.parquet").symlink_to(ROOT / "data" / "daytrade" / "etf" / "SMH.parquet")
D = live.Data(folder)
whole = json.loads(live.BASE.read_text(encoding="utf-8"))
old = json.loads(live.CHECK_FILE.read_text(encoding="utf-8"))


def cut_base():
    base = copy.deepcopy(whole)
    for row in base["rows"]:
        c = row["curve"]
        k = np.searchsorted(c["dates"], CUT, side="right")
        row["curve"] = {x: v[:k] for x, v in c.items()}
    return base


def test_known_sessions_are_reproduced():
    live.check(D)


def test_added_sessions_match_the_research():
    site = live.extend(cut_base(), D)
    assert site["asOf"] == "2026-10-23" and site["research_end"] == CUT
    k = [i for i, d in enumerate(old["dates"]) if d > CUT]
    for row in site["rows"]:
        n = row["live"]["sessions"]
        assert n == len(k) and row["curve"]["dates"][-n:] == [old["dates"][i] for i in k]
        want = np.prod(1 + np.array(old["qqq"])[k] + np.array(old["added"][row["slug"]])[k]) - 1
        assert abs(row["live"]["strategy"]["total"] - want) < 0.002, (row["slug"], row["live"]["strategy"]["total"], want)
        assert len(row["curve"]["equity"]) == len(row["curve"]["dates"]) == len(row["curve"]["qqq"])
        print(f"   {row['slug']:9s} {row['live']['strategy']['total']:+.2%} (research {want:+.2%}) | {row['last']['did']}")


def test_nothing_new_leaves_the_record_alone():
    site = live.extend(whole, D)
    assert site["asOf"] == "2026-10-23" and all(r["curve"] == w["curve"] and r["live"] is None for r, w in zip(site["rows"], whole["rows"]))


def test_bad_data_stops_the_update():
    short = copy.copy(D)
    short.count = D.count.copy()
    short.count[-1] = 300
    late = copy.copy(D)
    late.dates = np.append(D.dates[:-1], "2028-01-03")
    wrong = copy.copy(D)
    wrong.q = [b * np.array([[1.01], [1.01], [1.01], [1.01], [1]]) if d == "2026-10-20" else b for d, b in zip(D.dates, D.q)]
    for f in (lambda: live.extend(cut_base(), short), lambda: live.extend(cut_base(), late), lambda: live.check(wrong)):
        try:
            f()
        except SystemExit as e:
            print("   stopped:", e)
            continue
        raise AssertionError("bad data was published")


def test_missing_smh_minutes_count_as_incomplete():
    import pandas as pd
    part = Path(tempfile.mkdtemp())
    (part / "QQQ-1m.parquet").symlink_to(ROOT / "data" / "daytrade" / "raw" / "QQQ.parquet")
    x = pd.read_parquet(ROOT / "data" / "daytrade" / "etf" / "SMH.parquet")
    x[x["ts"] < "2026-10-23 15:00+00:00"].to_parquet(part / "SMH-1m.parquet")
    assert live.Data(part).count[-1] < 200


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
