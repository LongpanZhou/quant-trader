"""Four published rules scored after their publication. Rules and bar: PLAN2.md.

    python research/foundations/published_rules.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import foreign_test as F
from fetch_foreign import OUT, yahoo
from foundations_stats import norm_sf, ols

HERE = Path(__file__).resolve().parent
END = "2026-12-30"
SPREAD = 0.0080
FUNDS = "VFINX VGTSX VFITX VUSTX VWESX VGSIX DBC GC=F GLD QQQ SPY EFA EEM IEF TLT UUP SSO UBT UGL BIL ^IRX".split()


def prices() -> pd.DataFrame:
    out = {}
    for s in FUNDS:
        p = OUT / f"us-{s.strip('^').replace('=', '')}.parquet"
        if not p.exists():
            yahoo(s).to_parquet(p)
        out[s] = pd.read_parquet(p)["adj"]
    d = pd.DataFrame(out)
    return d[d["VFINX"].notna() & (d.index <= END)]


def backtest(r: pd.DataFrame, target: pd.DataFrame, rf: pd.Series, bps: float, scale: float = 1.0) -> pd.Series:
    """Daily return after cash. `target`: weights by signal date, traded at the next session's close, then left to drift.
    Cash earns the T-bill rate; net borrowing and shorts cost SPREAD a year on top."""
    r = r.fillna(0.0)
    t = (target.reindex(r.index).shift(1) * scale).to_numpy()
    R, cash = r.to_numpy(), rf.to_numpy()
    days = pd.Series(r.index).diff().dt.days.fillna(1).to_numpy()
    w, out = np.zeros(R.shape[1]), np.zeros(len(R))
    for i in range(len(R)):
        free = 1 - w.sum()
        fee = (max(-free, 0) + np.clip(-w, 0, None).sum()) * SPREAD * days[i] / 365
        g = float(w @ R[i]) + free * cash[i] - fee
        w = w * (1 + R[i]) / (1 + g)
        if np.isfinite(t[i]).all():
            g -= np.abs(t[i] - w).sum() * bps / 1e4
            w = t[i].copy()
        out[i] = g - cash[i]
    return pd.Series(out, index=r.index)


def rules(p: pd.DataFrame, rf: pd.Series, stock: pd.Series | None = None) -> dict[str, tuple[pd.DataFrame, pd.DataFrame, str]]:
    """name: (daily returns, target weights by signal date, first scored day). `stock` replaces US stocks."""
    x = p.copy()
    gold = x["GC=F"].ffill().pct_change() - 0.0040 / 252
    r = x.ffill().pct_change()
    r["gold"] = gold.where(x["GLD"].shift().isna(), r["GLD"])
    r["us"] = r["VFINX"] if stock is None else stock.reindex(r.index).fillna(0.0) + rf
    r["world"] = (r["us"] + r["VGTSX"]) / 2
    idx = (1 + r.fillna(0)).cumprod().where(r.notna())
    ends = pd.Series(r.index, index=r.index).groupby(r.index.to_period("M")).last()
    m = idx.loc[ends]
    cash_m = (1 + rf).cumprod().loc[ends]
    out = {}

    a = ["us", "VUSTX", "gold"]
    first = m.index[m.index >= "2000-08-31"]
    yearly = [first[0]] + [d for d in first[1:] if d.month == 12]
    out["Permanent portfolio"] = (r[a], pd.DataFrame(0.25, index=yearly, columns=a), "2000-09-05")

    a = ["us", "VGTSX", "VFITX", "DBC", "VGSIX"]
    out["GTAA"] = (r[a], ((m[a] > m[a].rolling(10).mean()) * 0.2).loc["2007-04":], "2007-06-01")

    a = ["world", "VFITX", "VWESX", "DBC"]
    ex = m[a].pct_change().sub(cash_m.pct_change(), axis=0)
    inv = 1 / ex.rolling(36).std().shift(1)
    out["Risk parity"] = (r[a], inv.div(inv.sum(axis=1), axis=0).loc["2011-12":], "2012-02-01")

    a = ["SPY", "QQQ", "EFA", "EEM", "IEF", "TLT", "GLD", "DBC", "UUP"]
    vol = r[a].ewm(com=60).std() * 261 ** 0.5
    sign = np.sign(m[a].pct_change(12).sub(cash_m.pct_change(12), axis=0))
    out["Time-series momentum"] = (r[a], (sign * 0.40 / vol.loc[ends] / len(a)).loc["2012-04":], "2012-06-01")
    return out


def sharpe(x) -> float:
    return float(np.mean(x) / np.std(x) * 252 ** 0.5)


def growth(x: pd.Series, rf: pd.Series) -> tuple[float, float]:
    e = (1 + x + rf.reindex(x.index)).cumprod()
    return float(e.iloc[-1] ** (365.25 / (x.index[-1] - x.index[0]).days) - 1), float((e / np.maximum(e.cummax(), 1) - 1).min())


def main() -> None:
    p = prices()
    days = pd.Series(p.index, index=p.index).diff().dt.days
    rf = (p["^IRX"].ffill().shift(1).clip(lower=0) / 100 * days / 365).fillna(0.0)
    qqq = (p["QQQ"].ffill().pct_change() - rf)
    foreign = {}
    for name in F.MARKETS:
        d = F.load(name)
        foreign[name] = (d.c.pct_change() - d.cash).dropna()
    rows, curves = [], {}
    for name, (r, t, start) in rules(p, rf).items():
        x = backtest(r, t, rf, 5).loc[start:]
        q = qqq.loc[start:]
        coef, tv, r2 = ols(x.to_numpy(), q.to_numpy()[:, None])
        mid = x.index[len(x) // 2]
        k = float(q.std() / x.std())
        lev = backtest(r, t, rf, 5, k).loc[start:]
        row = {"rule": name, "from": start, "sharpe": sharpe(x), "qqq_sharpe": sharpe(q), "alpha": coef[0] * 252, "beta": coef[1],
               "t": tv[0], "p": norm_sf(tv[0]), "halves": str(mid.date())}
        for h, s in (("h1", slice(None, mid)), ("h2", slice(mid, None))):
            row |= {f"alpha_{h}": ols(x[s].to_numpy(), q[s].to_numpy()[:, None])[0][0] * 252, f"sharpe_{h}": sharpe(x[s]), f"qqq_{h}": sharpe(q[s])}
        row["cagr"], row["dd"] = growth(x, rf)
        row["leverage"] = k
        row["lev_sharpe"] = sharpe(lev)
        row["lev_cagr"], row["lev_dd"] = growth(lev, rf)
        row["qqq_cagr"], row["qqq_dd"] = growth(q, rf)
        row["sharpe_20bp"] = sharpe(backtest(r, t, rf, 20).loc[start:])
        if name != "Time-series momentum":
            abroad = {}
            for mk, s in foreign.items():
                rr, tt, _ = rules(p, rf, s)[name]
                y = backtest(rr, tt, rf, 5)
                day = max(pd.Timestamp(start), s.index[0] + pd.Timedelta(days=400))
                abroad[mk] = (round(sharpe(y.loc[day:]), 2), round(sharpe(s.loc[day:]), 2))
            row["abroad"], row["abroad_better"] = abroad, sum(a > b for a, b in abroad.values())
        rows.append(row)
        curves[name] = x
    for row, ph in zip(rows, F.holm([r["p"] for r in rows])):
        row["p_holm"] = ph
        checks = [row["alpha"] > 0 and ph < .05, row["sharpe"] > row["qqq_sharpe"], row["alpha_h1"] > 0 and row["alpha_h2"] > 0,
                  row["lev_cagr"] >= row["qqq_cagr"], row.get("abroad_better", 10) >= 7]
        row["checks"] = checks
        row["verdict"] = "reliable" if all(checks) else "not reliable"
    for row in rows:
        print("\n" + row["rule"], "->", row["verdict"], row["checks"])
        print("  ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items() if k not in ("rule", "verdict", "checks")})

    a = ["SSO", "UBT", "UGL", "BIL"]
    r = p[a].ffill().pct_change()
    ends = [d for d in pd.Series(r.index, index=r.index).groupby(r.index.year).last() if d.year >= 2010]
    t = pd.DataFrame(0.25, index=[pd.Timestamp("2010-01-29"), *ends], columns=a)
    x = backtest(r, t, rf, 5).loc["2010-02-02":]
    q = qqq.loc["2010-02-02":]
    real = {"sharpe": sharpe(x), "qqq_sharpe": sharpe(q), **dict(zip(("cagr", "dd"), growth(x, rf))), **dict(zip(("qqq_cagr", "qqq_dd"), growth(q, rf)))}
    print("\n2x permanent portfolio, real funds since 2010", {k: round(v, 3) for k, v in real.items()})
    (HERE / "published.json").write_text(json.dumps({"end": END, "rules": rows, "real_2x": real}, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
