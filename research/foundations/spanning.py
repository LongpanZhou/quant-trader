"""What does each strategy's return rest on?

Each published curve (2016-01-04 to the research freeze) is regressed on simple, well-known rules with
textbook settings that were never tuned here:

  QQQ, TQQQ   market exposure
  TREND       TQQQ while QQQ closed above its 200-day average, else T-bills (Faber 2007; Gayed & Bilello 2016)
  VOL         TQQQ scaled to a 40% volatility target, 20-day window, at most 1x (Moreira & Muir 2017)

Signals use the close, trades fill at the next open, 1 bp a side. The intercept is what the strategy adds beyond
those rules. t uses Newey-West errors with 20 lags. The published curves were picked on part of this window, so a
positive intercept is flattered; a zero one is not.

    python research/foundations/spanning.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web" / "public" / "data"


def daily(sym: str) -> pd.DataFrame:
    d = pd.read_parquet(ROOT / "data" / "intraday-hf" / f"{sym}-1d-yahoo.parquet")
    d.index = pd.to_datetime(d["date"])
    k = d["adjclose"] / d["close"]
    return pd.DataFrame({"o": d["open"] * k, "c": d["adjclose"]}).astype(float)


def fund(w: pd.Series, risky: pd.DataFrame, cash: pd.DataFrame, bps: float = 1.0) -> pd.Series:
    """Daily return of holding `w` (decided at the close) in `risky` from the next open, the rest in cash."""
    new, old = w.shift(1).fillna(0.0), w.shift(2).fillna(0.0)
    night = old * (risky.o / risky.c.shift() - 1) + (1 - old) * (cash.o / cash.c.shift() - 1)
    day = new * (risky.c / risky.o - 1) + (1 - new) * (cash.c / cash.o - 1)
    return (1 + night) * (1 + day) - 1 - 2 * (new - old).abs() * bps / 1e4


def ols(y: np.ndarray, x: np.ndarray, lags: int = 20):
    x = np.column_stack([np.ones(len(y)), x])
    inv = np.linalg.inv(x.T @ x)
    b = inv @ x.T @ y
    e = y - x @ b
    g = x * e[:, None]
    s = g.T @ g
    for k in range(1, lags + 1):
        m = g[k:].T @ g[:-k]
        s += (1 - k / (lags + 1)) * (m + m.T)
    return b, b / np.sqrt(np.diag(inv @ s @ inv)), 1 - e.var() / y.var()


def main() -> None:
    q, t, b = daily("QQQ"), daily("TQQQ"), daily("BIL")
    vol = np.log(t.c).diff().rolling(20).std() * 252 ** 0.5
    base = pd.DataFrame({
        "QQQ": q.c.pct_change(), "TQQQ": t.c.pct_change(),
        "TREND": fund((q.c > q.c.rolling(200).mean()).astype(float), t, b),
        "VOL": fund((0.40 / vol).clip(upper=1).fillna(0), t, b)})
    rf = b.c.pct_change()
    a = json.loads((WEB / "compare" / "all.json").read_text(encoding="utf-8"))
    idx = pd.to_datetime(a["dates"])
    x = base.sub(rf, axis=0).reindex(idx).iloc[1:]
    sharpe = lambda r: float(r.mean() / r.std() * 252 ** 0.5)
    print("textbook rules:", {k: round(sharpe(x[k]), 2) for k in x})
    screen = json.loads((ROOT / "research" / "strategies" / "SCREEN.json").read_text(encoding="utf-8"))["strategies"]
    rows = []
    for s in a["series"]:
        if s["id"] in ("qqq", "tqqq"):
            continue
        y = pd.Series(s["values"], index=idx, dtype=float).pct_change().iloc[1:] - rf.reindex(idx).iloc[1:]
        ok = y.notna() & x.notna().all(axis=1)
        coef, tv, r2 = ols(y[ok].to_numpy(), x[ok].to_numpy())
        new = ok & (y.index >= "2024-01-01")
        _, tn, _ = ols(y[new].to_numpy(), x[new].to_numpy())
        rows.append({"slug": s["id"], "archived": screen[s["id"]]["archived"], "sharpe": round(sharpe(y[ok]), 2),
                     "alpha": round(coef[0] * 252, 4), "t": round(tv[0], 2), "t_2024": round(tn[0], 2), "r2": round(r2, 2),
                     **{f"b_{k}": round(v, 2) for k, v in zip(x.columns, coef[1:])}})
    rows.sort(key=lambda r: (r["archived"], -r["t"]))
    print(pd.DataFrame(rows).to_string(index=False))
    (Path(__file__).parent / "spanning.json").write_text(json.dumps(
        {"window": [a["dates"][0], a["dates"][-1]], "textbook_sharpe": {k: round(sharpe(x[k]), 3) for k in x}, "rows": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
