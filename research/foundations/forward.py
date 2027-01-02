"""Part C of PLAN5.md: seven frozen rules on days after the freeze. Safe to look at every day.

    python research/foundations/forward.py              # score the sessions so far
    python research/foundations/forward.py --calibrate  # false-pass rate and time needed, from reshuffled past returns
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from overfit import ROOT, library

HERE = Path(__file__).resolve().parent
START = "2027-01-01"
RULES = ["vol-scaled-crash-stop", "fomc-opex-window", "family-crypto-risk-appetite", "family-rebalance-flow", "fast-trend-vol", "relative-value-tqqq", "200-day average on QQQ"]
PASS, DROP = 20 * len(RULES), 20
RHO = 1000.0  # where the test is sharpest, in units of accumulated variance (several years)
FROZEN = HERE / "forward_frozen.json"


def evidence(d: np.ndarray, sign: int = 1) -> np.ndarray:
    """Running evidence that the mean of d is above zero (sign=1) or below it (-1). Under no gap it exceeds k with probability of about 1/k at most, however often it is read."""
    from math import sqrt
    s, v = sign * np.cumsum(d, axis=-1), np.cumsum(d ** 2, axis=-1)
    z = s / np.sqrt(v + RHO)
    t = 1 / (1 + .2316419 * np.abs(z))  # normal distribution function, Abramowitz & Stegun 26.2.17
    tail = np.exp(-z * z / 2) / sqrt(2 * np.pi) * t * (.319381530 + t * (-.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    return 2 * np.sqrt(RHO / (v + RHO)) * np.exp(z * z / 2) * np.where(z >= 0, 1 - tail, tail)


def returns(end: str = "2100-01-01") -> pd.DataFrame:
    d, rf = library(end)
    q = (1 + d["qqq"]).cumprod()
    p = pd.read_parquet(ROOT / "data/intraday-hf/QQQ-1d-yahoo.parquet")
    c = pd.Series(p.adjclose.to_numpy(float), index=pd.to_datetime(p.date)).reindex(d.index.union(pd.to_datetime(p.date))).ffill()
    w = (c > c.rolling(200).mean()).astype(float).shift(2).reindex(d.index).fillna(0)
    d["200-day average on QQQ"] = w * d["qqq"] + (1 - w) * rf - w.diff().abs().fillna(0) * 5e-4
    assert q.notna().all()
    return d[[*RULES, "qqq"]].sub(rf, axis=0)


def code_hash(rule: str) -> str:
    files = sorted((ROOT / "research/strategies" / rule).glob("*strategy.py")) or [Path(__file__)]
    return hashlib.sha256(b"".join(f.read_bytes().replace(b"\r\n", b"\n") for f in files)).hexdigest()[:16]


def calibrate() -> None:
    x = returns("2026-12-31").fillna(0)
    z = (x / x.std()).to_numpy()
    d = z[:, :-1] - z[:, -1:]
    d = d - d.mean(0)
    rng, T, n, block = np.random.default_rng(5), 2520, 2000, 20
    first = {g: [] for g in (0, .3, .5, .8)}
    dropped = []
    for _ in range(n):
        k = (rng.integers(0, len(d), T // block)[:, None] + np.arange(block)).ravel() % len(d)
        for g in first:
            e = evidence((d[k] + g / 252 ** .5).T)
            hit = e >= PASS
            first[g].append(np.where(hit.any(1), hit.argmax(1) + 1, 10 ** 9))
        dropped.append((evidence(d[k].T, -1) >= DROP).any(1))
    out = {"family_false_pass_10y": float((np.array(first[0]) < 10 ** 9).any(1).mean()), "false_drop_10y_per_rule": float(np.mean(dropped))}
    for g in (.3, .5, .8):
        t = np.array(first[g])
        out[f"gap {g}"] = {r: {"found_in_5y": float((t[:, i] <= 1260).mean()), "found_in_10y": float((t[:, i] < 10 ** 9).mean()),
                               "median_years": round(float(np.median(t[:, i])) / 252, 1) if np.median(t[:, i]) < 10 ** 9 else None} for i, r in enumerate(RULES)}
    print(json.dumps(out, indent=1))
    (HERE / "forward_calibration.json").write_text(json.dumps(out, indent=1) + "\n")


def main() -> None:
    x = returns()
    if not FROZEN.exists():
        past = x.loc[:"2026-12-31"]
        FROZEN.write_text(json.dumps({"start": START, "rules": {r: {"volatility": float(past[r].std()), "code": code_hash(r)} for r in RULES}, "qqq_volatility": float(past.qqq.std())}, indent=1) + "\n")
    f = json.loads(FROZEN.read_text())
    new = x.loc[f["start"]:]
    print(f"{len(new)} sessions since {f['start']}. Pass at {PASS}, drop at {DROP}.")
    for r in RULES:
        if code_hash(r) != f["rules"][r]["code"]:
            print(f"  {r:30s} its code changed after the freeze: start it again")
            continue
        d = (new[r] / f["rules"][r]["volatility"] - new.qqq / f["qqq_volatility"]).dropna().to_numpy()
        if not len(d):
            print(f"  {r:30s} no sessions yet")
            continue
        up, down = evidence(d).max(), evidence(d, -1).max()
        print(f"  {r:30s} Sharpe gap so far {d.mean() * 252 ** .5:+.2f}  evidence better {up:.2f}, worse {down:.2f}  {'PASS' if up >= PASS else 'DROP' if down >= DROP else 'undecided'}")


if __name__ == "__main__":
    calibrate() if "--calibrate" in sys.argv else main()
