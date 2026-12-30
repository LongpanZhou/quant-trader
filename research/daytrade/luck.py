"""Could the best of the nine session switches look this good by luck?

    python research/daytrade/luck.py            # about a second, reads switch_base.json only
    python research/daytrade/luck.py --write    # also stores the p-values in switch_base.json (records.py does this itself)

White's reality check (2000) with Hansen's studentising (2005): the daily return each rule adds to QQQ, blocks of 10 days drawn together for
all rules (so their overlap is kept), means set to zero. The p-value is how often the best of nine worthless rules would show a t-statistic as
high as the one seen. 2024-2026 is the cleaner period: the rules were fixed before it was run. It corrects for these nine rules, not for
the other variants tried on 2016-2023 or for ten older rules that saw the same final period.
"""
import json
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).with_name("switch_base.json")
BLOCK, DRAWS = 10, 10_000


def adjusted(x: np.ndarray, seed: int = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """x: (days, rules) added returns. t-statistics, p-value of each alone, p-value of each against the best of all."""
    n, rng = len(x), np.random.default_rng(seed)
    k = -(-n // BLOCK)
    means = np.empty((DRAWS, x.shape[1]))
    sums = np.cumsum(np.vstack([np.zeros(x.shape[1]), x, x[:BLOCK]]), axis=0)
    blocks = sums[BLOCK:n + BLOCK] - sums[:n]          # sum of the block starting on each day, wrapping round
    for i in range(DRAWS):
        means[i] = blocks[rng.integers(0, n, k)].sum(0) / (k * BLOCK)
    se = means.std(0)
    t, null = x.mean(0) / se, (means - x.mean(0)) / se
    return t, (null >= t).mean(0), (null.max(1)[:, None] >= t).mean(0)


def load(rows):
    dates = np.array(rows[0]["curve"]["dates"])
    daily = lambda v: np.diff(np.r_[1.0, v]) / np.r_[1.0, v[:-1]]
    return [r["slug"] for r in rows], dates, np.array([daily(r["curve"]["equity"]) - daily(r["curve"]["qqq"]) for r in rows]).T


def add(base: dict) -> dict:
    """Stores each rule's p-value against the best of all in its periods."""
    _, dates, x = load(base["rows"])
    for label, k in {"2017-2023": dates < "2024", "2024-2026": dates >= "2024"}.items():
        for row, p in zip(base["rows"], adjusted(x[k])[2]):
            row["periods"][label]["luck"] = round(float(p), 4)
    return base


def main() -> None:
    base = json.loads(BASE.read_text(encoding="utf-8"))
    if "--write" in sys.argv:
        BASE.write_text(json.dumps(add(base), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    names, dates, x = load(base["rows"])
    for label, k in {"2017-2023": dates < "2024", "2024-2026": dates >= "2024"}.items():
        t, alone, best = adjusted(x[k])
        print(f"{label}   added a year   t    p alone   p against the best of {len(names)}")
        for i in np.argsort(-t):
            print(f"  {names[i]:9s} {x[k][:, i].mean() * 252:7.1%}  {t[i]:5.2f}   {alone[i]:6.1%}   {best[i]:6.1%}")
    rng, hits = np.random.default_rng(1), 0
    y = x[dates >= "2024"]
    for s in range(40):                      # worthless rules must be flagged at 10% about 10% of the time
        global DRAWS
        DRAWS = 500
        z = (y - y.mean(0)) * rng.choice([-1, 1], len(y))[:, None]
        hits += adjusted(z, s)[2].min() < 0.10
    print(f"check: {hits} of 40 sets of worthless rules flagged at the 10% level (about 4 expected)")


if __name__ == "__main__":
    main()
