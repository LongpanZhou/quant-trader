"""Round 6 exploration, 2016-2023 only: published mechanisms as session switches around a held QQQ position.

    python research/daytrade/families6.py

Every rule returns the wanted session exposure to QQQ (0, 1 or 2; every night is 1), decided on a minute's close and filled at the
next open, with the itemised costs of multi.py. Later data is not loaded.
"""
from __future__ import annotations

import ast
import itertools
import re

import numpy as np
import pandas as pd

import families as F
import multi
import round5
from engine import DEV, ROOT, load_panel
from overlay import stats
from round4 import etf_bars

EVENTS = ROOT / "research" / "archive" / "new" / "macro-event-tqqq" / "strategy.py"

# Scheduled decisions after that calendar ends, from federalreserve.gov on 2026-12-30. The October 2027 meeting is a strategy
# meeting and is left out. Extend this before 2028.
LATER_FOMC = {"2026-10-28", "2026-12-09", "2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28", "2027-09-15", "2027-11-17"}


def event_dates() -> dict[str, set[str]]:
    """The Fed and CPI calendars already kept in this repository."""
    out = {}
    for node in ast.parse(EVENTS.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and node.targets[0].id in ("FOMC", "CPI"):
            text = ast.unparse(node.value)
            out[node.targets[0].id] = set(re.findall(r"\d{4}-\d{2}-\d{2}", text))
    out["FOMC"] |= LATER_FOMC
    return out


class Data(F.Data):
    def __init__(self, end: str):
        super().__init__(end)
        p = load_panel(end)
        N = len(self.dates)
        self.up = np.full((N, 60), np.nan)            # share of index members above their own open, first hour
        for d in range(N):
            m = np.asarray(p.member[d] & p.valid[d])
            o, c = np.asarray(p.open[d], float)[m], np.asarray(p.close[d], float)[m][:, :60]
            self.up[d] = (c > o[:, :1]).mean(0)
        self.smh = etf_bars("SMH", p.dates, p.nbars)
        vix = {k: pd.read_parquet(ROOT / "data" / "external" / f"{k}.parquet").assign(date=lambda x: x["date"].astype(str).str[:10]).set_index("date")["close"]
               for k in ("VIX", "VIX3M")}
        known = lambda s: s.reindex(self.dates).ffill().shift(1).to_numpy()     # the previous session's close
        self.vix, self.term = known(vix["VIX"]), known(vix["VIX"]) / known(vix["VIX3M"])

    def derive(self) -> None:
        super().derive()
        N = len(self.dates)
        self.events = event_dates()
        month = np.array([x[:7] for x in self.dates])
        self.nth = np.array([(month[: d + 1] == month[d]).sum() for d in range(N)])
        self.left = np.array([(month[d:] == month[d]).sum() - 1 for d in range(N)])
        self.hi = np.r_[np.nan, [b[1].max() for b in self.q][:-1]]
        self.lo = np.r_[np.nan, [b[2].min() for b in self.q][:-1]]
        first = pd.DataFrame({"v": [b[4, :15].sum() for b in self.q], "s": [np.diff(np.log(b[3, :30])).std() for b in self.q]})
        usual = first.rolling(14).mean().shift(1)
        self.relvol = (first["v"] / usual["v"]).to_numpy()       # known 15 minutes in
        self.jumpy = (first["s"] / usual["s"]).to_numpy()        # known 30 minutes in


def flat(D, d, x):
    return np.full(D.n[d], float(x))


def after(D, d, minutes, x, before=1.0):
    e = flat(D, d, before)
    e[minutes - 1:] = x
    return e


def events(D, d, which, minutes):
    """Double before the 14:00 Fed decision, or for the session of a CPI release."""
    e = flat(D, d, 1)
    if "F" in which and D.dates[d] in D.events["FOMC"]:
        e[:minutes] = 2
    if "C" in which and D.dates[d] in D.events["CPI"]:
        e[:] = 2
    return e


def gapfade(D, d, g, sign):
    x = D.open[d] / D.prev[d] - 1
    return flat(D, d, 1 - sign * np.sign(x) if abs(x) > g else 1)


def monthturn(D, d, last, other):
    return flat(D, d, 2 if D.left[d] < last or D.nth[d] <= 3 else other)


def breadth(D, d, minutes, share):
    return after(D, d, minutes, 2.0 * (D.up[d, minutes - 1] > share), 0)


def semis(D, d, minutes, move):
    b = D.smh[d]
    return flat(D, d, 1) if b is None else after(D, d, minutes, 2.0 * (b[3, minutes - 1] / b[0, 0] - 1 > move), 0)


def relvol(D, d, ratio, other):
    way = np.sign(D.q[d][3, 14] / D.open[d] - 1)
    return after(D, d, 15, 1 + way if D.relvol[d] > ratio else other)


def calmvix(D, d, level, calm):
    return flat(D, d, 0 if D.vix[d] > level else calm)


def term(D, d, level, calm):
    return flat(D, d, 0 if D.term[d] > level else calm)


def jumpy(D, d, ratio, calm):
    return after(D, d, 30, 0 if D.jumpy[d] > ratio else calm)


def yesterday(D, d, every, inside):
    """Double above yesterday's high, nothing below yesterday's low, `inside` between them."""
    c, e = D.q[d][3], flat(D, d, 1)
    for t in range(every - 1, D.n[d], every):
        e[t: t + every] = 2 if c[t] > D.hi[d] else 0 if c[t] < D.lo[d] else inside
    return e


GRID = {
    "events": (events, [("F", "C", "FC"), (264,)]),
    "gapfade": (gapfade, [(0.0025, 0.005, 0.01), (1, -1)]),
    "monthturn": (monthturn, [(1, 4), (0, 1)]),
    "breadth": (breadth, [(5, 15, 30), (0.5, 0.6, 0.7)]),
    "semis": (semis, [(5, 15, 30), (0.0, 0.002, 0.004)]),
    "relvol": (relvol, [(1.0, 1.25, 1.5), (0, 1)]),
    "calmvix": (calmvix, [(20, 25, 30), (1, 2)]),
    "term": (term, [(0.9, 0.95, 1.0), (1, 2)]),
    "jumpy": (jumpy, [(1.0, 1.25, 1.5), (1, 2)]),
    "yesterday": (yesterday, [(5, 30), (0, 1)]),
}


def main() -> None:
    D = Data(DEV[1])
    go, half = D.dates >= "2017", D.dates < "2020"
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    want5 = round5.exposures(D, multi.noise_sides(p := load_panel(DEV[1]), p.sym("QQQ")))
    drive = round5.added(D, want5["drive"], "QQQ")
    base = stats(h[go])
    print(f"{'QQQ':26s} {base['cagr']:6.1%} {base['sharpe']:5.2f} {base['max_dd']:5.1%}")
    for fam, (rule, grid) in GRID.items():
        print()
        for a in itertools.product(*grid):
            want = [rule(D, d, *a) if d >= 253 else np.ones(D.n[d]) for d in range(len(h))]
            x, y = round5.added(D, want, "QQQ"), round5.added(D, want, "QQQ", 2.0)
            s = stats((h + x)[go])
            win = s["cagr"] > base["cagr"] and s["sharpe"] > base["sharpe"] and s["max_dd"] <= base["max_dd"]
            v = x[go]
            print(f"{fam + ' ' + str(a):26s} {s['cagr']:6.1%} {s['sharpe']:5.2f} {s['max_dd']:5.1%} | 17-19 {stats((h + x)[go & half])['sharpe']:5.2f}"
                  f"  20-23 {stats((h + x)[go & ~half])['sharpe']:5.2f} | added t {v.mean() / v.std() * len(v)**0.5:5.2f}"
                  f" | 2x costs {stats((h + y)[go])['cagr']:6.1%} | corr drive {np.corrcoef(v, drive[go])[0, 1]:5.2f} {'BEATS' if win else ''}")


if __name__ == "__main__":
    main()
