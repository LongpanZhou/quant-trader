"""How exact must the volume reading of the opening-volume rule be?

    python research/daytrade/relvol_noise.py     # about a minute

Live, the free feed (IEX) sees 2-3% of the market's volume, so its "more than usual?" can differ from the backtest's. Here the ratio of the
first 15 minutes to their 14-day average is multiplied by random errors of a given size, 40 draws each, and the rule is traded with the full
fill model. A robustness check of a fixed rule: nothing is chosen from it. "never" and "always" show the rule without its volume filter.
"""
import numpy as np

import families6 as G
import fills
from engine import FULL
from overlay import stats
from registry import save_stress
from round4 import noise_on

SIZES, DRAWS = (0.1, 0.2, 0.3, 0.5), 40


def setup():
    """The data, QQQ's daily return, and what the rule adds on each day if its volume filter is on (off, it just holds QQQ)."""
    D = G.Data(FULL[1])
    N, vol, usual = len(D.dates), np.array([b[4].sum() for b in D.q]), fills.usual_range(D)
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    on = np.zeros(N)
    for d in range(253, N):
        way = np.sign(D.q[d][3, 14] / D.open[d] - 1)
        on[d] = fills.day(D.q[d], G.after(D, d, 15, 1 + way, 1.0) - 1, 1e5, D.vol[20][d] / 252**0.5, vol[d - 20: d].mean(), D.prev[d], usual[d], 4.0)[0]
    return D, h, on


def main() -> None:
    D, h, on = setup()
    N = len(h)
    true, rng, out = D.relvol > 1, np.random.default_rng(0), {}
    for name, k in {"2017-2023": (D.dates >= "2017") & (D.dates < "2024"), "2024-2026": D.dates >= "2024"}.items():
        s = lambda use: stats((h + np.where(use, on, 0))[k])
        show = lambda label, a, extra="": print(f"  {label:22s} {a['cagr']:6.1%} / {a['sharpe']:.2f} / {a['max_dd']:.1%}{extra}")
        print(f"{name}   CAGR / Sharpe / drawdown")
        show("never (QQQ held)", s(np.zeros(N, bool))); show("always", s(np.ones(N, bool))); show("exact volume", s(true))
        for size in SIZES:
            uses = [D.relvol * np.exp(rng.normal(0, size, N)) > 1 for _ in range(DRAWS)]
            runs = [s(u) for u in uses]
            mid = {x: float(np.median([r[x] for r in runs])) for x in ("cagr", "sharpe", "max_dd")}
            out.setdefault(name, {})[f"{size:.0%}"] = {x: round(v, 5) for x, v in mid.items()}
            show(f"errors of {size:.0%}", mid, f"   CAGR in 9 of 10 draws above {np.quantile([r['cagr'] for r in runs], 0.1):.1%}"
                 f", {np.mean([(u != true)[k].mean() for u in uses]):.0%} of days decided differently")
    save_stress("relvol_noise", out)


def mixed() -> None:
    """The same errors in the half-and-half mix with noise area."""
    D = G.Data(FULL[1])
    N, vol, usual = len(D.dates), np.array([b[4].sum() for b in D.q]), fills.usual_range(D)
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    noise, on, off = noise_on(D.q), np.zeros(N), np.zeros(N)
    for d in range(253, N):
        way = G.after(D, d, 15, np.sign(D.q[d][3, 14] / D.open[d] - 1), 0.0)
        for out, side in ((on, way), (off, 0 * way)):
            out[d] = fills.day(D.q[d], (noise[d] + side) / 2, 1e5, D.vol[20][d] / 252**0.5, vol[d - 20: d].mean(), D.prev[d], usual[d], 4.0)[0]
    rng = np.random.default_rng(0)
    print("Half noise area, half opening volume")
    for name, k in {"2017-2023": (D.dates >= "2017") & (D.dates < "2024"), "2024-2026": D.dates >= "2024"}.items():
        for size in (0, *SIZES):
            runs = [stats((h + np.where(D.relvol * np.exp(rng.normal(0, size, N)) > 1, on, off))[k]) for _ in range(DRAWS)]
            print(f"  {name}  errors of {size:.0%}: " + " / ".join(f"{np.median([x[m] for x in runs]):{f}}" for m, f in (("cagr", ".1%"), ("sharpe", ".2f"), ("max_dd", ".1%"))))


if __name__ == "__main__":
    main()
    mixed()
