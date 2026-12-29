"""Evaluate day-trade strategies the same way and write result.json next to each one.

    python research/daytrade/evaluate.py <slug>              # development period only
    python research/daytrade/evaluate.py <slug> --holdout    # adds 2024-2026; lead only, once, after freezing

Verdict, fixed before any strategy was run:
  survives   net profit at 2 bp AND 5 bp per side in both periods, holdout Sharpe >= 0.5,
             and a deflated-Sharpe probability >= 0.95 on development data
  marginal   net profit at 2 bp in both periods, but misses one of the other tests
  fails      anything else

beats_qqq (round 2, fixed before any round-2 strategy was run) is separate: higher return and higher
Sharpe than holding QQQ with no deeper drawdown, after 2 bp per side, judged in each period.
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import fields
from statistics import NormalDist

import numpy as np

import registry
from engine import (BENCH, COSTS, DEV, FULL, HEADLINE_COST, HOLDOUT, REASONS, Orders, block_bootstrap_p,
                    buy_hold, load_bars, load_panel, simulate, stats)

SUBPERIODS = {"2016-2019": ("2016-01-04", "2019-12-31"), "2020-2021": ("2020-01-02", "2021-12-31"),
              "2022-2023": ("2022-01-03", "2023-12-29")}
N = NormalDist()


def deflated_sharpe(ret: np.ndarray, trials: int) -> float:
    """Probability that the true Sharpe is above what the best of `trials` skill-less
    variants would show (Bailey & Lopez de Prado 2014), trial variance = 1/T."""
    T, sd = len(ret), ret.std(ddof=1)
    if sd == 0:
        return 0.0
    sr = ret.mean() / sd
    z = (ret - ret.mean()) / ret.std()
    skew, kurt = float((z**3).mean()), float((z**4).mean())
    e = 0.5772156649
    best = 0.0
    if trials > 1:
        best = ((1 - e) * N.inv_cdf(1 - 1 / trials) + e * N.inv_cdf(1 - 1 / (trials * math.e))) / math.sqrt(T)
    return N.cdf((sr - best) * math.sqrt(T - 1) / math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr**2, 1e-9)))


def take(o: Orders, **change) -> Orders:
    return Orders(**{f.name: change.get(f.name, getattr(o, f.name)) for f in fields(Orders)})


def placebo(panel, o: Orders, draws: int = 20, max_gross: float = 1.0) -> dict:
    """Same times, same sizes, no information. `random_side`: a coin flip decides long or
    short, stop and target mirrored. `random_stock`: another tradable stock that day, stop
    and target at the same percentage distance (skipped for strategies on ETFs)."""
    if not len(o):
        return {}
    rng = np.random.default_rng(11)
    own = load_bars(panel, o)

    def price(sym, bars):
        return np.array([bars[d, s][3, t] for d, s, t in zip(o.day.tolist(), sym.tolist(), o.signal_bar.tolist())], float)

    ref = price(o.sym, own)
    out = {}

    def shot(sym, side):
        bars = own if sym is o.sym else load_bars(panel, take(o, sym=sym))
        new = price(sym, bars)
        ok = new > 0
        flip = side * o.side
        moved = {k: new * (1 + flip * (getattr(o, k) / ref - 1)) for k in ("stop", "target")}
        p = take(o, sym=sym, side=side, trail=o.trail / ref * new, **moved)
        k = np.flatnonzero(ok)
        p = Orders(**{f.name: getattr(p, f.name)[k] for f in fields(Orders)})
        r = stats(simulate(panel, p, max_gross=max_gross, bars=bars))
        return r["sharpe"], r["avg_gross_bp"]

    runs = {"random_side": lambda: shot(o.sym, rng.choice((-1, 1), len(o)))}
    if not np.isin(panel.symbols[o.sym], BENCH).any():
        pool = {int(d): np.flatnonzero(panel.tradable[d]) for d in np.unique(o.day)}
        runs["random_stock"] = lambda: shot(np.array([rng.choice(pool[int(d)]) for d in o.day]), o.side)
    for name, f in runs.items():
        x = np.array([f() for _ in range(draws)])
        out[name] = {"draws": draws, "mean_sharpe": round(float(x[:, 0].mean()), 3),
                     "max_sharpe": round(float(x[:, 0].max()), 3), "mean_gross_bp": round(float(x[:, 1].mean()), 2),
                     "sd_gross_bp": round(float(x[:, 1].std(ddof=1)), 2)}
    return out


def yearly(res: dict) -> list[dict]:
    year = np.array([d[:4] for d in res["dates"]])
    out = []
    for y in np.unique(year):
        r = res["ret"][year == y]
        eq = np.cumprod(1 + r)
        out.append({"year": int(y), "ret": round(float(eq[-1] - 1), 6),
                    "sharpe": round(float(r.mean() / r.std() * 252**0.5), 3) if r.std() > 0 else 0.0,
                    "max_dd": round(float((1 - eq / np.maximum.accumulate(np.r_[1.0, eq])[1:]).max()), 6)})
    return out


def breakdown(panel, res: dict) -> dict:
    t = res["trades"]
    if not len(t["day"]):
        return {}
    pnl = t["net"] * t["weight"]
    total = pnl.sum()

    def group(keys, names):
        return [{"key": n, "trades": int((keys == k).sum()), "avg_net_bp": round(float(t["net"][keys == k].mean() * 1e4), 2),
                 "pnl": round(float(pnl[keys == k].sum()), 5)} for k, n in names if (keys == k).any()]

    hour = np.minimum(t["entry_bar"] // 30, 12)
    clock = [(h, f"{(570 + 30 * h) // 60:02d}:{(570 + 30 * h) % 60:02d}") for h in range(13)]
    by_sym = group(t["sym"], [(j, str(panel.symbols[j])) for j in np.unique(t["sym"])])
    by_sym.sort(key=lambda x: -x["pnl"])
    best_days = np.sort(res["ret"])[::-1]
    return {"exit": group(t["reason"], list(enumerate(REASONS))), "side": group(t["side"], [(1, "long"), (-1, "short")]),
            "entry_time": group(hour, clock), "best_symbols": by_sym[:8], "worst_symbols": by_sym[-8:][::-1],
            "symbols_traded": len(by_sym), "total_pnl": round(float(total), 5),
            "ret_without_best_10_days": round(float(np.prod(1 + best_days[10:]) - 1), 5)}


def evaluate(slug: str, holdout: bool) -> dict:
    s = registry.load(slug)
    trials = sum(registry.load(x).VARIANTS_TRIED for x in registry.all_slugs())  # the whole programme
    panel = load_panel(HOLDOUT[1] if holdout else DEV[1])
    orders = s.signals(panel, **s.PARAMS)
    bars = load_bars(panel, orders)
    spans = {"dev": DEV} | ({"holdout": HOLDOUT, "full": FULL} if holdout else {})
    runs = {}
    out = {"slug": slug, "meta": s.META, "params": s.PARAMS, "variants_tried": s.VARIANTS_TRIED, "max_gross": s.MAX_GROSS,
           "trials_deflated": trials, "headline_cost_bps": HEADLINE_COST, "periods": {}, "benchmarks": {}}
    for name, (a, b) in spans.items():
        out["periods"][name] = {"start": a, "end": b, "costs": {}}
        for c in COSTS:
            runs[name, c] = simulate(panel, orders, a, b, c, s.MAX_GROSS, bars=bars)
            out["periods"][name]["costs"][f"{c:g}"] = stats(runs[name, c])
        out["benchmarks"][name] = {x: stats(buy_hold(panel, x, a, b)) for x in ("QQQ", "TQQQ")}
    dev = runs["dev", HEADLINE_COST]
    qqq = buy_hold(panel, "QQQ", *DEV)["ret"]
    out["tests"] = {"bootstrap_p": round(block_bootstrap_p(dev["ret"]), 4),
                    "deflated_sharpe": round(deflated_sharpe(dev["ret"], trials), 4),
                    "corr_qqq": round(float(np.corrcoef(dev["ret"], qqq)[0, 1]), 3) if dev["ret"].std() > 0 else 0.0,
                    "breakeven_cost_bps": breakeven(dev), "placebo": placebo(panel_dev(panel), only(orders, panel, DEV[1]), max_gross=s.MAX_GROSS)}
    out["subperiods"] = {k: stats(simulate(panel, orders, a, b, max_gross=s.MAX_GROSS, bars=bars)) for k, (a, b) in SUBPERIODS.items()}
    out["neighbours"] = []
    dev_panel = panel_dev(panel)
    for param, values in s.NEIGHBOURS.items():
        for v in values:
            r = stats(simulate(dev_panel, s.signals(dev_panel, **{**s.PARAMS, param: v}), max_gross=s.MAX_GROSS))
            out["neighbours"].append({"param": param, "value": v, "chosen": v == s.PARAMS[param],
                                      **{k: r.get(k) for k in ("cagr", "sharpe", "max_dd", "trades", "avg_net_bp")}})
    main = runs["full" if holdout else "dev", HEADLINE_COST]
    out["yearly"] = yearly(main)
    out["breakdown"] = breakdown(panel, main)
    out["curve"] = {"dates": main["dates"].tolist(), "equity": [round(float(x), 5) for x in main["equity"]]}
    out["beats_qqq"] = {p: beats_qqq(out, p) for p in spans}
    out["verdict"] = verdict(out) if holdout else "holdout not run"
    # result_dev.json stays as the development record the reports quote; the site reads result.json.
    for name in ("result.json",) if holdout else ("result.json", "result_dev.json"):
        (registry.STRATEGIES / slug / name).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def panel_dev(panel):
    return panel.slice_to(DEV[1])


def only(o: Orders, panel, end: str) -> Orders:
    k = np.flatnonzero(panel.dates[o.day] <= end)
    return Orders(**{f.name: getattr(o, f.name)[k] for f in fields(Orders)})


def breakeven(res: dict) -> float | None:
    """Cost per side at which the average trade (weighted by size) earns nothing."""
    t = res["trades"]
    if not len(t["day"]):
        return None
    return round(float((t["gross"] * t["weight"]).sum() / (2 * t["weight"].sum()) * 1e4), 2)


def beats_qqq(o: dict, period: str) -> bool:
    """Higher return AND higher Sharpe than holding QQQ, with no deeper drawdown, at the headline cost."""
    r, q = o["periods"][period]["costs"][f"{HEADLINE_COST:g}"], o["benchmarks"][period]["QQQ"]
    return r["cagr"] > q["cagr"] and r["sharpe"] > q["sharpe"] and r["max_dd"] <= q["max_dd"]


def verdict(o: dict) -> str:
    d, h = o["periods"]["dev"]["costs"], o["periods"]["holdout"]["costs"]
    if not (d["2"]["total"] > 0 and h["2"]["total"] > 0):
        return "fails"
    strong = (d["5"]["total"] > 0 and h["5"]["total"] > 0 and h["2"]["sharpe"] >= 0.5
              and o["tests"]["deflated_sharpe"] >= 0.95)
    return "survives" if strong else "marginal"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", nargs="+")
    ap.add_argument("--holdout", action="store_true")
    a = ap.parse_args()
    for slug in a.slug:
        r = evaluate(slug, a.holdout)
        print(f"\n{slug}: {r['verdict']}  {json.dumps(r['tests'])}")
        for p, x in r["periods"].items():
            for c, m in x["costs"].items():
                print(f"  {p:8s}{c:>3}bp  CAGR {m['cagr']:8.2%}  DD {m['max_dd']:7.2%}  Sharpe {m['sharpe']:6.2f}  "
                      f"trades {m['trades']:6d}  net {m.get('avg_net_bp', 0):7.2f}bp")
