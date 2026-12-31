"""Round 7 exploration, 2016-2023 only: eight more published mechanisms as session switches around a held QQQ position.

    python research/daytrade/families7.py

Same shape as families6.py (0, 1 or 2 times QQQ in the session, 1 every night), but every cell is scored with the full order-fill model at
$100,000, because rounds 5 and 6 showed that a fixed one-cent spread flatters rules that trade near the open. Later data is not loaded.
  daytrend  recent sessions' own returns persist        Lou, Polk & Skouras 2019, A tug of war
  bonds     Treasuries' first minutes as a risk signal  Connolly, Stivers & Sun 2005, stock-bond correlation and uncertainty
  small     small caps against QQQ in the first minutes  Hou 2007 / Lo & MacKinlay 1990, lead and lag by size
  volman    less when recent volatility is high         Moreira & Muir 2017, Volatility-managed portfolios
  opex      weeks with a monthly option expiry          Stivers & Sun 2013, option-expiration weeks
  average   above or below a moving average             Faber 2007; Brock, Lakonishok & LeBaron 1992
  sametime  the same half hour on recent days           Heston, Korajczyk & Sadka 2010, intraday periodicity
  flow      share of volume in rising minutes           Chordia, Roll & Subrahmanyam 2002, order imbalance
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

import families6 as G
import fills
from engine import DEV
from families6 import after, flat
from overlay import stats
from round4 import etf_bars


class Data(G.Data):
    def __init__(self, end: str):
        super().__init__(end)
        self.tlt, self.iwm = (etf_bars(s, self.dates, self.n) for s in ("TLT", "IWM"))
        self.derive7()

    def derive7(self) -> None:
        close = pd.Series([b[3, -1] for b in self.q])
        day = pd.Series([b[3, -1] / b[0, 0] - 1 for b in self.q])
        self.intraday = {k: day.rolling(k).sum().shift(1).to_numpy() for k in (20, 60, 120)}
        self.mean = {k: close.rolling(k).mean().shift(1).to_numpy() for k in (50, 100, 200)}
        half = np.full((len(self.q), 13), np.nan)
        for d, b in enumerate(self.q):
            for j in range(self.n[d] // 30):
                half[d, j] = b[3, 30 * j + 29] / b[0, 30 * j] - 1
        self.half = {k: pd.DataFrame(half).rolling(k, min_periods=1).mean().shift(1).to_numpy() for k in (1, 5, 20)}
        # The week that holds the third Friday; the calendar is known in advance.
        t = pd.to_datetime(self.dates)
        friday = t + pd.to_timedelta(4 - t.weekday, unit="D")
        self.opex = np.asarray((friday.day >= 15) & (friday.day <= 21))


def first(b, m):
    return b[3, m - 1] / b[0, 0] - 1


def daytrend(D, d, k, down):
    return flat(D, d, 2 if D.intraday[k][d] > 0 else down)


def bonds(D, d, m, move):
    b = D.tlt[d]
    return flat(D, d, 1) if b is None else after(D, d, m, 1 - np.sign(first(b, m)) if abs(first(b, m)) > move else 1)


def small(D, d, m, sign):
    b = D.iwm[d]
    return flat(D, d, 1) if b is None else after(D, d, m, 1 + sign * np.sign(first(b, m) - first(D.q[d], m)))


def volman(D, d, target, top):
    return flat(D, d, min(target / D.vol[20][d], top))


def opex(D, d, week, other):
    return flat(D, d, week if D.opex[d] else other)


def average(D, d, k, below):
    return flat(D, d, 2 if D.prev[d] > D.mean[k][d] else below)


def sametime(D, d, k, _):
    e = flat(D, d, 1)
    for j in range(D.n[d] // 30):
        e[30 * j: 30 * j + 30] = 1 + np.sign(np.nan_to_num(D.half[k][d, j]))
    return e


def flow(D, d, m, share):
    c, v = D.q[d][3, :m], D.q[d][4, :m]
    move = np.diff(np.r_[D.q[d][0, 0], c])
    up, down = v[move > 0].sum(), v[move < 0].sum()
    x = up / max(up + down, 1)
    return after(D, d, m, 2 if x > share else 0 if x < 1 - share else 1)


GRID = {
    "daytrend": (daytrend, [(20, 60, 120), (0, 1)]),
    "bonds": (bonds, [(15, 30, 60), (0.0, 0.002)]),
    "small": (small, [(15, 30, 60), (1, -1)]),
    "volman": (volman, [(0.15, 0.20, 0.25), (1.5, 2.0)]),
    "opex": (opex, [(2, 0), (1,)]),
    "average": (average, [(50, 100, 200), (0, 1)]),
    "sametime": (sametime, [(1, 5, 20), (0,)]),
    "flow": (flow, [(15, 30, 60), (0.5, 0.55)]),
}


# Looked at only after the first grid lost steadily: the same readings used the other way round. Counted as further trials.
def ratesdown(D, d, m, move):
    """More when Treasuries rise early (falling rates lift growth stocks), less when they fall."""
    return 2 - bonds(D, d, m, move) if D.tlt[d] is not None else flat(D, d, 1)


def daydip(D, d, k, up):
    return flat(D, d, 2 if D.intraday[k][d] < 0 else up)


GRID2 = {
    "ratesdown": (ratesdown, [(15, 30, 60), (0.0, 0.002)]),
    "daydip": (daydip, [(20, 60, 120), (0, 1)]),
}


def scorer(D):
    vol, usual = np.array([b[4].sum() for b in D.q]), fills.usual_range(D)

    def added(want) -> np.ndarray:
        out = np.zeros(len(D.dates))
        for d in range(253, len(out)):
            e = want[d] - 1
            if e.any():
                out[d] = fills.day(D.q[d], e, 1e5, D.vol[20][d] / 252**0.5, vol[d - 20: d].mean(), D.prev[d], usual[d], 4.0)[0]
        return out
    return added


def wanted(D, rule, a):
    return [rule(D, d, *a) if d >= 253 else np.ones(D.n[d]) for d in range(len(D.dates))]


def main() -> None:
    D = Data(DEV[1])
    go, half = D.dates >= "2017", D.dates < "2020"
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    added = scorer(D)
    relvol = added(wanted(D, G.relvol, (1.0, 1)))
    base = stats(h[go])
    print(f"{'QQQ':26s} {base['cagr']:6.1%} {base['sharpe']:5.2f} {base['max_dd']:5.1%}   cells: {sum(len(list(itertools.product(*g))) for _, g in GRID.values())}")
    for fam, (rule, grid) in (GRID | GRID2).items():
        sharpes = []
        for a in itertools.product(*grid):
            x = added(wanted(D, rule, a))
            s, v = stats((h + x)[go]), x[go]
            win = s["cagr"] > base["cagr"] and s["sharpe"] > base["sharpe"] and s["max_dd"] <= base["max_dd"]
            sharpes.append(s["sharpe"])
            print(f"{fam + ' ' + str(a):26s} {s['cagr']:6.1%} {s['sharpe']:5.2f} {s['max_dd']:5.1%} | 17-19 {stats((h + x)[go & half])['sharpe']:5.2f}"
                  f"  20-23 {stats((h + x)[go & ~half])['sharpe']:5.2f} | added t {v.mean() / max(v.std(), 1e-12) * len(v)**0.5:5.2f}"
                  f" | corr relvol {np.corrcoef(v, relvol[go])[0, 1]:5.2f} {'BEATS' if win else ''}")
        print(f"{'':26s} median Sharpe {np.median(sharpes):.2f}\n")


if __name__ == "__main__":
    main()
