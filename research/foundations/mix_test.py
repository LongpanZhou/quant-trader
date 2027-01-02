"""The test in PLAN3.md: half Nasdaq, half permanent portfolio, on data it was not chosen on.

    python research/foundations/mix_test.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

import published_rules as P
from fetch_foreign import OUT

SPREAD, BPS, CUT = 0.0080, 5, "2000-08"
NEW = {"Canada": ("IR3TIB01CAM156N", .03), "France": ("rate-Germany", .03), "Switzerland": ("IR3TIB01CHM156N", .03), "Netherlands": ("rate-Germany", .03),
       "Spain": ("rate-Germany", .03), "Italy": ("rate-Germany", .03), "Belgium": ("rate-Germany", .03), "Brazil": ("IRSTCI01BRM156N", 0),
       "Mexico": ("IR3TIB01MXM156N", .03), "Singapore": (.02, .03), "Malaysia": (.03, .03), "Indonesia": ("IRSTCI01IDM156N", .03),
       "Austria": ("rate-Germany", .03), "Israel": ("IR3TIB01ILM156N", 0)}
OLD = {"Canada": ("new-Canada", "IR3TIB01CAM156N", .03), "UK": ("index-UK", "rate-UK", .03), "Japan": ("index-Japan", "IRSTCI01JPM156N", .01),
       "Hong Kong": ("index-Hong-Kong", "TB3MS", .03), "Germany": ("index-Germany", "IR3TIB01DEM156N", 0), "France": ("new-France", "IR3TIB01FRM156N", .03),
       "Singapore": ("new-Singapore", .03, .03)}


def month_end(s: pd.Series) -> pd.Series:
    return s.groupby(s.index.to_period("M")).last()


def cash(src) -> pd.Series | float:
    """Monthly return of the cash rate known at the start of each month."""
    if isinstance(src, float):
        return src / 12
    p = OUT / f"{src}.csv"
    if not p.exists():
        import io
        from fetch_foreign import get
        f = pd.read_csv(io.BytesIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={src}")))
        f.columns = ["date", "rate"]
        f[pd.to_numeric(f.rate, errors="coerce").notna()].to_csv(p, index=False)
    f = pd.read_csv(p)
    return pd.Series(f.rate.astype(float).to_numpy() / 1200, index=pd.PeriodIndex(f.date, freq="M")).shift(1).iloc[1:]


def excess_index(file: str, rate, dy: float) -> pd.Series:
    c = month_end(pd.read_parquet(OUT / f"{file}.parquet")["close"]).pct_change() + dy / 12
    return (c - cash(rate)).dropna()


def bond_from_yield(y: pd.Series, n: int = 20) -> pd.Series:
    """Monthly return of a par bond bought at last month's yield and sold at this month's."""
    c, b = y.shift() / 100, y / 200  # yearly coupon, new half-yearly yield
    price = c / 2 * (1 - (1 + b) ** (-2 * n)) / b + (1 + b) ** (-2 * n)
    return price * (1 + b) ** (1 / 6) - 1  # a sixth of a half-year of interest has accrued


def legs() -> tuple[pd.DataFrame, pd.Series]:
    """Monthly returns after US cash of the US market, long Treasuries and gold, and the T-bill return itself."""
    ff = [m.groups() for m in re.finditer(r"^(\d{6}),\s*([-\d.]+),[^,]*,[^,]*,\s*([-\d.]+)", (OUT / "ff-monthly.csv").read_text(), re.M)]
    ix = pd.PeriodIndex([f"{a[:4]}-{a[4:]}" for a, _, _ in ff], freq="M")
    rf = pd.Series([float(r) / 100 for *_, r in ff], index=ix)
    mkt = pd.Series([float(m) / 100 for _, m, _ in ff], index=ix)
    p = P.prices()
    vu = month_end(p["VUSTX"].dropna()).pct_change()
    f = pd.read_csv(OUT / "DGS20.csv")
    y = month_end(pd.Series(f.rate.astype(float).to_numpy(), index=pd.to_datetime(f.date)))
    bond = pd.concat([bond_from_yield(y).loc[:"1986-05"], vu.loc["1986-06":]])
    g = pd.read_csv(OUT / "gold-monthly.csv")
    g = pd.Series(g.Price.to_numpy(float), index=pd.PeriodIndex(g.Date, freq="M")).pct_change()
    fut = month_end(p["GC=F"].dropna()).pct_change() - .004 / 12
    gld = month_end(p["GLD"].dropna()).pct_change()
    late = gld.combine_first(fut).loc["2000-09":]
    old = (g - rf).loc["1972-01":CUT]
    old = old.mean() + 1.22 * (old - old.mean())
    d = pd.DataFrame({"mkt": mkt, "bond": bond - rf, "gold": pd.concat([old, (late - rf).dropna()])})
    return d.loc["1972-01":"2026-11"], rf


def portfolio(r: pd.DataFrame, w: dict[str, float], lev: float = 1.0) -> pd.Series:
    """Monthly return after cash; weights drift and are reset each December. Borrowing beyond the whole costs SPREAD."""
    t = np.array([w[c] for c in r.columns]) * lev
    x, out, h = r.to_numpy(), np.zeros(len(r)), t.copy()
    for i in range(len(r)):
        out[i] = h @ x[i] - max(h.sum() - 1, 0) * SPREAD / 12
        h = h * (1 + x[i]) / (1 + out[i])
        if r.index[i].month == 12:
            out[i] -= np.abs(t - h).sum() * BPS / 1e4
            h = t.copy()
    return pd.Series(out, index=r.index)


def sh(x) -> np.ndarray:
    return np.nanmean(x, axis=0) / np.nanstd(x, axis=0) * 12 ** .5


def gap_p(a: pd.DataFrame, b: pd.DataFrame, draws: int = 10000, block: int = 12) -> tuple[float, float, float, float]:
    """Average Sharpe gap of a over b, its 95% range and one-sided p. Months are drawn together for all columns."""
    A, B, n = a.to_numpy(), b.to_numpy(), len(a)
    rng = np.random.default_rng(3)
    d = np.empty(draws)
    for i in range(draws):
        k = (rng.integers(0, n, -(-n // block))[:, None] + np.arange(block)).ravel()[:n] % n
        d[i] = np.nanmean(sh(A[k]) - sh(B[k]))
    obs = float(np.mean(sh(A) - sh(B)))
    lo, hi = np.quantile(d, [.025, .975])
    return obs, float(2 * obs - hi), float(2 * obs - lo), float((d - d.mean() >= obs).mean())


def growth(x: pd.Series, rf: pd.Series) -> tuple[float, float]:
    e = (1 + x + rf.reindex(x.index)).cumprod()
    return float(e.iloc[-1] ** (12 / len(e)) - 1), float((e / np.maximum(e.cummax(), 1) - 1).min())


def main() -> None:
    d, rf = legs()
    check = bond_from_yield(month_end(pd.Series(pd.read_csv(OUT / "DGS20.csv").rate.astype(float).to_numpy(), index=pd.to_datetime(pd.read_csv(OUT / "DGS20.csv").date))))
    vu = month_end(P.prices()["VUSTX"].dropna()).pct_change()
    c = pd.concat([check, vu], axis=1).loc["1994-01":"2026-11"].dropna()
    print(f"data check, rebuilt bond against VUSTX 1994-2026: correlation {c.corr().iloc[0, 1]:.3f}, yearly mean {c.iloc[:, 0].mean() * 12:.4f} / {c.iloc[:, 1].mean() * 12:.4f}")

    ixic = month_end(pd.read_parquet(OUT / "new-Nasdaq.parquet")["close"]).pct_change()
    ixic = (ixic + np.where(ixic.index < pd.Period("1987-01"), .025, .01) / 12 - rf).loc["1972-01":CUT]
    us = d.loc["1972-01":CUT].assign(nasdaq=ixic)[["nasdaq", "mkt", "bond", "gold"]]
    assert us.notna().all().all()
    W = {"nasdaq": .5, "mkt": .125, "bond": .125, "gold": .125}
    mix = portfolio(us, W)
    out = {"us": {}}
    obs = gap_p(mix.to_frame(), us[["nasdaq"]])
    out["us"] = {"sharpe_mix": float(sh(mix)), "sharpe_nasdaq": float(sh(us.nasdaq)), "gap_low_high_p": obs}
    for n, s in (("1972-1986", slice("1972-01", "1986-12")), ("1987-2000", slice("1987-01", CUT))):
        out["us"][n] = [float(sh(mix.loc[s])), float(sh(us.nasdaq.loc[s]))]
    k = float(us.nasdaq.std() / mix.std())
    out["us"] |= {"leverage": k, "levered": growth(portfolio(us, W, k), rf), "nasdaq": growth(us.nasdaq, rf), "unlevered": growth(mix, rf)}

    def abroad(table: dict, lo: str, hi: str) -> dict:
        a, b = {}, {}
        for m, e in table.items():
            r = pd.DataFrame({"idx": e, "bond": d.bond, "gold": d.gold}).loc[lo:hi].dropna()
            a[m], b[m] = portfolio(r, {"idx": .625, "bond": .125, "gold": .125}), r.idx
        A, B = pd.DataFrame(a), pd.DataFrame(b)
        rows = {m: [round(float(sh(A[m].dropna())), 2), round(float(sh(B[m].dropna())), 2), str(A[m].dropna().index[0])] for m in A}
        return {"markets": rows, "better": sum(float(sh(A[m].dropna())) > float(sh(B[m].dropna())) for m in A), "gap_low_high_p": gap_p(A, B, 4000)}

    out["new_markets"] = abroad({m: excess_index(f"new-{m}", r, dy) for m, (r, dy) in NEW.items()}, "2000-09", "2026-11")
    out["before_2000"] = abroad({m: excess_index(f, r, dy) for m, (f, r, dy) in OLD.items()}, "1972-01", CUT)
    u = out["us"]
    checks = [obs[0] > 0 and obs[3] < .05, all(a > b for a, b in (u["1972-1986"], u["1987-2000"])),
              out["new_markets"]["better"] >= 10 and out["new_markets"]["gap_low_high_p"][0] > 0 and out["new_markets"]["gap_low_high_p"][3] < .05,
              out["before_2000"]["better"] >= 5, u["levered"][0] >= u["nasdaq"][0]]
    out |= {"checks": [bool(c) for c in checks], "verdict": "reliable" if all(checks) else "not reliable"}
    print(json.dumps(out, indent=1, default=float))
    (Path(__file__).parent / "mix.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
