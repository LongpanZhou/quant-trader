"""The test in PLAN10.md: a market fund plus a slow long-short stock book.

    python research/foundations/slow_book.py --check   # toy costs, and the sign convention on US files
    python research/foundations/slow_book.py           # download the 22 countries and run
"""
from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import all_signals as S
import batch_test as B
import mix_test as M
from fetch_foreign import get

HERE, JKP = Path(__file__).resolve().parent, S.OAP.parent / "jkp"
TRIES, START, END, SLOW = 36, "1999-04", "2025-12", 1 / 12
COUNTRIES = "aus aut bel can dnk fin fra deu hkg irl isr ita jpn nld nzl nor prt sgp esp swe che gbr".split()
PARTS = {"1999-2012": (START, "2012-12"), "2013-2025": ("2013-01", END), "2016-2025": ("2016-01", END)}
FAST = re.compile(r"_\d+d$|^ret_|^seas_|^resff|^rmax|^niq|^saleq|^ocfq|^ni_inc8q|^beta|^prc")
sh = B.sharpe


def jkp(country: str, what: str) -> pd.DataFrame:
    JKP.mkdir(parents=True, exist_ok=True)
    p = JKP / f"{country}-{what}.csv"
    if not p.exists():
        z = zipfile.ZipFile(io.BytesIO(get(f"https://data.jkpfactors.com/public/%5B{country}%5D_%5B{what}%5D_%5Bmonthly%5D_%5Bvw_cap%5D.zip")))
        p.write_bytes(z.read(z.namelist()[0]))
    d = pd.read_csv(p)
    d["m"] = pd.PeriodIndex(pd.to_datetime(d["date"]), freq="M")
    return d.pivot(index="m", columns="name", values="ret")


def papers() -> dict[str, int]:
    """Publication year of each slow signal in the authors' list."""
    p = JKP / "factor_details.xlsx"
    if not p.exists():
        JKP.mkdir(parents=True, exist_ok=True)
        p.write_bytes(get("https://github.com/bkelly-lab/jkp-data/raw/main/src/jkp/data/resources/factor_details.xlsx"))
    z = zipfile.ZipFile(p)
    text = [re.sub("<[^>]+>", "", t) for t in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
    out = {}
    for row in re.findall(r"<row.*?</row>", z.read("xl/worksheets/sheet1.xml").decode(), re.S)[1:]:
        c = {a: text[int(v)] if 't="s"' in t else v for a, t, v in re.findall(r'<c r="([A-Z]+)\d+"((?:(?!/>)[^>])*)>.*?<v>(.*?)</v>', row, re.S)}
        name, year = c.get("D"), re.search(r"\((\d{4})\)", c.get("G", ""))
        if name and year and c.get("I", "").upper() in ("INVESTMENT", "VALUE", "PROFITABILITY", "INTANGIBLES") and not FAST.search(name):
            out[name] = int(year[1])
    return out


def yearly_cost(after_2003: bool, cost: float) -> float:
    return cost * (2 * 2 * SLOW * 12 * (.002 if after_2003 else .004) + .01)


def abroad(country: str, year: dict[str, int], cost: float) -> pd.DataFrame:
    d = jkp(country, "all_factors")
    d = d[[c for c in d if c in year]]
    live = d.where(d.index.year.to_numpy()[:, None] > np.array([year[c] for c in d])[None, :])
    fee = np.where(d.index.year < 2003, yearly_cost(False, cost), yearly_cost(True, cost)) / 12
    book = live.mean(axis=1).where(live.notna().sum(axis=1) >= 10) - fee
    return pd.DataFrame({"market": jkp(country, "mkt")["mkt"], "book": book}).loc[START:END].dropna()


def us(cost: float) -> tuple[pd.DataFrame, int]:
    d = pd.read_parquet(S.OAP / "qvw.parquet", columns=["signalname", "port", "date", "ret"]).query("port == 'LS'")
    d = d.assign(m=pd.PeriodIndex(pd.to_datetime(d["date"]), freq="M")).pivot(index="m", columns="signalname", values="ret") / 100
    turn = json.loads((S.OAP / "turnover.json").read_text())
    slow = [s for s in d if s in turn and np.mean(turn[s]) <= SLOW]
    d, doc = d[slow], pd.read_csv(S.OAP / "doc.csv").set_index("Acronym")["Year"]
    live = d.where(d.index.year.to_numpy()[:, None] > doc.reindex(slow).to_numpy(float)[None, :])
    fee = np.where(d.index.year < 2003, .0025, .0010)[:, None] * cost
    book = (live - 2 * np.array([sum(turn[s]) for s in slow]) * fee - .005 * cost / 12).mean(axis=1)
    q = B.rules(1)["nasdaq"][0]
    q.index = pd.PeriodIndex(q.index.astype(str), freq="M")
    x = pd.DataFrame({"market": q, "book": book}).loc[START:END]
    assert x.notna().all().all() and len(x) == 321
    return x, len(slow)


def alpha(x: pd.DataFrame) -> dict[str, float]:
    b = x.cov().loc["book", "market"] / x["market"].var()
    e = x["book"] - b * x["market"]
    return {"beta": float(b), "a_year": float(e.mean() * 12), "t": float(e.mean() / e.std() * len(e) ** .5)}


def gap(x: pd.DataFrame, a: str = START, b: str = END) -> float:
    x = x.loc[a:b]
    return sh(x["market"] + x["book"]) - sh(x["market"]) if len(x) >= 36 else np.nan


def check() -> None:
    assert abs(yearly_cost(True, 1) - .018) < 1e-9 and abs(yearly_cost(False, 1) - .026) < 1e-9
    y = papers()
    print(len(y), "slow signals abroad:", " ".join(sorted(y)))
    d, f5, mkt = jkp("usa", "all_factors"), B.french("F-F_Research_Data_5_Factors_2x3"), jkp("usa", "mkt")["mkt"]
    f5.index = pd.PeriodIndex(f5.index.astype(str), freq="M")
    c = lambda a, b: round(float(pd.concat([a, b], axis=1).dropna().corr().iloc[0, 1]), 2)
    print("correlation with French: value", c(d["be_me"], f5["HML"]), "investment", c(d["at_gr1"], f5["CMA"]), "profit", c(d["ope_be"], f5["RMW"]), "market", c(mkt, f5["Mkt-RF"]),
          "market mean a year", round(float(mkt.loc["1990":"2025"].mean() * 12), 4), round(float(f5["Mkt-RF"].loc["1990":"2025"].mean() * 12), 4))
    x, n = us(1)
    print("US slow signals:", n)


def main() -> None:
    year, out = papers(), {}
    x, n = us(1)
    x2, _ = us(2)
    u = x["market"] + x["book"]
    g = M.gap_p(u.to_frame("v"), x["market"].to_frame("v"))
    one, two = ({k: gap(v, *p) for k, p in PARTS.items()} for v in (x, x2))
    rf = M.legs()[1]
    rf.index = pd.PeriodIndex(rf.index.astype(str), freq="M")
    out["us"] = {"signals": n, "sharpe": sh(u), "qqq": sh(x["market"]), "gap_low_high_p": g, "gaps": one, "gaps_twice_cost": two, "gap_no_cost": gap(us(0)[0]),
                 "sharpe_by_part": {k: [sh(u.loc[a:b]), sh(x["market"].loc[a:b])] for k, (a, b) in PARTS.items()},
                 "alpha": {k: alpha(x.loc[a:b]) for k, (a, b) in {"all": (START, END), **PARTS}.items()}, "growth_drawdown": M.growth(u, rf), "qqq_growth_drawdown": M.growth(x["market"], rf)}
    c, c2, c0 = ({k: abroad(k, year, cost) for k in COUNTRIES} for cost in (1, 2, 0))
    assert all(len(v) >= 120 for v in c.values()), {k: len(v) for k, v in c.items()}
    a = pd.DataFrame({k: v["market"] + v["book"] for k, v in c.items()})
    m = pd.DataFrame({k: v["market"] for k, v in c.items()})
    arr_a, arr_m, rng, T = a.to_numpy(), m.to_numpy(), np.random.default_rng(3), len(a)
    sr = lambda v: np.nanmean(v, 0) / np.nanstd(v, 0) * 12 ** .5
    draws = np.array([np.nanmean(sr(arr_a[k]) - sr(arr_m[k])) for k in ((rng.integers(0, T, -(-T // 12))[:, None] + np.arange(12)).ravel()[:T] % T for _ in range(10000))])
    each = {k: gap(v) for k, v in c.items()}
    avg = float(np.mean(list(each.values())))
    halves = {k: float(np.nanmean([gap(v, *p) for v in c.values()])) for k, p in PARTS.items()}
    out["abroad"] = {"signals": len(year), "sharpe": float(np.mean([sh(v["market"] + v["book"]) for v in c.values()])), "market": float(np.mean([sh(v["market"]) for v in c.values()])), "gap": avg,
                     "p": float((draws - draws.mean() >= avg).mean()), "low_high": [float(2 * avg - v) for v in np.quantile(draws, [.975, .025])], "better_in": int(sum(v > 0 for v in each.values())), "gaps": halves,
                     "gap_twice_cost": float(np.mean([gap(v) for v in c2.values()])), "gap_no_cost": float(np.mean([gap(v) for v in c0.values()])), "countries": each, "months": {k: len(v) for k, v in c.items()},
                     "average_country_alpha": {k: alpha(pd.DataFrame({j: pd.DataFrame({q: v[j] for q, v in c.items()}).mean(axis=1) for j in ("market", "book")}).loc[s:e]) for k, (s, e) in {"all": (START, END), **PARTS}.items()}}
    o = out["abroad"]
    out["checks"] = [bool(g[0] > 0 and g[3] < .05 / TRIES), one["1999-2012"] > 0 and one["2013-2025"] > 0, one["2016-2025"] > 0, min(two.values()) > 0,
                     avg > 0 and o["p"] < .05 / TRIES, o["better_in"] >= 15, halves["1999-2012"] > 0 and halves["2013-2025"] > 0, o["gap_twice_cost"] > 0]
    out["accepted"] = all(out["checks"])
    short = lambda v: {k: short(w) for k, w in v.items()} if isinstance(v, dict) else [short(w) for w in v] if isinstance(v, (list, tuple)) else round(v, 4 if abs(v) < .1 else 3) if isinstance(v, float) else v
    for k, v in out.items():
        print(k, json.dumps(short(v)))
    (HERE / "slow_book.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
