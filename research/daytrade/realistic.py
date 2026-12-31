"""Every session switch around QQQ under the most realistic assumptions we have, with the comparisons that could explain it away.

    python research/daytrade/realistic.py

Main result: the order-fill model of fills.py (late arrival, share of volume, price impact) with fees, a spread and slippage of half a
cent each that widen with the last minutes' price range, no fills during halts, at most 4x the account's value in stock (the usual US
intraday limit), 1 order in 50 delayed a minute and 1 in 200 lost. Those odds are guesses. Dividends are the same for the strategy and
for QQQ, because both hold one times QQQ every night.
  strict 2x     a broker that lends only up to 2x, also during the day
  bad fills     10 seeds of the random delays and losses: the worst Sharpe
  same exposure the same average session exposure held every day: does the timing add anything, or only the amount held?
  2 bp, 3 bp    a flat cost per side instead of the itemised one
  after tax     every gain of the strategy taxed yearly at 37% (short term), losses carried forward; QQQ sold once at the end at 20%.
                Simplified: no wash sales, no state tax, no $3,000 loss deduction
  chance        share of 2,000 block bootstraps (20 days) in which the strategy's Sharpe is not above QQQ's. Not corrected for the
                number of rules tried, so read it as a lower bound; 2017-2023 was used to pick the rules and is flattered
Nothing here is used to choose a rule.
"""
from __future__ import annotations

import json

import numpy as np

import families6 as G
import fills
import multi
import round5
import round6
from engine import DEV, FULL, HOLDOUT, ROOT, load_panel
from overlay import stats

ORDER = ("relvol", "drive", "semis", "noise", "blend", "vwap", "late", "upvolume", "fomc", "pair")
OUT = ROOT / "data" / "daytrade" / "realistic.json"


def flat_cost(D, want, bps):
    r = np.zeros(len(D.dates))
    for d in range(1, len(r)):
        b, pos = D.q[d], np.r_[0.0, want[d][:-1] - 1]
        side = np.abs(np.diff(np.r_[0.0, pos, 0.0])).sum()
        r[d] = ((pos * (np.r_[b[0, 1:], b[3, -1]] - b[0])).sum() / b[0, 0] - side * bps / 1e4) * b[0, 0] / D.prev[d]
    return r


def taxed(r, year, rate=0.37):
    """CAGR after a yearly tax on the year's gain."""
    w, base, loss = 1.0, 1.0, 0.0
    for y in np.unique(year):
        w *= np.prod(1 + r[year == y])
        gain = w - base - loss
        w -= rate * max(gain, 0)
        loss, base = max(-gain, 0), w
    return w ** (252 / len(r)) - 1


def held_taxed(h, rate=0.20):
    w = np.prod(1 + h)
    return (w - rate * max(w - 1, 0)) ** (252 / len(h)) - 1


def chance(a, b, rng, n=2000, block=20):
    starts = rng.integers(0, len(a) - block, (n, len(a) // block + 1))
    i = (starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, : len(a)]
    s = lambda x: x[i].mean(1) / x[i].std(1)
    return float((s(a) <= s(b)).mean())


def exposures(D, panel) -> dict[str, list[np.ndarray]]:
    """What each rule wants to hold after every minute, 0 to 2 times the account."""
    noise = multi.noise_sides(panel, panel.sym("QQQ"))
    want = round5.exposures(D, noise) | round6.exposures(D)
    want["noise"] = [1 + noise.get(d, np.zeros(390))[: D.n[d]] for d in range(len(D.dates))]
    want["pair"] = round6.pair(want)
    return want


def filler(D):
    """The order-fill model: fill(exposures, account) is the return added to holding QQQ, per day; with count=True also the orders filled."""
    vol, usual = np.array([b[4].sum() for b in D.q]), fills.usual_range(D)

    def fill(w, account, power=4.0, seed=0, count=False):
        luck = np.random.default_rng(seed)
        days = [(0.0, []) if d < 253 else fills.day(D.q[d], w[d] - 1, account, D.vol[20][d] / 252**0.5, vol[d - 20: d].mean(),
                                                    D.prev[d], usual[d], power, luck) for d in range(len(D.dates))]
        x = np.array([a for a, _ in days])
        return (x, np.array([len(took) for _, took in days])) if count else x
    return fill


def main() -> dict:
    D, panel = G.Data(FULL[1]), load_panel(FULL[1])
    N, year = len(D.dates), np.array([d[:4] for d in D.dates])
    want, fill = exposures(D, panel), filler(D)
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    session = np.array([(b[3, -1] - b[0, 1]) / p for b, p in zip(D.q, D.prev)])
    periods = {"2017-2023": (D.dates >= "2017") & (D.dates <= DEV[1]), "2024-2026": (D.dates >= HOLDOUT[0]) & (D.dates <= HOLDOUT[1])}
    rng, out = np.random.default_rng(11), {}
    show = lambda s: f"{s['cagr']:6.1%} /{s['sharpe']:5.2f} /{s['max_dd']:6.1%}"
    head = {p: stats(h[k]) for p, k in periods.items()}
    print("QQQ held        " + "   ".join(f"{p} {show(s)}, after tax {held_taxed(h[periods[p]]):.1%}" for p, s in head.items()))
    added = {}
    for r in ORDER:
        w = want[r]
        x = {a: fill(w, a) for a in (1e4, 1e5, 1e6)}
        added[r] = x[1e5]
        strict, seeds = fill(w, 1e5, 2.0), [fill(w, 1e5, seed=s) for s in range(1, 11)]
        amount = np.array([e.mean() for e in w])
        turn = np.array([np.abs(np.diff(np.r_[1.0, e[:-1], 1.0])).sum() for e in w])
        rec = {"periods": {}, "sides_a_day": float(turn[periods["2024-2026"] | periods["2017-2023"]].mean())}
        print(f"\n{r}: trades {rec['sides_a_day']:.1f} times the account a day")
        won = True
        for p, k in periods.items():
            s, base = stats((h + x[1e5])[k]), head[p]
            win = s["cagr"] > base["cagr"] and s["sharpe"] > base["sharpe"] and s["max_dd"] <= base["max_dd"]
            won &= win
            same = stats(h[k] + (amount[k].mean() - 1) * session[k])
            costs = {b: stats((h + flat_cost(D, w, b))[k]) for b in (2, 3)}
            q = {"main": s, "10k": stats((h + x[1e4])[k]), "1m": stats((h + x[1e6])[k]), "same_exposure": same,
                 "strict2x": stats((h + strict)[k]), "worst_seed": min((stats((h + y)[k]) for y in seeds), key=lambda v: v["sharpe"]),
                 "flat2": costs[2], "flat3": costs[3], "after_tax": taxed((h + x[1e5])[k], year[k]), "qqq_after_tax": held_taxed(h[k]),
                 "chance": chance((h + x[1e5])[k], h[k], rng), "t_added": float(x[1e5][k].mean() / x[1e5][k].std() * k.sum()**0.5),
                 "exposure": float(amount[k].mean()), "without_best_10": float(np.sort(x[1e5][k])[:-10].sum()), "beats": bool(win), "qqq": base}
            rec["periods"][p] = q
            print(f"  {p} {show(s)} {'BEATS' if win else '-    '} $1m {show(q['1m'])} | strict 2x {show(q['strict2x'])} | worst seed {show(q['worst_seed'])} | same exposure ({q['exposure']:.2f}) {show(same)} | 2 bp {show(costs[2])}"
                  f" | 3 bp {show(costs[3])} | after tax {q['after_tax']:.1%} | chance {q['chance']:.1%} | t {q['t_added']:.2f} | without best 10 {q['without_best_10']:+.1%}")
        rec["beats"] = bool(won)
        rec["yearly"] = {y: [float(np.prod(1 + (h + x[1e5])[year == y]) - 1), float(np.prod(1 + h[year == y]) - 1)] for y in np.unique(year) if y >= "2017"}
        go = D.dates >= "2017"
        rec["curve"] = {"dates": D.dates[go].tolist(), "equity": np.cumprod(1 + (h + x[1e5])[go]).round(5).tolist(), "qqq": np.cumprod(1 + h[go]).round(5).tolist()}
        out[r] = rec
    k = D.dates >= "2017"
    c = np.corrcoef([added[r][k] for r in ORDER])
    print("\nCorrelation of the returns the rules add, 2017-2026\n" + " " * 10 + "".join(f"{r:>9s}" for r in ORDER))
    for r, row in zip(ORDER, c):
        print(f"{r:10s}" + "".join(f"{v:9.2f}" for v in row))
        out[r]["corr"] = {o: round(float(v), 2) for o, v in zip(ORDER, row) if o != r}

    print("\nNeighbours of relvol, base costs, information only (volume ratio, minutes fixed at 15)")
    for ratio in (0.8, 0.9, 1.0, 1.1, 1.25, 1.5):
        y = round5.added(D, [G.relvol(D, d, ratio, 1) if d >= 253 else np.ones(D.n[d]) for d in range(N)], "QQQ")
        print(f"  {ratio:4.2f}  " + "   ".join(f"{p} {show(stats((h + y)[q]))}" for p, q in periods.items()))
    OUT.write_text(json.dumps(out), encoding="utf-8")
    return out


if __name__ == "__main__":
    main()
