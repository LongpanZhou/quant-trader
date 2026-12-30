"""Round 5: hold the index overnight and let a day-trade rule decide how much to own during the session.

    python research/daytrade/round5.py          # 2017-2023 gate
    python research/daytrade/round5.py final    # the one run on 2024-2026, only for rules that passed

Why this shape: in 2016-2023 TQQQ lost money between open and close and earned everything overnight, so a rule that is flat
every night starts far behind. Settings were chosen on 2016-2023 (families.py, families_switch.py: 85 cells, each tried alone
and in two shapes around QQQ) as the middle of a good area, not the best cell, and are fixed here before the final run.

Session exposure to QQQ (1 = just holding it; every night is 1):
  drive     2 if QQQ's first 15 minutes gained more than 0.15%, else 0 from 9:31
  vwap      2 while QQQ is above its session VWAP and the previous close, else 0; read every 30 minutes, 0.1% band
  late      1, and 2 for the last 90 minutes if QQQ is then up more than 0.5% on the day
  upvolume  2 if yesterday's share of volume in rising minutes was below its 60-day median, else 0
            (weaker support than the others: the 5-day version did not beat QQQ, and the sign was picked on this data)
  blend     the average of these four and of the round-1 rule (1 + noise-area side)
TQQQ version, no borrowing: 1 when the rule wants 2, 0 when it wants 0, and 1 every night.
Costs: itemised per share as in multi.py and families.py. Intraday borrowing carries no interest. Dividends excluded for all.
Gate, 2017-2023: CAGR and Sharpe above the held index with no deeper drawdown, daily closes. The same three conditions decide
2024-2026. Also printed, not used to choose: double costs, every fill a minute later, and t of the return added to the index.
"""
from __future__ import annotations

import sys

import numpy as np

import families as F
import multi
from engine import DEV, FULL, HOLDOUT, load_panel
from overlay import stats

RULES = {"drive": (F.drive, (15, 0.0015)), "vwap": (F.vwaplong, (30, 0.001)), "late": (F.late, (90, 0.005)),
         "upvolume": (F.upvolume, (1, -1))}


def exposures(D, noise) -> dict[str, list[np.ndarray]]:
    """Session exposure to QQQ wanted at the close of each minute."""
    out = {}
    for r, (rule, args) in RULES.items():
        w = [rule(D, d, *args) if d >= 100 else np.full(D.n[d], 0.5) for d in range(len(D.dates))]
        out[r] = [1 + x if r == "late" and d >= 100 else 2 * x for d, x in enumerate(w)]
    n = [1 + noise.get(d, np.zeros(390))[: D.n[d]] for d in range(len(D.dates))]
    out["blend"] = [np.mean([out[r][d] for r in RULES] + [n[d]], axis=0) for d in range(len(D.dates))]
    return out


def added(D, want, asset, times=1.0, wait=0) -> np.ndarray:
    """Return added to holding the asset, on yesterday's closing value."""
    r = np.zeros(len(D.dates))
    for d in range(1, len(r)):
        x = want[d] - 1 if asset == "QQQ" else np.clip(want[d] / 2, 0, 1) - 1
        if wait:
            x = np.r_[np.zeros(wait), x[:-wait]]
        bars = D.q[d] if asset == "QQQ" else D.t[d]
        prev = D.prev[d] if asset == "QQQ" else D.t[d - 1][1, -1]
        r[d] = (multi.day_return(bars, x, times) if asset == "QQQ" else F.day_return(D, d, x, times)) * bars[0, 0] / prev
    return r


def causal(D) -> None:
    """Scrambling every later minute must not change a decision."""
    rng = np.random.default_rng(0)
    for d in rng.integers(100, len(D.dates), 60):
        whole = {r: f(D, d, *a) for r, (f, a) in RULES.items()}
        q, vw = D.q[d], D.vw[d]
        for t in rng.integers(30, D.n[d] - 1, 4):
            b = q.copy()
            b[:, t + 1:] = b[:, t + 1:] * rng.uniform(0.9, 1.1, b[:, t + 1:].shape)
            D.q[d], D.vw[d] = b, multi.vwap_line(b)
            for r, (f, a) in RULES.items():
                assert (f(D, d, *a)[: t + 1] == whole[r][: t + 1]).all(), (r, D.dates[d], t)
        D.q[d], D.vw[d] = q, vw


def site() -> list[dict]:
    """Every rule around QQQ and TQQQ, both periods and by year, for the website."""
    D, panel = F.Data(FULL[1]), load_panel(FULL[1])
    want = exposures(D, multi.noise_sides(panel, panel.sym("QQQ")))
    t = np.array([x[1, -1] for x in D.t])
    held = {"QQQ": np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]], "TQQQ": np.r_[0, t[1:] / t[:-1] - 1]}
    year = np.array([d[:4] for d in D.dates])
    periods = {"2017-2023": (year >= "2017") & (D.dates <= DEV[1]), "2024-2026": (D.dates >= HOLDOUT[0]) & (D.dates <= HOLDOUT[1])}
    rows = []
    for asset, h in held.items():
        base = {p: stats(h[k]) for p, k in periods.items()}
        for r in (None, *want):
            x = h if r is None else h + added(D, want[r], asset)
            s = {p: stats(x[k]) for p, k in periods.items()}
            won = r is not None and all(s[p]["cagr"] > base[p]["cagr"] and s[p]["sharpe"] > base[p]["sharpe"]
                                        and s[p]["max_dd"] <= base[p]["max_dd"] for p in periods)
            rows.append({"asset": asset, "rule": r or "held", "beats": bool(won),
                         "periods": {p: {k: round(float(v), 5) for k, v in y.items()} for p, y in s.items()},
                         "yearly": {str(y): round(float(np.prod(1 + x[year == y]) - 1), 5) for y in np.unique(year) if y >= "2017"}})
    return rows


def main(final: bool) -> None:
    end = FULL[1] if final else DEV[1]
    D, panel = F.Data(end), load_panel(end)
    causal(D)
    want = exposures(D, multi.noise_sides(panel, panel.sym("QQQ")))
    held = {"QQQ": np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]}
    t = np.array([x[1, -1] for x in D.t])
    held["TQQQ"] = np.r_[0, t[1:] / t[:-1] - 1]
    periods = {"2017-2023": (D.dates >= "2017") & (D.dates <= DEV[1])}
    if final:
        periods["2024-2026"] = (D.dates >= HOLDOUT[0]) & (D.dates <= HOLDOUT[1])
    for asset, h in held.items():
        base = {p: stats(h[k]) for p, k in periods.items()}
        print(f"\n{asset}, held: " + "   ".join(f"{p} {s['cagr']:.1%} / {s['sharpe']:.2f} / {s['max_dd']:.1%}" for p, s in base.items()))
        for r in want:
            x = {v: added(D, want[r], asset, *a) for v, a in (("base", ()), ("2x costs", (2.0,)), ("1 min later", (1.0, 1)))}
            ok = True
            for p, k in periods.items():
                if not ok:
                    print(f"  {r:9s} {p}  not run: failed the gate")
                    continue
                s = stats((h + x["base"])[k])
                win = s["cagr"] > base[p]["cagr"] and s["sharpe"] > base[p]["sharpe"] and s["max_dd"] <= base[p]["max_dd"]
                a = x["base"][k]
                print(f"  {r:9s} {p}  {s['cagr']:6.1%} / {s['sharpe']:4.2f} / {s['max_dd']:5.1%}  {'BEATS' if win else '-    '}"
                      f"  added t {a.mean() / a.std() * len(a)**0.5:5.2f}" + "".join(
                          f"  {v} {stats((h + x[v])[k])['cagr']:6.1%}/{stats((h + x[v])[k])['sharpe']:4.2f}" for v in ("2x costs", "1 min later")))
                ok = win


if __name__ == "__main__":
    main("final" in sys.argv[1:])
