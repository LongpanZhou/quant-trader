"""Round 5: day-only TQQQ strategies, researched the way the main library was (one mechanism per family, long or cash,
tuned on 2016-2023 only, then one run on 2024-2026).

    python research/daytrade/families.py            # the whole grid, 2016-2023; later data is not loaded

Each rule reads QQQ, buys TQQQ with at most the account's own money, and is in cash every night. Decided on a minute's close,
filled at the next open; the day ends at the last minute's close. Idle cash earns nothing.
Costs per share on TQQQ's price of that day before later splits: $0.005 half-spread + $0.005 slippage, and the sale fees of multi.py.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from engine import DEV, load_panel
from multi import SEC, TAF, TICKS, vwap_line
from overlay import stats

SPLITS = {"2017-01-12": 2, "2018-05-24": 3, "2021-01-21": 2, "2022-01-13": 2, "2025-11-20": 2}  # ProShares; prices are adjusted for all


class Data:
    """Per-session arrays. Anything named *_1 is known before the open."""

    def __init__(self, end: str):
        p = load_panel(end)
        self.dates, self.n = p.dates, p.nbars.astype(int)
        q, t = p.sym("QQQ"), p.sym("TQQQ")
        D = len(self.dates)
        f = ("open", "high", "low", "close", "volume")
        self.q = [np.stack([np.asarray(getattr(p, k)[d, q], float)[: self.n[d]] for k in f]) for d in range(D)]
        self.t = [np.stack([np.asarray(getattr(p, k)[d, t], float)[: self.n[d]] for k in ("open", "close")]) for d in range(D)]
        self.derive()

    def derive(self) -> None:
        """Everything that follows from dates, n (minutes), q (QQQ bars)."""
        self.vw = [vwap_line(b) for b in self.q]
        self.real = np.array([np.prod([r for day, r in SPLITS.items() if d < day]) for d in self.dates])
        c = pd.Series([b[3, -1] for b in self.q])
        o = pd.Series([b[0, 0] for b in self.q])
        hi, lo = (pd.Series([g(b[k]) for b in self.q]) for g, k in ((np.max, 1), (np.min, 2)))
        self.prev = c.shift(1).to_numpy()
        self.open = o.to_numpy()
        r = c.pct_change()
        lag = lambda x: x.shift(1).to_numpy()
        self.r1, self.r3 = lag(r), lag(c.pct_change(3))
        self.vol = {k: lag(r.rolling(k).std() * 252**0.5) for k in (10, 20)}
        self.volmed = lag((r.rolling(20).std()).rolling(252, min_periods=60).median()) * 252**0.5
        self.above = {k: lag(c / c.rolling(k).mean() - 1) for k in (20, 50, 100)}
        self.clv = {k: lag(((c - lo) / (hi - lo)).rolling(k).mean()) for k in (1, 5)}
        up = pd.Series([b[4][b[3] > b[0]].sum() / max(b[4].sum(), 1) for b in self.q])  # share of volume in rising minutes
        self.upvol = {k: lag(up.rolling(k).mean() - up.rolling(60).median()) for k in (1, 5)}


# Each rule returns the wanted weight in TQQQ, decided on the close of each minute (nan-safe: no reading means cash).
def const(D, d, w, start=0):
    x = np.zeros(D.n[d])
    x[start:] = w
    return x


def volsize(D, d, target, k):
    v = D.vol[k][d]
    return const(D, d, min(1, target / (3 * v))) if v > 0 else const(D, d, 0)


def trend(D, d, k, target):
    v = D.vol[20][d]
    return const(D, d, min(1, target / (3 * v)) if D.above[k][d] > 0 else 0)


def dip(D, d, days, drop):
    return const(D, d, float((D.r1 if days == 1 else D.r3)[d] < -drop))


def drive(D, d, minutes, move):
    m = D.q[d][3, minutes - 1] / D.open[d] - 1
    return const(D, d, float(m > move), minutes - 1)


def gapdown(D, d, gap, wait):
    g = D.open[d] / D.prev[d] - 1
    ok = g < -gap and D.q[d][3, wait - 1] > D.open[d]
    return const(D, d, float(ok), wait - 1)


def stopout(D, d, stop, every):
    """Long from the open; out while QQQ is `stop` below its open, back when it is above the open again."""
    c, x, on = D.q[d][3], np.zeros(D.n[d]), 1.0
    for t in range(0, D.n[d], every):
        m = c[t] / D.open[d] - 1
        on = 0.0 if m < -stop else 1.0 if m > 0 else on
        x[t : t + every] = on
    return x


def vwaplong(D, d, every, band):
    """Long while QQQ is above its session VWAP and its previous close, looked at every `every` minutes."""
    c, w, x, on = D.q[d][3], D.vw[d], np.zeros(D.n[d]), 0.0
    for t in range(every - 1, D.n[d], every):
        m = c[t] / w[t] - 1
        on = 1.0 if m > band and c[t] > D.prev[d] else 0.0 if m < -band else on
        x[t : t + every] = on
    return x


def late(D, d, before, move):
    """From `before` minutes to the close, if QQQ is up more than `move` on the day."""
    t = D.n[d] - before - 1
    return const(D, d, float(D.q[d][3, t] / D.prev[d] - 1 > move), t)


def closeloc(D, d, k, below):
    return const(D, d, float(D.clv[k][d] < below))


def upvolume(D, d, k, sign):
    return const(D, d, float(sign * D.upvol[k][d] > 0))


def calm(D, d, ratio, k):
    return const(D, d, float(D.above[k][d] > 0 or D.vol[10][d] < ratio * D.vol[20][d]))


GRID = {
    "volsize": (volsize, [(0.2, 0.3, 0.4), (10, 20)]),
    "trend": (trend, [(20, 50, 100), (0.3, 0.6)]),
    "dip": (dip, [(1, 3), (0.0, 0.005, 0.01, 0.015)]),
    "drive": (drive, [(5, 15, 30, 60), (0.0, 0.0015, 0.003)]),
    "gapdown": (gapdown, [(0.0, 0.0025, 0.005), (5, 15, 30)]),
    "stopout": (stopout, [(0.003, 0.006, 0.009), (1, 5, 30)]),
    "vwaplong": (vwaplong, [(5, 15, 30), (0.0, 0.001, 0.002)]),
    "late": (late, [(30, 60, 90, 120), (0.0, 0.005, 0.01)]),
    "closeloc": (closeloc, [(1, 5), (0.3, 0.5, 0.7)]),
    "upvolume": (upvolume, [(1, 5), (1, -1)]),
    "calm": (calm, [(0.8, 1.0), (20, 50)]),
}


def day_return(D, d, want, times=1.0):
    """Shares are fixed at the day's first price; trades are changes in the wanted weight."""
    o, c = D.t[d]
    pos = np.r_[0.0, want[:-1]]
    trade = np.diff(np.r_[0.0, pos, 0.0])
    at = np.r_[o, c[-1]] * D.real[d]
    cost = np.abs(trade) * TICKS + np.maximum(-trade, 0) * (at * SEC + TAF)
    return (pos * (np.r_[o[1:], c[-1]] - o)).sum() / o[0] - times * cost.sum() / at[0]


def returns(D, rule, args, times=1.0):
    return np.array([day_return(D, d, rule(D, d, *args), times) if d >= 100 else 0.0 for d in range(len(D.dates))])


def main() -> None:
    D = Data(DEV[1])
    go = np.arange(len(D.dates)) >= 100
    half = D.dates < "2020"
    q = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    t = np.array([x[1, -1] for x in D.t])
    t = np.r_[0, t[1:] / t[:-1] - 1]
    show = lambda name, r, extra="": print(f"{name:26s} CAGR {stats(r[go])['cagr']:6.1%}  Sharpe {stats(r[go])['sharpe']:5.2f}  DD {stats(r[go])['max_dd']:5.1%}"
                                          f"  Sharpe 16-19 {stats(r[go & half])['sharpe']:5.2f}  20-23 {stats(r[go & ~half])['sharpe']:5.2f}{extra}")
    show("QQQ held", q)
    show("TQQQ held", t)
    show("TQQQ, day session only", returns(D, const, (1.0,)))
    for fam, (rule, grid) in GRID.items():
        print()
        for a in itertools.product(*grid):
            r = returns(D, rule, a)
            show(f"{fam} {a}", r, f"  2x costs {stats(returns(D, rule, a, 2)[go])['cagr']:6.1%}  in on {np.mean(r[go] != 0):4.0%} of days  corr QQQ {np.corrcoef(r[go], q[go])[0, 1]:.2f}")


if __name__ == "__main__":
    main()
