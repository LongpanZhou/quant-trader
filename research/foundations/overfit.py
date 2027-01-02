"""Part A of PLAN5.md: probability of backtest overfitting for the published library."""
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BLOCKS = 16


def library(end: str = "2026-10-23") -> tuple[pd.DataFrame, pd.Series]:
    """Daily returns of every published curve, QQQ and TQQQ, and the T-bill fund."""
    a = json.loads((ROOT / "web/public/data/compare/all.json").read_text(encoding="utf-8"))
    idx = pd.to_datetime(a["dates"])
    d = pd.DataFrame({s["id"]: pd.Series(s["values"], index=idx, dtype=float).pct_change() for s in a["series"]}).iloc[1:]
    b = pd.read_parquet(ROOT / "data/intraday-hf/BIL-1d-yahoo.parquet")
    rf = pd.Series(b.adjclose.to_numpy(float), index=pd.to_datetime(b.date)).pct_change().reindex(d.index).fillna(0)
    return d.loc[:end], rf.loc[:end]


def main() -> None:
    d, rf = library()
    x = d.sub(rf, axis=0).drop(columns="tqqq").fillna(0)
    names = [c for c in x if c != "qqq"]
    parts = np.array_split(x[[*names, "qqq"]].to_numpy(), BLOCKS)
    n, s, q = (np.array([f(p) for p in parts]) for f in (len, lambda p: p.sum(0), lambda p: (p ** 2).sum(0)))
    sh = lambda k: (s[k].sum(0) / n[k].sum()) / np.sqrt(q[k].sum(0) / n[k].sum() - (s[k].sum(0) / n[k].sum()) ** 2) * 252 ** .5
    low = worse = 0
    gaps, fall, picked = [], [], {}
    combos = list(combinations(range(BLOCKS), BLOCKS // 2))
    for c in combos:
        i, o = sh(list(c)), sh([k for k in range(BLOCKS) if k not in c])
        w = int(np.argmax(i[:-1]))
        picked[names[w]] = picked.get(names[w], 0) + 1
        low += (o[:-1] < o[w]).mean() < .5
        worse += o[w] <= o[-1]
        gaps.append(o[w] - o[-1])
        fall.append(i[w] - o[w])
    full = sh(list(range(BLOCKS)))
    v = full[:-1].std(ddof=1)
    N, g = len(names), 0.5772
    from statistics import NormalDist
    z = NormalDist().inv_cdf
    lucky = v * ((1 - g) * z(1 - 1 / N) + g * z(1 - 1 / (N * np.e)))
    out = {"strategies": N, "splits": len(combos), "pbo": low / len(combos), "winner_worse_than_qqq": worse / len(combos), "median_gap_to_qqq": float(np.median(gaps)),
           "median_fall_of_winner": float(np.median(fall)), "picked": dict(sorted(picked.items(), key=lambda t: -t[1])[:5]), "qqq_sharpe": float(full[-1]),
           "best_sharpe": float(full[:-1].max()), "median_sharpe": float(np.median(full[:-1])), "best_by_luck_above_average": float(lucky)}
    print(json.dumps(out, indent=1))
    (Path(__file__).parent / "overfit.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
