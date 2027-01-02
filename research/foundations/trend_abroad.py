"""Part B of PLAN5.md: the 200-day rule on 24 foreign indexes, unlevered."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import batch_test as B
import mix_test as M
from fetch_foreign import OUT

OLD = {"China": ("index-China", "rate-China", .02), "China growth": ("fund-China-growth", "rate-China", 0), "Japan": ("index-Japan", "IRSTCI01JPM156N", .016),
       "Korea": ("index-Korea", "rate-Korea", .017), "Taiwan": ("index-Taiwan", .015, .035), "Hong Kong": ("index-Hong-Kong", "TB3MS", .032),
       "Germany": ("index-Germany", "rate-Germany", 0), "UK": ("index-UK", "rate-UK", .035), "India": ("index-India", "IRSTCI01INM156N", .013),
       "Australia": ("index-Australia", "rate-Australia", .04)}


def main() -> None:
    table = OLD | {m: (f"new-{m}", r, dy) for m, (r, dy) in M.NEW.items()}
    a, b, rows = {}, {}, []
    for m, (f, rate, dy) in table.items():
        p = pd.read_parquet(OUT / f"{f}.parquet")
        r = (p["adj"] if f.startswith("fund") else p["close"]).pct_change() + dy / 250
        r = r.loc["1992-01-01":"2026-11-30"].dropna()
        c = M.cash(rate)
        months = pd.period_range(r.index[0], r.index[-1], freq="M")
        rf = pd.Series(c, index=months) if isinstance(c, float) else c.reindex(months).ffill()
        level = (1 + r).cumprod()
        w = (level > level.rolling(200).mean()).astype(float).shift(2).fillna(0)
        first = max(pd.Period(r.index[200], "M") + 1, pd.Period("1993-01"), rf.first_valid_index())
        x = B.timed(r, w, rf, 1).loc[first:]
        h = (B.monthly(r) - rf).dropna().loc[first:]
        a[m], b[m] = x, h
        s, pos = B.stable(x)
        dd, di = M.growth(x, rf)[1], M.growth(h, rf)[1]
        rows.append({"market": m, "from": str(first), "sharpe": s[0], "index": B.sharpe(h), "5y_positive": pos, "dd": dd, "index_dd": di,
                     "stable": bool(s[0] >= .3 and pos >= .9 and dd >= di / 2)})
    gap = M.gap_p(pd.DataFrame(a), pd.DataFrame(b), 5000)
    t = pd.DataFrame(rows)
    better, stable, shallow = int((t.sharpe > t["index"]).sum()), int(t.stable.sum()), int((t.dd > t.index_dd).sum())
    out = {"better": better, "gap_low_high_p": gap, "stable_in": stable, "smaller_drawdown_in": shallow, "average_sharpe": [float(t.sharpe.mean()), float(t["index"].mean())],
           "average_drawdown": [float(t.dd.mean()), float(t.index_dd.mean())],
           "beats": better >= 16 and gap[0] > 0 and gap[3] < .05 / 25, "stable": stable >= 16, "markets": rows}
    print(t.round(2).to_string(index=False))
    print({k: v for k, v in out.items() if k != "markets"})
    (Path(__file__).parent / "trend_abroad.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
