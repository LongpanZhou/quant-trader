"""Add every session since the research data ended to the day-trade strategies on the website.

    python research/daytrade/live.py            # reads data/live/store (Alpaca minutes), writes web/public/data/daytrade/switch.json

Run daily by scripts/daily_update.py after the new minutes have arrived; needs QQQ and SMH there. The rules were fixed on data that ends
2026-10-23, so these sessions are the first the research never saw. Nothing is refitted.
* switch_base.json is the frozen record. The site's file is always rebuilt from it, so a missed or failed day repairs itself.
* Before anything is written, the last CHECK frozen sessions are recomputed from the live minutes and must agree with check.json, which the
  research data produced (`--write-check`). Different data or changed code stops the update.
* New sessions use the fill model of realistic.py without its random late and lost orders: they are pretend trades, not real fills.
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd

import families6 as G
import fills
import round5
import round6
from engine import HOLDOUT, ROOT
from overlay import stats
from round4 import FIELDS, etf_bars, noise_on

sys.path.insert(0, str(ROOT / "research"))
from dates import is_half_day  # noqa: E402

HERE = ROOT / "research" / "daytrade"
STORE = ROOT / "data" / "live" / "store"
BASE, CHECK_FILE = HERE / "switch_base.json", HERE / "live_check.json"
SITE = ROOT / "web" / "public" / "data" / "daytrade" / "switch.json"
ACCOUNT, CHECK, MIN_BARS = 100_000, 60, {390: 380, 210: 200}


class Data(G.Data):
    """The same arrays as the research, built from minute files instead of the panel. TQQQ, breadth and VIX are not needed."""

    def __init__(self, folder=STORE, name="{}-1m.parquet"):
        ts = pd.to_datetime(pd.read_parquet(folder / name.format("QQQ"), columns=["ts"])["ts"], utc=True)
        count = ts.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d").value_counts().sort_index()
        self.dates = count.index.to_numpy(dtype=str)
        self.n = np.array([210 if is_half_day(pd.Timestamp(d).date()) else 390 for d in self.dates])
        other = pd.to_datetime(pd.read_parquet(folder / name.format("SMH"), columns=["ts"])["ts"], utc=True)
        other = other.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d").value_counts().reindex(count.index, fill_value=0)
        self.count = np.minimum(count.to_numpy(), other.to_numpy())     # minutes both funds have
        self.t = [np.ones((2, n)) for n in self.n]
        self.q = etf_bars("QQQ", self.dates, self.n, folder, name)
        if gone := [d for d, b in zip(self.dates, self.q) if b is None]:
            raise SystemExit(f"QQQ minutes missing on {', '.join(gone[:5])}")
        self.smh = etf_bars("SMH", self.dates, self.n, folder, name)
        self.derive()


def added(D, days) -> tuple[dict, dict]:
    """{rule: added return of each day}, {rule: wanted exposure of each day}"""
    want = round5.exposures(D, {d: x for d, x in enumerate(noise_on(D.q))})
    want["noise"] = [1 + x for x in noise_on(D.q)]
    want |= round6.exposures(D)
    want["pair"] = round6.pair(want)
    vol, usual = np.array([b[4].sum() for b in D.q]), fills.usual_range(D)
    day = lambda w, d: fills.day(D.q[d], w[d] - 1, ACCOUNT, D.vol[20][d] / 252**0.5, vol[d - 20: d].mean(), D.prev[d], usual[d], 4.0)[0]
    return {r: np.array([day(w, d) for d in days]) for r, w in want.items()}, {r: [w[d] for d in days] for r, w in want.items()}


def held(D) -> np.ndarray:
    return np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]


def words(want: np.ndarray) -> str:
    """What a rule did in one session, in New York time."""
    clock = lambda m: f"{(570 + m) // 60 % 12 or 12}:{(570 + m) % 60:02d}"
    pos = np.r_[1.0, want[:-1]]
    steps = [f"{clock(t)} {'sold all' if pos[t] < 0.005 else f'to {pos[t]:.2g}x'}" for t in np.flatnonzero(np.diff(pos, prepend=1.0))]
    if len(steps) > 6:
        steps = [*steps[:3], f"{len(steps) - 4} more changes", steps[-1]]
    return ", ".join(steps) + ", back to 1x at the close" if steps else "held QQQ at 1x, no trades"


def check(D) -> None:
    """The live minutes must reproduce the last sessions of the research."""
    old = json.loads(CHECK_FILE.read_text(encoding="utf-8"))
    at = {d: i for i, d in enumerate(D.dates)}
    if gone := [d for d in old["dates"] if d not in at]:
        raise SystemExit(f"live minutes lack research sessions: {', '.join(gone[:5])}")
    days = [at[d] for d in old["dates"]]
    q = np.abs(held(D)[days] - np.array(old["qqq"]))
    if q.max() > 0.002:
        raise SystemExit(f"QQQ's return differs from the research by {q.max():.2%} on {old['dates'][int(q.argmax())]}")
    new, _ = added(D, days)
    for r, x in old["added"].items():
        gap = np.abs(new[r] - np.array(x))
        if (gap > 0.001).mean() > 0.10:
            raise SystemExit(f"{r}: {(gap > 0.001).sum()} of {len(gap)} known sessions differ by over 0.1%: data or code changed")
        print(f"  {r:9s} largest difference from the research {gap.max():.3%}")


def extend(base: dict, D) -> dict:
    """The site's file: the frozen record plus the sessions after it."""
    last = base["rows"][0]["curve"]["dates"][-1]
    days = [] if D is None else [d for d in range(len(D.dates)) if D.dates[d] > last]
    if days and (short := [str(D.dates[d]) for d in days if D.count[d] < MIN_BARS[int(D.n[d])]]):
        raise SystemExit(f"incomplete sessions: {', '.join(short)}")
    if days and str(D.dates[days[-1]])[:4] > max(G.LATER_FOMC)[:4]:
        raise SystemExit("the Fed calendar has run out: add the new year's dates to LATER_FOMC in families6.py")
    out = {**base, "asOf": str(D.dates[days[-1]]) if days else last, "research_end": last, "rows": []}
    x, want = added(D, days) if days else ({}, {})
    for row in base["rows"]:
        row = {**row, "live": None, "last": None}
        if days:
            h = held(D)[days]
            r, dates = h + x[row["slug"]], [str(D.dates[d]) for d in days]
            c = row["curve"]
            grow = lambda start, v: [round(float(a), 5) for a in start * np.cumprod(1 + v)]
            row["curve"] = {"dates": c["dates"] + dates, "equity": c["equity"] + grow(c["equity"][-1], r), "qqq": c["qqq"] + grow(c["qqq"][-1], h)}
            yearly, year = dict(row["yearly"]), np.array([d[:4] for d in dates])
            for y in np.unique(year):
                a, b = yearly.get(str(y), [0.0, 0.0])
                yearly[str(y)] = [round(float((1 + a) * np.prod(1 + r[year == y]) - 1), 5), round(float((1 + b) * np.prod(1 + h[year == y]) - 1), 5)]
            row["yearly"] = yearly
            total = lambda v: {"total": round(float(np.prod(1 + v) - 1), 5), "max_dd": round(float(stats(v)["max_dd"]), 5)}
            row["live"] = {"from": dates[0], "sessions": len(days), "strategy": total(r), "qqq": total(h), "better_days": int((r > h + 1e-9).sum()),
                           "traded_days": int((np.abs(r - h) > 1e-9).sum())}
            row["last"] = {"date": dates[-1], "strategy": round(float(r[-1]), 5), "qqq": round(float(h[-1]), 5), "did": words(want[row["slug"]][-1])}
        out["rows"].append(row)
    return out


def write(site: dict) -> None:
    text = json.dumps(site, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"
    tmp = SITE.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(SITE)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-check", action="store_true", help="freeze the comparison sessions from the research panel")
    if ap.parse_args().write_check:
        from engine import FULL
        D = G.Data(FULL[1])
        days = list(range(len(D.dates) - CHECK, len(D.dates)))
        assert D.dates[-1] == HOLDOUT[1]
        x, _ = added(D, days)
        CHECK_FILE.write_text(json.dumps({"dates": [str(D.dates[d]) for d in days], "qqq": held(D)[days].round(7).tolist(),
                                          "added": {r: v.round(7).tolist() for r, v in x.items()}}, separators=(",", ":")) + "\n", encoding="utf-8")
        return
    D = Data()
    check(D)
    site = extend(json.loads(BASE.read_text(encoding="utf-8")), D)
    write(site)
    print(f"day trading through {site['asOf']}")
    for row in site["rows"]:
        if live := row["live"]:
            print(f"  {row['slug']:9s} {live['sessions']} unseen sessions: {live['strategy']['total']:+.2%}, QQQ {live['qqq']['total']:+.2%} | {row['last']['did']}")


if __name__ == "__main__":
    main()
