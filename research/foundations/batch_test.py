"""The batch of twelve published rules in PLAN4.md.

    python research/foundations/batch_test.py
"""
from __future__ import annotations

import io
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import mix_test as M
from fetch_foreign import OUT, get

TRIES, END, BPS = 24, "2026-10", 5e-4
BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"


def french(name: str) -> pd.DataFrame:
    """First monthly table of a Ken French file, as fractions."""
    p = OUT / f"{name}.csv"
    if not p.exists():
        z = zipfile.ZipFile(io.BytesIO(get(f"{BASE}{name}_CSV.zip")))
        p.write_text(z.read(z.namelist()[0]).decode("latin1"))
    lines = p.read_text().splitlines()
    i = next(k for k, s in enumerate(lines) if re.match(r"^\s*\d{6}\s*,", s))
    head = [c.strip() for c in lines[i - 1].split(",")[1:]]
    rows = []
    for s in lines[i:]:
        if not re.match(r"^\s*\d{6}\s*,", s):
            break
        rows.append([c.strip() for c in s.split(",")])
    d = pd.DataFrame([r[1:] for r in rows], columns=head, index=pd.PeriodIndex([f"{r[0][:4]}-{r[0][4:]}" for r in rows], freq="M")).astype(float)
    return d.where(d > -99) / 100


def monthly(x: pd.Series) -> pd.Series:
    return (1 + x).groupby(x.index.to_period("M")).prod() - 1


def timed(r: pd.Series, w: pd.Series, rf: pd.Series, cost: float) -> pd.Series:
    """Monthly return after cash of holding w (known the day before) in the index, the rest in T-bills."""
    day = rf.reindex(r.index.to_period("M")).to_numpy() / pd.Series(1, index=r.index).groupby(r.index.to_period("M")).transform("size")
    lend = np.where(w > 1, (w - 1) * M.SPREAD / 252, 0)
    x = w * r + (1 - w) * day - lend - w.diff().abs().fillna(0) * BPS * cost
    return (monthly(x) - rf).dropna()


def sharpe(x) -> float:
    return float(np.mean(x) / np.std(x) * 12 ** .5)


def draws(x: pd.DataFrame, n: int = 10000, block: int = 12) -> np.ndarray:
    a, T, rng, out = x.to_numpy(), len(x), np.random.default_rng(4), []
    for _ in range(n):
        k = (rng.integers(0, T, -(-T // block))[:, None] + np.arange(block)).ravel()[:T] % T
        out.append(M.sh(a[k]))
    return np.array(out)


def holm(p: list[float]) -> list[float]:
    out, top = [0.0] * len(p), 0.0
    for i, j in enumerate(np.argsort(p)):
        top = max(top, min(1.0, p[j] * (TRIES - i)))
        out[j] = top
    return out


def rules(cost: float) -> dict[str, tuple[pd.Series, str]]:
    f5, mom = french("F-F_Research_Data_5_Factors_2x3"), french("F-F_Momentum_Factor")["Mom"]
    rf = french("F-F_Research_Data_Factors")["RF"] if (OUT / "F-F_Research_Data_Factors.csv").exists() else M.legs()[1]
    ix = pd.read_parquet(OUT / "new-Nasdaq.parquet")["close"].pct_change() + .01 / 252
    q = pd.read_parquet(OUT / "us-QQQ.parquet")["adj"].pct_change()
    r = pd.concat([ix.loc[:"1999-03-31"], q.loc["1999-04-01":]]).dropna().loc[:"2026-10-31"]
    nas = (monthly(r) - rf).dropna()
    per = r.index.to_period("M")
    day = pd.Series(1, index=r.index).groupby(per).cumsum()
    left = pd.Series(1, index=r.index)[::-1].groupby(per[::-1]).cumsum()[::-1]
    level = (1 + r).cumprod()
    var = r.groupby(per).var()
    size = (var.expanding(60).mean() / var).shift(1).clip(upper=1.5)
    above = (level > level.rolling(200).mean()).astype(float).shift(2).fillna(0)
    prior, book, prof = (french(f"6_Portfolios_{k}") for k in ("ME_Prior_12_2", "2x3", "ME_OP_2x3"))
    calm = french("Portfolios_Formed_on_VAR")["Lo 20"]
    ind = french("49_Industry_Portfolios")
    past = (1 + ind).rolling(6).apply(np.prod, raw=True).shift(1)
    top = ind.where(past.rank(axis=1, ascending=False) <= 10).mean(axis=1)
    less = lambda x, c: (x - rf - c * cost / 12).dropna()
    plus = lambda x, c: (nas + .5 * x - c * cost / 12).dropna()
    return {
        "nasdaq": (nas, "1989-01"),
        "turn of the month": (timed(r, ((day <= 3) | (left == 1)).astype(float), rf, cost), "1989-01"),
        "winter only": (timed(r, pd.Series(np.isin(r.index.month, [11, 12, 1, 2, 3, 4]).astype(float), index=r.index), rf, cost), "2003-01"),
        "200-day average": (timed(r, above, rf, cost), "1993-01"),
        "volatility-managed": (timed(r, pd.Series(size.reindex(per).to_numpy(), index=r.index).fillna(0), rf, cost), "2018-01"),
        "big winners": (less(prior["BIG HiPRIOR"], .006), "1994-01"),
        "big cheap": (less(book["BIG HiBM"], .002), "1993-01"),
        "big profitable": (less(prof["BIG HiOP"], .002), "2014-01"),
        "calm stocks": (less(calm, .006), "2007-01"),
        "industry momentum": (less(top, .010), "2000-01"),
        "nasdaq + momentum": (plus(mom, .010), "1994-01"),
        "nasdaq + profitability": (plus(f5["RMW"], .004), "2014-01"),
        "nasdaq + value and momentum": (plus((f5["HML"] + mom) / 2, .007), "2014-01"),
    }


def drawdown(x: pd.Series, rf: pd.Series) -> tuple[float, float]:
    return M.growth(x, rf)


def stable(x: pd.Series) -> tuple[list[float], float]:
    h = len(x) // 2
    roll = [sharpe(x.iloc[i:i + 60]) for i in range(len(x) - 59)]
    return [sharpe(x), sharpe(x.iloc[:h]), sharpe(x.iloc[h:])], float(np.mean(np.array(roll) > 0))


def main() -> None:
    R, R2, rf = rules(1), rules(2), M.legs()[1]
    nas = R.pop("nasdaq")[0]
    R2.pop("nasdaq")
    d, _ = M.legs()
    pp = M.portfolio(d[["mkt", "bond", "gold"]].loc["2000-09":END], {"mkt": .25, "bond": .25, "gold": .25})
    R["(permanent portfolio, seen before)"] = R2["(permanent portfolio, seen before)"] = (pp, "2000-09")
    rows = []
    for name, (x, start) in R.items():
        x, y = x.loc[start:END], R2[name][0].loc[start:END]
        n = nas.reindex(x.index)
        assert n.notna().all() and len(x) == len(pd.period_range(start, END, freq="M")), (name, len(x))
        b = draws(pd.DataFrame({"x": x, "n": n}))
        gap, db = sharpe(x) - sharpe(n), b[:, 0] - b[:, 1]
        s, pos = stable(x)
        s2, pos2 = stable(y)
        h = len(x) // 2
        g, dd = drawdown(x, rf)
        gn, ddn = drawdown(n, rf)
        rows.append({"rule": name, "from": start, "sharpe": s[0], "nasdaq": sharpe(n), "gap": gap, "p_gap": float((db - db.mean() >= gap).mean()),
                     "detectable": float(2.9 * db.std()), "gap_h1": s[1] - sharpe(n.iloc[:h]), "gap_h2": s[2] - sharpe(n.iloc[h:]), "gap_2x_cost": s2[0] - sharpe(n),
                     "p_pos": float((b[:, 0] - b[:, 0].mean() >= s[0]).mean()), "h1": s[1], "h2": s[2], "5y_positive": pos,
                     "cagr": g, "dd": dd, "nasdaq_cagr": gn, "nasdaq_dd": ddn, "s2": s2, "pos2": pos2})
    new = [r for r in rows if not r["rule"].startswith("(")]
    for key in ("p_gap", "p_pos"):
        for r, p in zip(new, holm([r[key] for r in new])):
            r[key + "_holm"] = p
    for r in rows:
        r["beats"] = [r.get("p_gap_holm", 1) < .05 and r["gap"] > 0, r["gap_h1"] > 0 and r["gap_h2"] > 0, r["gap_2x_cost"] > 0]
        ok = lambda s: s[0] >= .5 and min(s[1:]) >= .3
        r["stable"] = [r.get("p_pos_holm", min(1, r["p_pos"] * TRIES)) < .05, ok([r["sharpe"], r["h1"], r["h2"]]), r["5y_positive"] >= .95, r["dd"] >= r["nasdaq_dd"] / 2,
                       ok(r["s2"]) and r["pos2"] >= .95]
        r["verdict"] = " ".join(v for v, c in (("BEATS", r["beats"]), ("STABLE", r["stable"])) if all(c)) or "-"
    t = pd.DataFrame(rows)
    mark = lambda c: "".join("y" if v else "n" for v in c)
    t["beats"], t["stable"] = t["beats"].map(mark), t["stable"].map(mark)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(t[["rule", "from", "sharpe", "nasdaq", "gap", "p_gap", "p_gap_holm", "detectable", "gap_h1", "gap_h2", "beats"]].round(3).to_string(index=False), "\n")
    print(t[["rule", "sharpe", "p_pos", "p_pos_holm", "h1", "h2", "5y_positive", "cagr", "dd", "nasdaq_cagr", "nasdaq_dd", "stable", "verdict"]].round(3).to_string(index=False))
    (Path(__file__).parent / "batch.json").write_text(json.dumps(rows, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
