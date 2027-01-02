"""Attempts to break the permanent portfolio's result. Chosen after seeing it, so these only weaken or explain the verdict.

    python research/foundations/stress_permanent.py
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

import foreign_test as F
import published_rules as P
from fetch_foreign import OUT, get, yahoo
from foundations_stats import ols


def main() -> None:
    p = P.prices()
    days = pd.Series(p.index, index=p.index).diff().dt.days
    rf = (p["^IRX"].ffill().shift(1).clip(lower=0) / 100 * days / 365).fillna(0.0)
    ret = p.ffill().pct_change()
    q, s = ret["QQQ"] - rf, ret["VFINX"] - rf
    r, t, start = P.rules(p, rf)["Permanent portfolio"]
    x = P.backtest(r, t, rf, 5).loc[start:]
    sh, out = P.sharpe, {}

    print("from year: Sharpe permanent / QQQ / S&P 500")
    out["start_year"] = {y: [round(sh(v.loc[f"{y}-01-01":]), 2) for v in (x, q, s)] for y in range(2001, 2023)}
    for y, v in out["start_year"].items():
        print("  ", y, v)
    win = [(a, a + pd.DateOffset(years=10)) for a in pd.date_range("2000-10-01", "2016-12-31", freq="QS")]
    w = np.array([[sh(v.loc[a:b]) for v in (x, q, s)] for a, b in win])
    out["ten_year_windows"] = {"n": len(w), "above_qqq": int((w[:, 0] > w[:, 1]).sum()), "above_sp": int((w[:, 0] > w[:, 2]).sum()),
                               "lowest": round(float(w[:, 0].min()), 2), "lowest_qqq": round(float(w[:, 1].min()), 2)}
    print("ten-year windows", out["ten_year_windows"])

    Z = pd.DataFrame({"x": x, "q": q.loc[start:], "s": s.loc[start:]}).to_numpy()
    st = np.random.default_rng(2).integers(0, len(Z), (5000, int(np.ceil(len(Z) / 63))))
    b = F.boot_sharpe(Z, st)
    for j, n in ((1, "qqq"), (2, "sp")):
        d = b[:, 0] - b[:, j]
        out[f"sharpe_gap_{n}"] = [round(float(v), 2) for v in (sh(Z[:, 0]) - sh(Z[:, j]), *np.quantile(d, [.025, .975]))]
    print("Sharpe gap with 95% range", out["sharpe_gap_qqq"], out["sharpe_gap_sp"])

    variants = {}
    for c in r.columns:
        u = t.copy()
        u[c] = 0.0
        variants[f"{c} replaced by T-bills"] = u
        variants[f"only {c}"] = t * (t.columns == c)
    idx = pd.Series(r.index, index=r.index).groupby(r.index.to_period("M")).last()
    for m in (3, 6, 9):
        variants[f"reset in month {m}"] = pd.DataFrame(.25, index=[pd.Timestamp("2000-08-31"), *[d for d in idx if d.month == m and d > pd.Timestamp("2000-09-30")]], columns=r.columns)
    variants["reset monthly"] = pd.DataFrame(.25, index=[d for d in idx if d >= pd.Timestamp("2000-08-31")], columns=r.columns)
    out["variants"] = {}
    for n, u in variants.items():
        y = P.backtest(r, u, rf, 5).loc[start:]
        out["variants"][n] = [round(sh(y), 2), round(sh(y.loc[:"2013-10-31"]), 2), round(sh(y.loc["2013-10-31":]), 2)]
        print(f"  {n:32s} full/first/second half", out["variants"][n])

    out["alpha_from"] = {}
    for a in ("2000-09-05", "2003-01-01", "2010-01-01", "2016-01-01"):
        c, tv, _ = ols(x.loc[a:].to_numpy(), q.loc[a:].to_numpy()[:, None])
        out["alpha_from"][a] = [round(float(c[0] * 252), 4), round(float(tv[0]), 2)]
    print("yearly intercept on QQQ and its t value, from each date", out["alpha_from"])
    print("QQQ with the permanent portfolio, daily weights, no extra borrowing")
    out["mix"] = {}
    for a in (1, .75, .5, .25, 0):
        y = a * q.loc[start:] + (1 - a) * x
        g = P.growth(y, rf)
        g10 = P.growth(y.loc["2010-01-01":], rf)
        out["mix"][a] = [round(v, 3) for v in (sh(y), *g, sh(y.loc["2010-01-01":]), *g10)]
        print(f"   QQQ {a:4.0%}  since 2000: Sharpe, growth, drawdown {out['mix'][a][:3]}   since 2010 {out['mix'][a][3:]}")

    f = OUT / "gold-monthly.csv"
    if not f.exists():
        f.write_bytes(get("https://raw.githubusercontent.com/datasets/gold-prices/main/data/monthly.csv"))
    g = pd.read_csv(io.StringIO(f.read_text()))
    g = pd.Series(g.Price.to_numpy(float), index=pd.PeriodIndex(g.Date, freq="M")).pct_change()
    m = lambda v: v.groupby(v.index.to_period("M")).last().pct_change()
    ndx = yahoo("^NDX")["adj"]
    M = pd.DataFrame({"us": m(p["VFINX"]), "bond": m(p["VUSTX"]), "gold": g, "ndx": m(ndx),
                      "rf": (1 + rf).groupby(rf.index.to_period("M")).prod() - 1}).loc["1987-01":"2000-08"]
    pp = (M.us + M.bond + M.gold + M.rf) / 4 - M.rf
    ms = lambda v: round(float(v.mean() / v.std() * 12 ** .5), 2)
    out["1987_2000_monthly"] = {"permanent": ms(pp), "nasdaq100": ms(M.ndx - M.rf), "sp500": ms(M.us - M.rf)}
    print("before the book, 1987-01 to 2000-08, monthly (gold is a monthly average)", out["1987_2000_monthly"])
    y = x + rf.loc[start:]
    y = y.groupby(y.index.year).apply(lambda v: (1 + v).prod() - 1)
    out["years"] = {int(k): round(float(v), 3) for k, v in y.items()}
    print("calendar years", out["years"])
    (Path(__file__).parent / "stress_permanent.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
