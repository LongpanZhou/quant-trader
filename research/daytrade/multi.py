"""Round 3: several published QQQ day-trade rules, each on top of a holding, with itemised costs.

    python research/daytrade/multi.py

Fixed before the first run.
Rules, published settings, no tuning, 1x the account, decided on a minute's close and filled at the next open:
  noise  noise-area-momentum, as frozen in round 1 (Zarattini, Aziz & Barbon 2024)
  vwap   long above the session VWAP, short below it, checked every minute (Zarattini & Aziz 2023)
  orb    direction of the first 5 minutes, stop at the other end of their range, target 10x that risk, else the
         close (Zarattini & Aziz 2023; stop and target are checked on closes here)
  gao    sign of the move from the previous close to 10:00, held for the last half hour (Gao, Han, Li & Zhou 2018)
Costs per share on QQQ's price that day: $0.005 for half a one-cent spread, the same again for slippage, no commission;
sales also pay the SEC fee (27.80 per million, the highest rate of these years) and FINRA's $0.0002.
Gate, on development data only: a rule needs a Sharpe of 0.5 after costs and a profit at double costs. Rules that fail are
not run on 2024-2026. `blend` is the equal-weight average of the rules that pass (1x in total), if more than one does.
Each passing rule and the blend is added to three holdings: QQQ, the trend core, TQQQ.
Beating a benchmark means higher CAGR and Sharpe with no deeper drawdown (daily closes), in both periods.
Not a clean test: 2024-2026 was known for `noise`, for the holdings, and in outline for the other rules' relatives.
"""
from __future__ import annotations

import json

import numpy as np

import registry
from engine import DEV, FULL, HOLDOUT, buy_hold, load_panel
from futures import CORE
from overlay import stats

TICKS, SEC, TAF = 0.010, 27.80 / 1e6, 0.0002


def vwap_line(b: np.ndarray) -> np.ndarray:
    typical, v = (b[1] + b[2] + b[3]) / 3, np.cumsum(b[4])
    return np.where(v > 0, np.cumsum(typical * b[4]) / np.maximum(v, 1), typical)


def vwap_rule(b, prev):
    return np.sign(b[3] - vwap_line(b))


def orb_rule(b, prev):
    side = np.zeros(b.shape[1])
    o, c, hi, lo = b[0, 0], b[3], b[1, :5].max(), b[2, :5].min()
    way = np.sign(c[4] - o)
    if way:
        stop = lo if way > 0 else hi
        target = c[4] + way * 10 * abs(c[4] - stop)
        for t in range(4, len(c)):
            if t > 4 and (way * (c[t] - stop) <= 0 or way * (c[t] - target) >= 0):
                break
            side[t] = way
    return side


def gao_rule(b, prev):
    side = np.zeros(b.shape[1])
    side[-31:] = np.sign(b[3, 29] / prev - 1)
    return side


def day_return(b: np.ndarray, side: np.ndarray, times: float) -> float:
    """side[t] is decided on the close of minute t. Fixed shares: the account at the day's first price."""
    o = b[0]
    pos = np.r_[0.0, side[:-1]]
    trade = np.diff(np.r_[0.0, pos, 0.0])
    at = np.r_[o, b[3, -1]]
    cost = np.abs(trade) * TICKS + np.maximum(-trade, 0) * (at * SEC + TAF)
    return ((pos * (np.r_[o[1:], b[3, -1]] - o)).sum() - times * cost.sum()) / o[0]


def noise_sides(panel, s) -> dict[int, np.ndarray]:
    rule = registry.load("noise-area-momentum")
    o = rule.signals(panel, **rule.PARAMS)
    out = {}
    for d, a, z, way in zip(o.day, o.signal_bar, o.exit_bar, o.side):
        out.setdefault(int(d), np.zeros(390))[a:min(z, 390)] = way
    return out


def main() -> dict:
    """Prints the results and returns what the website shows."""
    panel = load_panel(FULL[1])
    s, dates = panel.sym("QQQ"), panel.dates
    noise = noise_sides(panel, s)
    rules = {"noise": None, "vwap": vwap_rule, "orb": orb_rule, "gao": gao_rule}
    ret = {(r, k): np.zeros(len(dates)) for r in rules for k in (1, 2)}
    trades = {r: np.zeros(len(dates)) for r in rules}
    prev = None
    for d in range(len(dates)):
        n = int(panel.nbars[d])
        b = np.stack([np.asarray(getattr(panel, f)[d, s], float)[:n] for f in ("open", "high", "low", "close", "volume")])
        for r, f in rules.items():
            side = noise.get(d, np.zeros(390))[:n] if f is None else f(b, prev) if prev else np.zeros(n)
            trades[r][d] = np.abs(np.diff(np.r_[0.0, side[:-1], 0.0])).sum()
            for k in (1, 2):
                ret[r, k][d] = day_return(b, side, k)
        prev = b[3, -1]

    dev, hold = dates <= DEV[1], dates >= HOLDOUT[0]
    print("Development 2016-2023, each rule alone at 1x")
    passed, alone = [], []
    for r in rules:
        x, y, z = (stats(v[dev]) for v in (ret[r, 1], ret[r, 2], ret[r, 1]))
        ok = x["sharpe"] >= 0.5 and y["cagr"] > 0
        passed += [r] if ok else []
        alone.append({"rule": r, "cagr": x["cagr"], "sharpe": x["sharpe"], "max_dd": x["max_dd"], "double_cost_cagr": y["cagr"],
                      "sides_a_day": trades[r][dev].mean(), "passed": ok})
        print(f"  {r:6s} CAGR {x['cagr']:6.1%}  Sharpe {x['sharpe']:5.2f}  max drawdown {x['max_dd']:5.1%}  "
              f"double costs {y['cagr']:6.1%}  sides a day {trades[r][dev].mean():5.1f}  {'passes' if ok else 'fails'}")

    series = json.loads(CORE.read_text(encoding="utf-8"))["series"]
    cd = np.array([x["date"] for x in series])[1:]
    get = lambda k: np.diff([x[k] for x in series]) / np.array([x[k] for x in series])[:-1]
    keep = cd <= HOLDOUT[1]
    at = np.searchsorted(dates, cd[keep])
    assert (dates[at] == cd[keep]).all()
    tqqq = buy_hold(panel, "TQQQ", *FULL)["ret"][at]
    held = {"QQQ": get("qqq")[keep], "core": get("strategy")[keep], "TQQQ": tqqq}
    adds = {r: ret[r, 1] for r in passed}
    if len(passed) > 1:
        adds["blend"] = np.mean([ret[r, 1] for r in passed], axis=0)
        print("  correlation between passing rules:", np.corrcoef([ret[r, 1][dev] for r in passed]).round(2).tolist())
    rows = {h: x for h, x in held.items()} | {r: x[at] for r, x in adds.items()}
    rows |= {f"{h} + {r}": x + adds[r][at] for h, x in held.items() for r in adds}
    periods = {"2017-2023": dev[at], "2024-2026": hold[at]}
    table = {name: {p: stats(x[k]) for p, k in periods.items()} for name, x in rows.items()}
    beats = lambda a, b: all(table[a][p]["cagr"] > table[b][p]["cagr"] and table[a][p]["sharpe"] > table[b][p]["sharpe"]
                             and table[a][p]["max_dd"] <= table[b][p]["max_dd"] for p in periods)
    print(f"\n{'':15s}" + "".join(f"{p + '  CAGR / Sharpe / max DD':>38s}" for p in periods) + "   beats in both")
    for name, x in table.items():
        won = [b for b in ("QQQ", "TQQQ") if b != name and beats(name, b)]
        print(f"{name:15s}" + "".join(f"{v['cagr']:22.1%} / {v['sharpe']:4.2f} / {v['max_dd']:5.1%}" for v in x.values()) + "   " + ", ".join(won))

    days = dates[at]
    years = [y for y in np.unique([d[:4] for d in days]) if np.char.startswith(days, y).sum() > 20]
    shown = ("QQQ", "QQQ + noise", "TQQQ", "TQQQ + noise", "core", "core + noise")
    clean = lambda x: {k: bool(v) if isinstance(v, (bool, np.bool_)) else round(float(v), 5) if not isinstance(v, str) else v for k, v in x.items()}
    return {"start": str(days[0]), "end": str(days[-1]), "rules": [clean(x) for x in alone],
            "rows": [{"name": n, "periods": {p: clean(v) for p, v in table[n].items()},
                      "beats": [b for b in ("QQQ", "TQQQ") if b != n and beats(n, b)],
                      "yearly": {str(y): round(float(np.prod(1 + rows[n][np.char.startswith(days, y)]) - 1), 5) for y in years}}
                     for n in shown]}


if __name__ == "__main__":
    main()
