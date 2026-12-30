"""How long orders take to fill and what waiting costs, for the rules held around QQQ (round5.py).

    python research/daytrade/fills.py

Market orders (what paper.py sends). An order of Q shares decided on a minute's close
  1. reaches the market DELAY seconds later;
  2. trades at most PART of the volume, so it takes T = Q / (PART x v) minutes, v = shares a minute over the last 5 minutes;
     its price is the average price over those T minutes, read from the real bars, so jumps against it are paid;
  3. pushes the price by the square-root law, sigma_day x sqrt(Q / V): sigma_day and V are the last 20 days' volatility and volume;
  4. still pays the half-spread, slippage and fees of multi.py.
Limit orders: a price `d` away is reached within T minutes with probability 2 x Phi(-d / (sigma x sqrt(T))), the first-passage
formula for a random walk, sigma per minute from the last 15 minutes; half are reached within (d / (0.674 x sigma))^2 minutes.
Reaching the price is not enough: the queue ahead must trade first, and the data has no order book. So the check below counts a
fill only when the price goes a cent through the limit, which needs no queue assumption.
Fixed before the first run: DELAY 10 s, PART 5%. Nothing here is used to choose a rule.
"""
from __future__ import annotations

import math

import numpy as np

import families as F
import multi
import round5
from engine import DEV, FULL, HOLDOUT, load_panel
from overlay import stats

DELAY, PART = 10 / 60, 0.05
OPENING = 2.5  # the first minute trades 2.5 times as much as the next five (median, 2016-2026)
phi = lambda x: 0.5 * math.erfc(-x / 2**0.5)


def average_price(b, t, T):
    """Mean price over the T minutes that start DELAY after minute t opens; each minute runs straight from open to close."""
    at, left, total = t + DELAY, T, 0.0
    while left > 1e-12:
        m = min(int(at), b.shape[1] - 1)          # still unfilled at the bell: finished at the last prices
        f = min(at - m, 1.0)
        step = min(left, 1 - f) if m < b.shape[1] - 1 or f < 1 else left
        line = lambda x: b[0, m] + (b[3, m] - b[0, m]) * min(x, 1.0)
        total += step * (line(f) + line(f + step)) / 2
        at, left = at + step, left - step
    return total / T


def day(b, extra, account, sigma, volume, prev):
    """Return added to holding QQQ, on yesterday's close; and the minutes each order took."""
    o, n = b[0], b.shape[1]
    pos = np.r_[0.0, extra[:-1]]
    trade = np.diff(np.r_[0.0, pos])
    gain, took = 0.0, []
    orders = [(t, trade[t]) for t in np.flatnonzero(trade)] + ([(None, -pos[-1])] if pos[-1] else [])
    for t, x in orders:
        q = abs(x) * account / o[0]
        push = sigma * (q / volume) ** 0.5
        if t is None:                               # back to the normal size, timed to end with the bell
            T = q / (PART * max(b[4, -6:-1].mean(), 1))
            start = max(n - DELAY - T, 0)
            t0 = start - DELAY if T > 1 else n - 1
            p = average_price(b, max(t0, 0), max(T, 1e-6))   # sent in the last minute, as paper.py does
        else:
            T = q / (PART * max(b[4, max(0, t - 5):t].mean() / (OPENING if t == 1 else 1), 1))
            p = average_price(b, t, max(T, 1e-6))
        took.append(T)
        way = np.sign(x)
        gain -= x * p * (1 + way * push)
        gain -= abs(x) * multi.TICKS + (abs(x) * (p * multi.SEC + multi.TAF) if x < 0 else 0)
    return gain / prev, took


def main() -> None:
    D, panel = F.Data(FULL[1]), load_panel(FULL[1])
    noise = multi.noise_sides(panel, panel.sym("QQQ"))
    want = round5.exposures(D, noise)
    want["noise"] = [1 + noise.get(d, np.zeros(390))[: D.n[d]] for d in range(len(D.dates))]
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    vol = np.array([b[4].sum() for b in D.q])
    periods = {"2017-2023": (D.dates >= "2017") & (D.dates <= DEV[1]), "2024-2026": (D.dates >= HOLDOUT[0]) & (D.dates <= HOLDOUT[1])}
    print("QQQ held:   " + "   ".join(f"{p} {stats(h[k])['cagr']:.1%} / {stats(h[k])['sharpe']:.2f} / {stats(h[k])['max_dd']:.1%}" for p, k in periods.items()))
    for r in ("drive", "noise", "blend"):
        print(f"\nQQQ + {r}, by account size          CAGR / Sharpe / max drawdown")
        x = round5.added(D, want[r], "QQQ")
        print("  as published        " + "   ".join(f"{p} {stats((h + x)[k])['cagr']:6.1%} / {stats((h + x)[k])['sharpe']:.2f} / {stats((h + x)[k])['max_dd']:.1%}" for p, k in periods.items()))
        for account in (1e4, 1e5, 1e6, 1e7, 1e8):
            x, took = np.zeros(len(h)), []
            for d in range(253, len(h)):
                x[d], T = day(D.q[d], want[r][d] - 1, account, D.vol[20][d] / 252**0.5, vol[d - 20:d].mean(), D.prev[d])
                took += T
            print(f"  ${account:>13,.0f}      " + "   ".join(f"{p} {stats((h + x)[k])['cagr']:6.1%} / {stats((h + x)[k])['sharpe']:.2f} / {stats((h + x)[k])['max_dd']:.1%}" for p, k in periods.items())
                  + f"   fill time: median {np.median(took) * 60:.1f} s, slowest 1% {np.quantile(took, 0.99) * 60:.0f} s")

    print("\nLimit buys for the drive's 9:45 entries, all years: formula against what the prices did")
    go = [d for d in range(253, len(h)) if want["drive"][d][-1] == 2]
    print("  below the price   within   formula   real    half filled in    later gain to the close: filled days | missed days")
    for bp in (1, 3, 10):
        for T in (1, 5, 15):
            f, real, half, gain = [], [], [], []
            for d in go:
                b = D.q[d]
                p = b[0, 15]
                limit = p * (1 - bp / 1e4)
                s = np.diff(np.log(b[3, :15])).std() * p
                f.append(2 * phi(-(p - limit + 0.01) / (s * T**0.5)))
                real.append(b[2, 15:15 + T].min() <= limit - 0.01)
                half.append(((p - limit + 0.01) / (0.6745 * s)) ** 2)
                gain.append(b[3, -1] / p - 1)
            real, gain = np.array(real), np.array(gain)
            print(f"  {bp:>3d} bp          {T:>4d} min    {np.mean(f):5.0%}    {real.mean():5.0%}      {np.median(half) * 60:7.0f} s"
                  f"           {gain[real].mean() * 1e4:6.1f} bp | {gain[~real].mean() * 1e4:6.1f} bp ({(~real).sum()} days)")


if __name__ == "__main__":
    main()
