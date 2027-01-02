"""The test in PLAN6.md: does the 200-day rule avoid large losses, or is it just out of the market more often?

    python research/foundations/drawdown_test.py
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
from batch_test import BASE
from fetch_foreign import OUT, get
from trend_abroad import OLD

COST, DRAWS = 10e-4, 5000
TABLE = OLD | {m: (f"new-{m}", r, dy) for m, (r, dy) in M.NEW.items()}


def french_daily(name: str) -> pd.DataFrame:
    p = OUT / f"{name}.csv"
    if not p.exists():
        z = zipfile.ZipFile(io.BytesIO(get(f"{BASE}{name}_CSV.zip")))
        p.write_text(z.read(z.namelist()[0]).decode("latin1"))
    lines = p.read_text().splitlines()
    day = re.compile(r"^\s*\d{8}\s*,")
    i = next(k for k, s in enumerate(lines) if day.match(s))
    j = next((k for k in range(i, len(lines)) if not day.match(lines[k])), len(lines))
    d = pd.read_csv(io.StringIO("\n".join(lines[i:j])), header=None, index_col=0)
    d.columns = [c.strip() for c in lines[i - 1].split(",")[1:]]
    d.index = pd.to_datetime(d.index.astype(str))
    return d.where(d > -99) / 100


def signal(r: np.ndarray, n: int) -> np.ndarray:
    """Share held on each day: 1 if the index closed above its n-day average two closes earlier (decided, then traded at the next close)."""
    s = pd.Series(np.cumprod(1 + r))
    return (s > s.rolling(n).mean()).astype(float).shift(2).fillna(0).to_numpy()


def net(r: np.ndarray, rf: np.ndarray, w: np.ndarray) -> np.ndarray:
    return w * r + (1 - w) * rf - np.abs(np.diff(w, prepend=w[0])) * COST


def worst(x: np.ndarray) -> float:
    e = np.cumprod(1 + x)
    return float((e / np.maximum(np.maximum.accumulate(e), 1) - 1).min())


def growth(x: np.ndarray, years: float) -> float:
    return float(np.prod(1 + x) ** (1 / years) - 1)


def sharpe(x: np.ndarray, rf: np.ndarray) -> float:
    return float((x - rf).mean() / (x - rf).std() * 252 ** .5)


def placebos(r: np.ndarray, rf: np.ndarray, w: np.ndarray, shares: np.ndarray) -> np.ndarray:
    """Worst drawdown with the pattern moved by each share of the history."""
    T = len(r)
    return np.array([worst(net(r, rf, np.roll(w, 250 + int(u * (T - 500))))) for u in shares])


def log_cut(r: np.ndarray, rf: np.ndarray, n: int = 200) -> float:
    """How much smaller the rule's worst drawdown is than the index's, in log wealth. The first 252 days only warm up."""
    w = fast_signal(r, n)[252:]
    return float(np.log1p(worst(net(r[252:], rf[252:], w))) - np.log1p(worst(r[252:])))


def fast_signal(r: np.ndarray, n: int) -> np.ndarray:
    s = np.exp(np.cumsum(np.log1p(r)))
    c = np.cumsum(s)
    up = np.zeros(len(s))
    up[n:] = s[n:] > (c[n:] - c[:-n]) / n
    return np.concatenate([[0, 0], up[:-2]])


def shuffle(T: int, rng, block: int = 20) -> np.ndarray:
    return (rng.integers(0, T, -(-T // block))[:, None] + np.arange(block)).ravel()[:T] % T


def foreign_panel() -> tuple[np.ndarray, np.ndarray]:
    """Daily returns and cash of the indexes that have data from 1999-08, on one calendar; a local holiday is a zero return."""
    r = {m: pd.read_parquet(OUT / f"{f}.parquet") for m, (f, _, _) in TABLE.items()}
    r = pd.DataFrame({m: (p["adj"] if TABLE[m][0].startswith("fund") else p["close"]).pct_change() + TABLE[m][2] / 250 for m, p in r.items()}).sort_index()
    r = r.loc[:, [r[m].first_valid_index() <= pd.Timestamp("1999-08-31") for m in r]].loc["1999-08-01":"2026-11-30"]
    r = r[r.notna().sum(axis=1) >= 5]
    c = {}
    for m in r:
        k = M.cash(TABLE[m][1])
        per = r.index.to_period("M")
        c[m] = np.full(len(r), k * 12 / 260) if isinstance(k, float) else k.reindex(pd.period_range(per[0], per[-1], freq="M")).ffill().bfill().reindex(per).to_numpy() * 12 / 260
    return r.fillna(0).to_numpy(), np.column_stack([c[m] for m in r])


def foreign() -> dict[str, tuple[np.ndarray, np.ndarray, float]]:
    out = {}
    for m, (f, rate, dy) in TABLE.items():
        p = pd.read_parquet(OUT / f"{f}.parquet")
        r = ((p["adj"] if f.startswith("fund") else p["close"]).pct_change() + dy / 250).loc["1992-01-01":"2026-11-30"].dropna()
        c, per = M.cash(rate), r.index.to_period("M")
        if not isinstance(c, float):
            r = r[per >= c.first_valid_index()]
            per = r.index.to_period("M")
            c = c.reindex(pd.period_range(per[0], per[-1], freq="M")).ffill().reindex(per).to_numpy()
        out[m] = (r.to_numpy(), np.broadcast_to(np.asarray(c) * 12 / 250, len(r)).astype(float), (r.index[-1] - r.index[0]).days / 365.25)
    return out


def main() -> None:
    f = french_daily("F-F_Research_Data_Factors_daily")
    rf = f["RF"]
    us = f["Mkt-RF"] + rf
    yrs = lambda ix: (ix[-1] - ix[0]).days / 365.25
    rng = np.random.default_rng(6)
    u = rng.random(DRAWS)
    out: dict = {"us": {}}
    R, C = us.to_numpy(), rf.to_numpy()
    eras = [("1927", "1959"), ("1960", "1992"), ("1993", "2026")]
    for n in (200, 100, 150, 250, 300):
        w = signal(R, n)
        keep = us.index >= "1927-07-01"
        r, c, w1 = R[keep], C[keep], w[keep]
        x = net(r, c, w1)
        s = pd.Series(x, index=us.index[keep])
        pl = placebos(r, c, w1, u[:500])
        cut = log_cut(R, C, n)
        draws = (shuffle(len(R), rng) for _ in range(DRAWS if n == 200 else 2000))
        null = np.array([log_cut(R[k], C[k], n) for k in draws])
        years = yrs(s.index)
        by = {f"{a}-{b}": [worst(s.loc[a:b].to_numpy()), worst(us[keep].loc[a:b].to_numpy())] for a, b in eras}
        out["us"][n] = {"drawdown": worst(x), "index_drawdown": worst(r), "placebo_median": float(np.median(pl)), "cut": cut, "cut_shuffled": float(np.median(null)), "better_than_shuffled": float((cut > null).mean()), "eras": by,
                        "growth": growth(x, years), "index_growth": growth(r, years), "sharpe": sharpe(x, c), "index_sharpe": sharpe(r, c), "in_market": float(w1.mean()),
                        "trades_a_year": float(np.abs(np.diff(w1)).sum() / years)}
        if n == 200:
            y = pd.DataFrame({"rule": s, "index": us[keep]}).groupby(s.index.year).apply(lambda v: (1 + v).prod() - 1)
            g = (y["rule"] - y["index"]).sort_values()
            out["years"] = {"cost_most": {int(k): [round(float(z), 2) for z in y.loc[k]] for k in g.index[:6]}, "helped_most": {int(k): [round(float(z), 2) for z in y.loc[k]] for k in g.index[-6:]},
                            "behind_in": int((g < -.005).sum()), "of": len(g)}

    d = french_daily("49_Industry_Portfolios_daily")
    rows = {}
    for k in d:
        v = d[k].dropna()
        v = v[v.index >= "1927-07-01"]
        c = rf.reindex(v.index).fillna(0).to_numpy()
        r = v.to_numpy()
        w = signal(r, 200)
        r, c, w = r[252:], c[252:], w[252:]
        x = net(r, c, w)
        rows[k] = [worst(x), worst(r), float(np.median(placebos(r, c, w, u[:200]))), growth(x, yrs(v.index[252:])), growth(r, yrs(v.index[252:])), sharpe(x, c), sharpe(r, c)]
    I = np.array(list(rows.values()))
    out["industries"] = {"n": len(I), "smaller_than_index": int((I[:, 0] > I[:, 1]).sum()), "smaller_than_placebo": int((I[:, 0] > I[:, 2]).sum()),
                         "average_drawdown_rule_index_placebo": I[:, :3].mean(0).tolist(), "average_growth": I[:, 3:5].mean(0).tolist(), "average_sharpe": I[:, 5:].mean(0).tolist(),
                         "higher_sharpe_in": int((I[:, 5] > I[:, 6]).sum())}

    dd, pl, gr, di = [], [], [], []
    for m, (r, c, years) in foreign().items():
        w = signal(r, 200)[252:]
        r, c, years = r[252:], c[252:], years - 1
        x = net(r, c, w)
        dd.append(worst(x))
        di.append(worst(r))
        pl.append(placebos(r, c, w, u[:500]))
        gr.append([growth(x, years), growth(r, years)])
    P = np.array(pl)
    FR, FC = foreign_panel()
    mean_cut = lambda k: float(np.mean([log_cut(FR[k, j], FC[k, j]) for j in range(FR.shape[1])]))
    cut = mean_cut(np.arange(len(FR)))
    null = np.array([mean_cut(shuffle(len(FR), rng)) for _ in range(DRAWS)])
    out["abroad"] = {"average_drawdown": float(np.mean(dd)), "index": float(np.mean(di)), "placebo_median": float(np.median(P.mean(0))), "panel": FR.shape[1], "cut": cut, "cut_shuffled": float(np.median(null)), "better_than_shuffled": float((cut > null).mean()),
                     "smaller_than_middle_placebo_in": int((np.array(dd) > np.median(P, axis=1)).sum()), "average_growth": np.mean(gr, axis=0).tolist()}

    A, B = out["us"], out["abroad"]
    eras_ok = lambda q: all(a > b for a, b in q["eras"].values())
    price = lambda q: q["growth"] >= q["index_growth"] - .02
    checks = [A[200]["better_than_shuffled"] >= .998, eras_ok(A[200]), out["industries"]["smaller_than_index"] >= 45 and out["industries"]["smaller_than_placebo"] >= 40,
              B["better_than_shuffled"] >= .998, price(A[200]) and B["average_growth"][0] >= B["average_growth"][1] - .02,
              all(A[n]["better_than_shuffled"] >= .95 and eras_ok(A[n]) and price(A[n]) for n in (100, 150, 250, 300))]
    out |= {"checks": [bool(c) for c in checks], "holds": bool(all(checks))}
    short = lambda o: {k: short(v) for k, v in o.items()} if isinstance(o, dict) else [short(v) for v in o] if isinstance(o, list) else round(o, 3) if isinstance(o, float) else o
    for k, v in out.items():
        print(k, json.dumps(short(v)) if k != "us" else "\n" + "\n".join(f"  {n}: {json.dumps(short(q))}" for n, q in v.items()))
    (Path(__file__).parent / "drawdown.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
