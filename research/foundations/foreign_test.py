"""The foreign-market test described in PLAN.md.

    python research/foundations/fetch_foreign.py && python research/foundations/foreign_test.py
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

import daily_sim as S
from fetch_foreign import OUT, get

HERE = Path(__file__).resolve().parent
END, WARM, BLOCK, DRAWS = "2026-12-30", 260, 63, 5000
# market: file, first year, dividend yield to add, cash rate (file, FRED id or a number)
MARKETS = {
    "China": ("index-China", 1999, .020, "rate-China"), "China growth": ("fund-China-growth", 2012, 0, "rate-China"),
    "Japan": ("index-Japan", 2000, .016, "IRSTCI01JPM156N"), "Korea": ("index-Korea", 1997, .017, "rate-Korea"),
    "Taiwan": ("index-Taiwan", 1998, .035, .015), "Hong Kong": ("index-Hong-Kong", 1992, .032, "TB3MS"),
    "Germany": ("index-Germany", 2004, 0, "rate-Germany"), "UK": ("fund-UK", 2009, 0, "rate-UK"),
    "India": ("index-India", 2011, .013, "IRSTCI01INM156N"), "Australia": ("fund-Australia", 2009, 0, "rate-Australia"),
}
TESTS = ["ratio-froth", "family-regime-switch", "family-short-reversal", "nasdaq-leveraged-trend", "vol-scaled-crash-stop",
         "trend", "volatility target"]
PARTS = [("trend + stop", "trend"), ("trend + froth switch", "trend"), ("vol-scaled-crash-stop", "vol-scaled, no stop")]


def load(name: str) -> pd.DataFrame:
    file, year, dy, rate = MARKETS[name]
    d = pd.read_parquet(OUT / f"{file}.parquet")
    d = d[(d.index >= f"{year}-01-01") & (d.index <= END)]
    k = d.adj / d.close * np.exp(dy * np.arange(len(d)) / 250)
    px = pd.DataFrame({"o": d.open * k, "h": d.high * k, "l": d.low * k, "c": d.close * k})
    if isinstance(rate, float):
        r = pd.Series([rate], index=[pd.Timestamp("1990-01-01")])
    else:
        src = OUT / f"{rate}.csv"
        if not src.exists():
            f = pd.read_csv(io.BytesIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={rate}")))
            f.columns = ["date", "rate"]
            f[pd.to_numeric(f.rate, errors="coerce").notna()].to_csv(src, index=False)
        f = pd.read_csv(src)
        r = pd.Series(f.rate.astype(float).to_numpy() / 100, index=pd.to_datetime(f.date) + pd.DateOffset(months=1))
    return S.market(px, r)


def block_sums(x: np.ndarray, starts: np.ndarray) -> np.ndarray:
    c = np.vstack([np.zeros(x.shape[1]), np.cumsum(np.vstack([x, x[:BLOCK]]), axis=0)])
    return (c[starts + BLOCK] - c[starts]).sum(axis=1)


def boot_sharpe(x: np.ndarray, starts: np.ndarray) -> np.ndarray:
    """x: days x markets with nan. Returns draws x markets."""
    ok = np.isfinite(x)
    z = np.where(ok, x, 0.0)
    n, a, b = (block_sums(v, starts) for v in (ok.astype(float), z, z * z))
    m = a / n
    return m / np.sqrt(b / n - m * m) * 252 ** 0.5


def holm(p: list[float]) -> list[float]:
    order, out, top = np.argsort(p), [0.0] * len(p), 0.0
    for i, j in enumerate(order):
        top = max(top, min(1.0, p[j] * (len(p) - i)))
        out[j] = round(top, 4)
    return out


def returns(bps: float, gap: float) -> dict[str, pd.DataFrame]:
    out: dict[str, dict] = {k: {} for k in S.RULES}
    for name in MARKETS:
        d = load(name)
        for k, rule in S.RULES.items():
            out[k][name] = (S.simulate(d, *rule(d), bps=bps, gap=gap) - d.cash).iloc[WARM:]
    return {k: pd.DataFrame(v).sort_index() for k, v in out.items()}


def main() -> None:
    R, H = returns(5, .0005), returns(10, .0020)
    n = len(R["hold"])
    starts = np.random.default_rng(1).integers(0, n, (DRAWS, int(np.ceil(n / BLOCK))))
    sh = {k: np.array([S.sharpe(v[m].dropna()) for m in MARKETS]) for k, v in R.items()}
    bs = {k: boot_sharpe(v.to_numpy(), starts) for k, v in R.items()}
    hard = {k: np.array([S.sharpe(v[m].dropna()) for m in MARKETS]) for k, v in H.items()}

    def score(a: str, b: str) -> dict:
        diff = sh[a] - sh[b]
        draws = (bs[a] - bs[b]).mean(axis=1)
        obs = diff.mean()
        return {"rule": a, "against": b, "score": round(float(obs), 3), "low95": round(float(2 * obs - np.quantile(draws, .975)), 3),
                "high95": round(float(2 * obs - np.quantile(draws, .025)), 3), "p": float((draws - draws.mean() >= obs).mean()),
                "better_in": int((diff > 0).sum()), "score_hard_costs": round(float((hard[a] - hard[b]).mean()), 3)}

    def verdicts(rows: list[dict]) -> list[dict]:
        for r, p in zip(rows, holm([r["p"] for r in rows])):
            r["p_holm"] = p
            r["verdict"] = ("fails" if r["score"] <= 0 or r["better_in"] <= 4 else "passes" if p < .05 and r["better_in"] >= 7
                            and r["score_hard_costs"] > 0 else "undecided")
        return rows

    tests = verdicts([score(k, "hold") for k in TESTS])
    parts = verdicts([score(a, b) for a, b in PARTS])
    table = pd.DataFrame(sh, index=list(MARKETS)).T
    table["average"] = table.mean(axis=1)
    print(table.round(2).to_string(), "\n")
    print(pd.DataFrame(tests).to_string(index=False), "\n")
    print(pd.DataFrame(parts).to_string(index=False))
    (HERE / "foreign.json").write_text(json.dumps({
        "end": END, "start": {m: str(R["hold"][m].dropna().index[0].date()) for m in MARKETS},
        "sharpe": {k: {m: round(float(v), 3) for m, v in zip(MARKETS, row)} for k, row in sh.items()}, "tests": tests, "parts": parts}, indent=1) + "\n")


if __name__ == "__main__":
    main()
