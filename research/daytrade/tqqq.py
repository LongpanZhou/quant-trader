"""The session switches around TQQQ under the full fill model of fills.py, without borrowing.

    python research/daytrade/tqqq.py

Fixed before the first run. TQQQ is held every night; the rule, read on QQQ, sets the session between nothing and one times:
  drive, semis, blend   half the QQQ exposure (0..2 becomes 0..1), as in round 5
  noise, relvol         1 unless the QQQ rule wants less than 1: with no borrowing there is no doubling, only stepping aside
  pair (round 7)         the average of noise and relvol after that, so 0, half or all; fixed before its first run here
Prices and volumes are put back to what they were before later splits, because costs are per share. $100,000 account.
Gate on 2017-2023: CAGR and Sharpe above TQQQ with no deeper drawdown. Only rules that pass are run on 2024-2026.
"""
from __future__ import annotations

import numpy as np

import families6 as G
import fills
import multi
import round5
import round6
from engine import DEV, FULL, HOLDOUT, load_panel
from overlay import stats
from registry import save_stress

HALF, ASIDE = ("drive", "semis", "blend"), ("noise", "relvol", "pair")


def real_bars(D, panel) -> list[np.ndarray]:
    s, out = panel.sym("TQQQ"), []
    for d in range(len(D.dates)):
        b = np.stack([np.asarray(getattr(panel, f)[d, s], float)[: D.n[d]] for f in ("open", "high", "low", "close", "volume")])
        b[:4] *= D.real[d]
        b[4] /= D.real[d]
        out.append(b)
    return out


def main() -> None:
    D, panel = G.Data(FULL[1]), load_panel(FULL[1])
    N, bars = len(D.dates), real_bars(D, panel)
    noise = multi.noise_sides(panel, panel.sym("QQQ"))
    want = round5.exposures(D, noise) | round6.exposures(D)
    want["noise"] = [1 + noise.get(d, np.zeros(390))[: D.n[d]] for d in range(N)]
    want["pair"] = [(np.minimum(a, 1) + np.minimum(b, 1)) / 2 for a, b in zip(want["noise"], want["relvol"])]
    adjusted = np.array([b[3, -1] for b in bars]) / D.real
    h = np.r_[0, adjusted[1:] / adjusted[:-1] - 1]
    vol = np.array([b[4].sum() for b in bars]) * D.real       # comparable across splits
    lag = type("T", (), {"q": bars})
    usual = fills.usual_range(lag)
    periods = {"2017-2023": (D.dates >= "2017") & (D.dates <= DEV[1]), "2024-2026": (D.dates >= HOLDOUT[0]) & (D.dates <= HOLDOUT[1])}
    show = lambda s: f"{s['cagr']:6.1%} /{s['sharpe']:5.2f} /{s['max_dd']:6.1%}"
    base = {p: stats(h[k]) for p, k in periods.items()}
    keep = lambda s: {m: round(float(s[m]), 5) for m in ("cagr", "sharpe", "max_dd")}
    out = {"tqqq": {p: keep(s) for p, s in base.items()}}
    print("TQQQ held  " + "   ".join(f"{p} {show(s)}" for p, s in base.items()))
    print(f"median price range of a minute in a normal year {np.nanmedian(usual):.3%}; share price {min(b[3, -1] for b in bars):.0f} to {max(b[3, -1] for b in bars):.0f}")
    for r in HALF + ASIDE:
        w = [np.clip(e / 2, 0, 1) if r in HALF else np.minimum(e, 1) for e in want[r]]

        def run(seed):
            luck = np.random.default_rng(seed)
            return np.array([0.0 if d < 253 else fills.day(bars[d], w[d] - 1, 1e5, h[d - 20: d].std(), vol[d - 20: d].mean() / D.real[d],
                                                           adjusted[d - 1] * D.real[d], usual[d], 4.0, luck)[0] for d in range(N)])
        x, seeds = run(0), [run(s) for s in range(1, 6)]
        for p, k in periods.items():
            s, a = stats((h + x)[k]), x[k]
            win = s["cagr"] > base[p]["cagr"] and s["sharpe"] > base[p]["sharpe"] and s["max_dd"] <= base[p]["max_dd"]
            worst = min((stats((h + y)[k]) for y in seeds), key=lambda v: v["sharpe"])
            out.setdefault(r, {})[p] = keep(s) | {"beats": bool(win)}
            print(f"  {r:7s} {p} {show(s)}  {'BEATS' if win else '-    '}  worst of 5 draws {show(worst)}  added t {a.mean() / a.std() * k.sum()**0.5:5.2f}")
            if not win:
                break
    save_stress("tqqq", out)

    # Why the rules hold overnight: TQQQ owned only from the open to the close, without costs and at one cent a share per order.
    first, last = np.array([b[0, 0] for b in bars]), np.array([b[3, -1] for b in bars])
    day, only = last / first - 1, {}
    for p, k in {"2016-2023": D.dates <= DEV[1], "2024-2026": periods["2024-2026"]}.items():
        k = k & (np.arange(N) > 0)
        only[p] = {n: round(float(stats(r[k])["cagr"]), 5) for n, r in (("held", h), ("session", day), ("session_1c", day - 0.02 / first))}
        print(f"  {p} a year: held {only[p]['held']:.1%}, open to close {only[p]['session']:.1%}, at one cent a share {only[p]['session_1c']:.1%}")
    save_stress("session_only", only)


if __name__ == "__main__":
    main()
