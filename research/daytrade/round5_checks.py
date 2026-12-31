"""After the final run: could luck explain it, and do neighbouring settings agree? Information only, nothing is chosen here."""
from __future__ import annotations

import numpy as np

import families as F
import multi
import round5
from engine import DEV, FULL, HOLDOUT, load_panel
from overlay import stats

D, panel = F.Data(FULL[1]), load_panel(FULL[1])
want = round5.exposures(D, multi.noise_sides(panel, panel.sym("QQQ")))
t = np.array([x[1, -1] for x in D.t])
held = {"QQQ": np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]], "TQQQ": np.r_[0, t[1:] / t[:-1] - 1]}
dev, hold = (D.dates >= "2017") & (D.dates <= DEV[1]), (D.dates >= HOLDOUT[0]) & (D.dates <= HOLDOUT[1])
beats = lambda a, b: a["cagr"] > b["cagr"] and a["sharpe"] > b["sharpe"] and a["max_dd"] <= b["max_dd"]
show = lambda s: f"{s['cagr']:6.1%} / {s['sharpe']:4.2f} / {s['max_dd']:5.1%}"
rng = np.random.default_rng(5)

print("Luck: the drive's yes/no answers dealt to random days of the same period, 1,000 times")
go = np.array([w[-1] == 2 for w in want["drive"]])
for asset, h in held.items():
    yes, no = (round5.added(D, [np.where(np.arange(n) >= 14, v, 0.0) for n in D.n], asset) for v in (2.0, 0.0))
    for name, k in {"2017-2023": dev, "2024-2026": hold}.items():
        real, base, wins, better = stats((h + np.where(go, yes, no))[k]), stats(h[k]), 0, 0
        for _ in range(1000):
            s = stats(h[k] + np.where(rng.permutation(go[k]), yes[k], no[k]))
            wins += beats(s, base)
            better += s["sharpe"] >= real["sharpe"]
        print(f"  {asset:4s} {name}  yes on {go[k].mean():.0%} of days  random beats the index {wins / 10:.1f}%  random matches the drive's Sharpe {better / 10:.1f}%")

print("\nNeighbours of the drive around QQQ (minutes, move):  2017-2023 | 2024-2026")
for a in [(m, x) for m in (5, 10, 15, 20, 30) for x in (0.0, 0.001, 0.0015, 0.002, 0.003)]:
    r = held["QQQ"] + round5.added(D, [2 * F.drive(D, d, *a) for d in range(len(D.dates))], "QQQ")
    both = [beats(stats(r[k]), stats(held["QQQ"][k])) for k in (dev, hold)]
    print(f"  {a!s:13s} {show(stats(r[dev]))} | {show(stats(r[hold]))}  {'beats in both' if all(both) else ''}")

x = {r: round5.added(D, want[r], "QQQ") for r in want}
print("\nBy year:      " + "".join(f"{y:>8d}" for y in range(2017, 2027)))
for name, r in {"QQQ": held["QQQ"], "QQQ drive": held["QQQ"] + x["drive"], "QQQ blend": held["QQQ"] + x["blend"], "TQQQ": held["TQQQ"],
                "TQQQ drive": held["TQQQ"] + round5.added(D, want["drive"], "TQQQ"), "TQQQ blend": held["TQQQ"] + round5.added(D, want["blend"], "TQQQ")}.items():
    print(f"  {name:11s}" + "".join(f"{np.prod(1 + r[np.char.startswith(D.dates.astype(str), str(y))]) - 1:8.1%}" for y in range(2017, 2027)))
a = np.sort(x["drive"][hold])
print(f"\nDrive's added return, 2024-2026: {a.sum():.1%} in total, {a[:-10].sum():.1%} without its best 10 days, {a[10:].sum():.1%} without its worst 10")
