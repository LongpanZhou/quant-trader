"""The test in PLAN9.md: every published stock signal, each used only after publication.

    python research/foundations/all_signals.py --turnover   # measure turnover from the signals (needs data/oap/signals.parquet)
    python research/foundations/all_signals.py              # run
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import batch_test as B
import mix_test as M

HERE, OAP = Path(__file__).resolve().parent, Path(__file__).resolve().parents[2] / "data" / "oap"
TRIES, END = 34, "2025-12"


def new_names(month: np.ndarray, stock: np.ndarray, value: np.ndarray) -> tuple[float, float]:
    """Average share of names that were not there the month before, in the best and in the worst fifth."""
    k = np.isfinite(value)
    d = pd.DataFrame({"m": month[k], "s": stock[k], "v": value[k]})
    r = d.groupby("m")["v"].rank(pct=True).to_numpy()
    out = []
    for pick in (r > .8, r <= .2):
        x = d[pick]
        key = x["m"].to_numpy(np.int64) * 1_000_000 + x["s"].to_numpy(np.int64)
        stayed = pd.Series(np.isin(key - 1_000_000, key)).groupby(x["m"].to_numpy()).mean()
        out.append(float(1 - stayed.iloc[1:].mean()))
    return out[0], out[1]


def turnover() -> None:
    import pyarrow.parquet as pq
    toy = new_names(np.repeat([1, 2], 10), np.tile(np.arange(10), 2), np.r_[np.arange(10.), [0, 1, 2, 3, 4, 5, 6, 9, 8, 7]])
    assert toy == (.5, 0.0), toy  # best fifth {8,9} becomes {7,8}; worst fifth stays {0,1}
    f = pq.ParquetFile(OAP / "signals.parquet")
    ids = f.read(columns=["permno", "yyyymm"]).to_pandas()
    keep = (ids["yyyymm"] >= 199001).to_numpy()
    ym, stock = ids["yyyymm"].to_numpy(np.int64)[keep], ids["permno"].to_numpy(np.int64)[keep]
    month = ym // 100 * 12 + ym % 100
    have, out = set(f.schema_arrow.names), {}
    for s in sorted(pd.read_parquet(OAP / "qvw.parquet", columns=["signalname"])["signalname"].unique()):
        if s in have:
            out[s] = new_names(month, stock, f.read(columns=[s]).column(0).to_numpy().astype(float)[keep])
    (OAP / "turnover.json").write_text(json.dumps(out))
    v = np.array(list(out.values()))
    print("signals", len(out), "new names a month: median", np.round(np.median(v, 0), 3), "highest tenth", np.round(np.quantile(v, .9, 0), 3))


def forms(cost: float) -> tuple[pd.DataFrame, pd.Series]:
    d = pd.read_parquet(OAP / "qvw.parquet", columns=["signalname", "port", "date", "ret"])
    d["m"] = pd.PeriodIndex(pd.to_datetime(d["date"]), freq="M")
    wide = {p: d[d.port == p].pivot(index="m", columns="signalname", values="ret") / 100 for p in ("05", "LS")}
    doc = pd.read_csv(OAP / "doc.csv").set_index("Acronym")["Year"]
    turn = json.loads((OAP / "turnover.json").read_text())
    usual = np.median(np.array(list(turn.values())), 0)
    turn["STreversal"] = [.8, .8]  # not in the signals file; last month's return is re-drawn each month, so four in five names are new
    idx, cols = wide["05"].index, wide["05"].columns
    live = idx.year.to_numpy()[:, None] > doc.reindex(cols).to_numpy(float)[None, :]
    fee = np.where(idx.year < 2003, .0025, .0010)[:, None] * cost
    t = np.array([turn.get(s, usual) for s in cols])
    best = wide["05"].where(live) - 2 * t[:, 0] * fee
    both = wide["LS"].where(live) - 2 * t.sum(1) * fee - .005 * cost / 12
    return pd.DataFrame({"long": best.mean(axis=1), "long-short": both.mean(axis=1)}), best.notna().sum(axis=1)


def main() -> None:
    qqq, rf = B.rules(1)["nasdaq"][0], M.legs()[1]
    for s in (qqq, rf):
        s.index = pd.PeriodIndex(s.index.astype(str), freq="M")
    x, n = forms(1)
    x2, _ = forms(2)
    x0, _ = forms(0)
    for v in (x, x2, x0):
        v["long"] -= rf.reindex(v.index)
    sh, out = B.sharpe, {"live_signals": {y: int(n.loc[f"{y}-12"]) for y in ("1999", "2012", "2016", "2025")}, "forms": {}}
    q = qqq.loc["1999-04":END]
    for form in x:
        a, a2, a0 = (v[form].loc["1999-04":END] for v in (x, x2, x0))
        assert a.notna().all() and len(a) == len(q) == 321, (len(a), len(q))
        cut = lambda v, s, e: sh(v.loc[s:e]) - sh(q.loc[s:e])
        parts = {"1999-2012": ("1999-04", "2012-12"), "2013-2025": ("2013-01", END), "2016-2025": ("2016-01", END)}
        g = M.gap_p(a.to_frame("v"), q.to_frame("v"), 10000)
        one, two = ({k: cut(v, *p) for k, p in parts.items()} for v in (a, a2))
        checks = [bool(g[0] > 0 and g[3] < .05 / TRIES), one["1999-2012"] > 0 and one["2013-2025"] > 0, one["2016-2025"] > 0, min(two.values()) > 0]
        out["forms"][form] = {"sharpe": sh(a), "qqq": sh(q), "before_costs": sh(a0), "gap_low_high_p": g, "gaps": one, "gaps_twice_cost": two, "sharpe_by_part": {k: [sh(a.loc[s:e]), sh(q.loc[s:e])] for k, (s, e) in parts.items()},
                              "a_year": float(a.mean() * 12), "volatility": float(a.std() * 12 ** .5), "growth_drawdown": M.growth(a, rf), "correlation_with_qqq": float(np.corrcoef(a, q)[0, 1]), "checks": checks, "accepted": all(checks)}
    print(json.dumps(out, indent=1, default=float))
    (HERE / "all_signals.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    turnover() if "--turnover" in sys.argv else main()
