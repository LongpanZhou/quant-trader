"""The test in PLAN8.md: ranking many stocks, against holding QQQ.

    python research/foundations/stock_picking.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import batch_test as B
import mix_test as M

TRIES, END = 32, "2026-10"
US = ("", {"cheap": "6_Portfolios_2x3", "strong": "6_Portfolios_ME_Prior_12_2", "profitable": "6_Portfolios_ME_OP_2x3", "slow": "6_Portfolios_ME_INV_2x3"})
ABROAD = {"cheap": "6_Portfolios_ME_BE-ME", "strong": "6_Portfolios_ME_Prior_12_2", "profitable": "6_Portfolios_ME_OP", "slow": "6_Portfolios_ME_INV"}
REGIONS = {"US": US, "Europe": ("Europe_", ABROAD), "Japan": ("Japan_", ABROAD), "Asia Pacific": ("Asia_Pacific_ex_Japan_", ABROAD)}
GOOD = {"cheap": ("BIG HiBM", "BIG LoBM"), "strong": ("BIG HiPRIOR", "BIG LoPRIOR"), "profitable": ("BIG HiOP", "BIG LoOP"), "slow": ("BIG LoINV", "BIG HiINV")}
LONG_COST, PAIR_COST = {"strong": .006}, {"strong": .025}


def region(name: str, cost: float = 1) -> pd.DataFrame:
    """Monthly returns after cash: the market, pick, hedge."""
    pre, files = REGIONS[name]
    f5 = B.french("F-F_Research_Data_5_Factors_2x3" if not pre else pre + "5_Factors")
    rf = f5["RF"]
    good, pair = {}, {}
    for k, f in files.items():
        d = B.french(pre + f)
        g, b = GOOD[k]
        good[k] = d[g] - rf - LONG_COST.get(k, .002) * cost / 12
        pair[k] = d[g] - d[b] - PAIR_COST.get(k, .009) * cost / 12
    pick, diff = (pd.DataFrame(x).dropna().mean(axis=1) for x in (good, pair))
    mkt = f5["Mkt-RF"].reindex(pick.index)
    size = (mkt.rolling(36).std() / diff.rolling(36).std()).clip(upper=3).shift(1)
    return pd.DataFrame({"market": mkt, "pick": pick, "hedge": (.5 * mkt + .5 * size * diff), "difference": diff}).loc[:END]


def p_gap(a: pd.DataFrame, b: pd.DataFrame, draws: int = 10000) -> tuple[float, float, float, float]:
    return M.gap_p(a, b, draws)


def main() -> None:
    qqq = B.rules(1)["nasdaq"][0]
    base = {c: {r: region(r, c) for r in REGIONS} for c in (1, 2)}
    rf = M.legs()[1]
    sh = B.sharpe
    out: dict = {"forms": {}, "regions": {}}
    for r, d in base[1].items():
        x = d.dropna()
        out["regions"][r] = {"from": str(x.index[0]), **{k: round(sh(x[k]), 2) for k in x}, **{f"{k} from 1999-04": round(sh(x[k].loc["1999-04":]), 2) for k in ("market", "pick", "hedge")}}
    abroad = {}
    for form in ("pick", "hedge"):
        a = pd.DataFrame({r: base[1][r][form] for r in REGIONS if r != "US"}).dropna()
        b = pd.DataFrame({r: base[1][r]["market"] for r in REGIONS if r != "US"}).loc[a.index]
        g = p_gap(a, b, 5000)
        abroad[form] = {"gaps": {r: round(sh(a[r]) - sh(b[r]), 2) for r in a}, "gap_low_high_p": g, "ok": bool(all(sh(a[r]) > sh(b[r]) for r in a) and g[3] < .05 / TRIES)}
    out["abroad"] = abroad
    for form in ("pick", "hedge"):
        for where in ("US", "world"):
            get = lambda c: base[c]["US"][form] if where == "US" else pd.DataFrame({r: d[form] for r, d in base[c].items()}).dropna().mean(axis=1)
            x, x2 = get(1).loc["1999-04":END], get(2).loc["1999-04":END]
            q = qqq.reindex(x.index)
            assert q.notna().all() and len(x) == 331, len(x)
            g = p_gap(x.to_frame("v"), q.to_frame("v"))
            cut = lambda v, a, b: sh(v.loc[a:b]) - sh(q.loc[a:b])
            row = {"sharpe": sh(x), "qqq": sh(q), "gap_low_high_p": g, "1999-2012": cut(x, "1999-04", "2012-12"), "2013-2026": cut(x, "2013-01", END), "2016-2026": cut(x, "2016-01", END),
                   "twice_cost": [cut(x2, "1999-04", "2012-12"), cut(x2, "2013-01", END)], "growth_drawdown": M.growth(x, rf), "qqq_growth_drawdown": M.growth(q, rf),
                   "correlation_with_qqq": float(np.corrcoef(x, q)[0, 1])}
            row["checks"] = [bool(g[0] > 0 and g[3] < .05 / TRIES), row["1999-2012"] > 0 and row["2013-2026"] > 0, row["2016-2026"] > 0, min(row["twice_cost"]) > 0, abroad[form]["ok"]]
            row["accepted"] = all(row["checks"])
            out["forms"][f"{form} {where}"] = row
    short = lambda o: {k: short(v) for k, v in o.items()} if isinstance(o, dict) else [short(v) for v in o] if isinstance(o, (list, tuple)) else round(o, 4 if abs(o) < .01 else 2) if isinstance(o, float) else o
    for k, v in out.items():
        print(k)
        for a, b in v.items():
            print("  ", a, json.dumps(short(b)))
    (Path(__file__).parent / "stock_picking.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
