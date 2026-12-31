"""Round 4: day-trade ideas with a different mechanism from noise-area on QQQ, each added to holding QQQ.

    python research/daytrade/round4.py

Fixed before the first run. The first three rules and their settings are the round-2 timing researcher's, chosen on 2016-2023
and dropped for missing QQQ alone at 2 bp per side. Their 2024-2026 results have never been computed, so that period is a
clean test for them. `markets` is the frozen noise-area rule (14 days, band 1, half-hourly) on other markets.
  late     if QQQ is more than 1% from the previous close at 15:29 and its 20-day volatility is above its one-year median,
           follow that direction for the last 30 minutes (hedging flows: Baltussen, Da, Lammers & Martens 2021)
  rebound  after a day of -3% or worse, long QQQ from 9:31 to the close
  month    last 4 sessions of the month: QQQ against the sign of SPY's month to date, 9:31 to the close (rebalancing: Harvey et al.)
  markets  noise-area on SPY, IWM, DIA, SMH, XLE, GLD, TLT and EEM, an eighth of the account each; no market is dropped
Costs as in multi.py, per share on each fund's own price. (SMH and XLE prices are split-adjusted, which overstates their cost.)
Gate on 2016-2023: Sharpe of at least 0.5 after costs and a profit at double costs. A rule that fails is not run on 2024-2026.
A rule that passes counts as a strategy that beats QQQ if "QQQ + rule" has a higher CAGR and Sharpe with no deeper drawdown
(daily closes) in both periods AND the rule itself makes money in 2024-2026.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import registry
from engine import DEV, FULL, HOLDOUT, ROOT, load_panel
from futures import CORE
from multi import day_return, noise_sides, vwap_line
from overlay import stats

ETFS = ("SPY", "IWM", "DIA", "SMH", "XLE", "GLD", "TLT", "EEM")
FIELDS = ["open", "high", "low", "close", "volume"]
P = registry.load("noise-area-momentum").PARAMS


def etf_bars(symbol: str, dates: np.ndarray, nbars: np.ndarray, folder=ROOT / "data" / "daytrade" / "etf", name="{}.parquet") -> list[np.ndarray | None]:
    """[(5, minutes)] per session; a minute without a trade repeats the last close. None = no data."""
    df = pd.read_parquet(folder / name.format(symbol), columns=["ts", *FIELDS])
    ts = pd.to_datetime(df["ts"], utc=True).dt.tz_convert("America/New_York")
    day, m = ts.dt.strftime("%Y-%m-%d").to_numpy(), (ts.dt.hour * 60 + ts.dt.minute - 570).to_numpy()
    at = np.searchsorted(dates, day).clip(max=len(dates) - 1)
    ok = (dates[at] == day) & (m >= 0) & (m < nbars[at])
    grid = np.full((len(dates), 5, 390), np.nan)
    grid[at[ok], :, m[ok]] = df[FIELDS].to_numpy()[ok]
    out = []
    for d, g in enumerate(grid):
        g = g[:, : nbars[d]]
        if np.isnan(g[3]).mean() > 0.5 or np.isnan(g[0, 0]):
            out.append(None)
            continue
        close = pd.Series(g[3]).ffill().to_numpy()
        gap = np.isnan(g[3])
        g[:4, gap] = close[gap]
        g[4, gap] = 0
        out.append(g)
    return out


def noise_side(b, noise, prev):
    side, now = np.zeros(b.shape[1]), 0
    c, vw = b[3], vwap_line(b)
    up, dn = max(b[0, 0], prev) * (1 + noise), min(b[0, 0], prev) * (1 - noise)
    for t in range(P["every"] - 1, len(c) - 1, P["every"]):
        if now and (c[t] < max(up[t], vw[t]) if now > 0 else c[t] > min(dn[t], vw[t])):
            now = 0
        if not now:
            now = 1 if c[t] > up[t] and c[t] > vw[t] else -1 if c[t] < dn[t] and c[t] < vw[t] else 0
        side[t:] = now
    return side


def noise_on(days: list) -> tuple[list, list]:
    """Side per minute for every session, and the previous close used."""
    move = np.full((len(days), 390), np.nan)
    sides, prev = [], np.nan
    for d, b in enumerate(days):
        if b is None:
            sides.append(None)
            continue
        n = b.shape[1]
        past = move[max(0, d - P["lookback"]):d, :n]
        ready = d >= P["lookback"] and np.isfinite(past).any(0).all() and np.isfinite(prev)
        sides.append(noise_side(b, P["band"] * np.nanmean(past, 0), prev) if ready else np.zeros(n))
        move[d, :n] = np.abs(b[3] / b[0, 0] - 1)
        prev = b[3, -1]
    return sides


def main() -> None:
    panel = load_panel(FULL[1])
    dates, nb, N = panel.dates, panel.nbars, len(panel.dates)
    days = [np.stack([np.asarray(getattr(panel, f)[d, panel.sym("QQQ")], float)[: nb[d]] for f in FIELDS]) for d in range(N)]
    known = noise_sides(panel, panel.sym("QQQ"))
    for d, x in enumerate(noise_on(days)):  # this rewrite must reproduce the frozen rule
        assert (x[:-1] == known.get(d, np.zeros(390))[: nb[d] - 1]).all(), dates[d]

    close = np.array([b[3, -1] for b in days])
    ret = np.r_[np.nan, close[1:] / close[:-1] - 1]
    vol = pd.Series(ret).rolling(20).std().shift(1)
    calm = vol.rolling(252).median()
    spy = panel.daily("close")[:, panel.sym("SPY")]
    month = np.array([d[:7] for d in dates])
    left = np.array([(month[d:] == month[d]).sum() - 1 for d in range(N)])  # the exchange calendar is known in advance
    left[month == month[-1]] = 99  # the data ends inside this month
    sides = {r: [np.zeros(nb[d]) for d in range(N)] for r in ("late", "rebound", "month")}
    base = np.nan
    for d in range(1, N):
        if month[d] != month[d - 1]:
            base = spy[d - 1]
        move = days[d][3, nb[d] - 31] / close[d - 1] - 1
        if abs(move) > 0.01 and vol[d] > calm[d]:
            sides["late"][d][-31:] = np.sign(move)
        if ret[d - 1] <= -0.03:
            sides["rebound"][d][:] = 1
        if left[d] < 4 and np.isfinite(base):
            sides["month"][d][:] = -np.sign(spy[d - 1] / base - 1)
    net = {(r, k): np.array([day_return(days[d], x[d], k) for d in range(N)]) for r, x in sides.items() for k in (1, 2)}
    each = {}
    for s in ETFS:
        bars = etf_bars(s, dates, nb)
        side = noise_on(bars)
        each[s] = [np.array([0.0 if b is None else day_return(b, x, k) for b, x in zip(bars, side)]) for k in (1, 2)]
    for k in (1, 2):
        net["markets", k] = np.mean([each[s][k - 1] for s in ETFS], axis=0)

    dev, hold = dates <= DEV[1], dates >= HOLDOUT[0]
    print("Development 2016-2023, each rule alone")
    passed = []
    for r in (*sides, "markets"):
        x, y = stats(net[r, 1][dev]), stats(net[r, 2][dev])
        ok = x["sharpe"] >= 0.5 and y["cagr"] > 0
        passed += [r] if ok else []
        print(f"  {r:8s} CAGR {x['cagr']:6.1%}  Sharpe {x['sharpe']:5.2f}  max drawdown {x['max_dd']:5.1%}  double costs {y['cagr']:6.1%}"
              f"  active days {(net[r, 1][dev] != 0).mean():4.0%}  {'passes' if ok else 'fails'}")
    registry.save_stress("markets", {s: round(float(stats(each[s][0][dev])["cagr"]), 5) for s in ETFS})
    print("  markets one by one, for information:", {s: round(stats(each[s][0][dev])["sharpe"], 2) for s in ETFS})

    series = json.loads(CORE.read_text(encoding="utf-8"))["series"]
    cd = np.array([x["date"] for x in series])[1:]
    q = np.array([x["qqq"] for x in series])
    keep = cd <= HOLDOUT[1]
    at = np.searchsorted(dates, cd[keep])
    q = (q[1:] / q[:-1] - 1)[keep]
    noise = np.array([day_return(days[d], known.get(d, np.zeros(390))[: nb[d]], 1) for d in range(N)])
    rows = {"QQQ": q}
    for r in passed:
        rows |= {r: net[r, 1][at], f"QQQ + {r}": q + net[r, 1][at]}
    print("\nCorrelation with noise-area on QQQ, 2016-2023:", {r: round(float(np.corrcoef(net[r, 1][dev], noise[dev])[0, 1]), 2) for r in passed})
    for name, k in {"2017-2023": dev[at], "2024-2026": hold[at]}.items():
        print(f"\n{name}")
        for label, x in rows.items():
            s = stats(x[k])
            print(f"  {label:16s} CAGR {s['cagr']:6.1%}  Sharpe {s['sharpe']:5.2f}  max drawdown {s['max_dd']:5.1%}  "
                  f"t {x[k].mean() / x[k].std() * k.sum()**0.5:5.2f}")


if __name__ == "__main__":
    main()
