"""The test in PLAN11.md: stocks with strong nights, bought at the close and sold in the morning.

    python research/foundations/nights.py --check   # toy data
    python research/foundations/nights.py --fetch   # minute files of S&P 500 members, reduced to two prices a day
    python research/foundations/nights.py           # run
"""
from __future__ import annotations

import io
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import intraday_unseen as U

HERE, DIR = Path(__file__).resolve().parent, U.ROOT / "data" / "daytrade" / "nights"
TRIES, STOCK, FUND, SEC, BORROW = 38, 2e-4, .5e-4, .278e-4, .005
HALVES = {"2016-2020": ("2016", "2020-12-31"), "2021-2026": ("2021", "2027")}


def reduce(s: str, dates: np.ndarray) -> None:
    """Close and 9:30-10:00 average price of each session, on Yahoo's split-adjusted scale; nothing else is kept."""
    out = DIR / f"{s}.parquet"
    if out.exists():
        return
    try:
        with urllib.request.urlopen(urllib.request.Request(U.HF.format(s[0], s), headers={"User-Agent": "Mozilla/5.0"}), timeout=180) as r:
            d = pd.read_parquet(io.BytesIO(r.read()), columns=["ts", "close", "volume"])
        y = U.yahoo(s.replace(".", "-"))
        ts = pd.to_datetime(d["ts"], utc=True).dt.tz_convert("America/New_York")
        d["day"], d["m"] = ts.dt.strftime("%Y-%m-%d"), ts.dt.hour * 60 + ts.dt.minute - 570
        d = d[(d.m >= 0) & (d.m < 390) & d.day.isin(dates)].sort_values(["day", "m"])
        half = d[d.m < 30]
        x = pd.DataFrame({"close": d.groupby("day")["close"].last(), "am": (half.close * half.volume).groupby(half.day).sum() / half.groupby("day")["volume"].sum()}).reindex(dates)
        y.index = y.index.strftime("%Y-%m-%d")
        ref = y["close"].reindex(dates)
        k = (x["close"] / ref).rolling(5, min_periods=1, center=True).median()
        x = x.div(k, axis=0)
        x["ok"] = (x["close"] / ref - 1).abs() < .01
        x.to_parquet(out)
    except Exception as e:  # noqa: BLE001  a missing file is a missing company; it is counted in the report
        (DIR / f"{s}.missing").write_text(repr(e)[:200])


def members(dates: np.ndarray) -> pd.DataFrame:
    """(day, ticker) True while in the S&P 500."""
    m = pd.read_csv(DIR / "members.csv", usecols=["ticker", "start_date", "end_date"])
    m.columns = ["ticker", "start", "end"]
    m = m[m.end.isna() | (m.end >= "2016-01-04")]
    out = pd.DataFrame(False, index=dates, columns=sorted(m.ticker.unique()))
    for t, a, b in m.itertuples(index=False):
        out.loc[(dates >= a) & (dates <= (b if isinstance(b, str) else "2099")), t] = True
    return out


def panel() -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray, np.ndarray]:
    from engine import FULL, load_panel
    p = load_panel(FULL[1])
    close, am = p.daily("close"), np.full((len(p.dates), len(p.symbols)), np.nan)
    for d in range(len(p.dates)):
        c, v = np.asarray(p.close[d], float)[:, :30], np.asarray(p.volume[d], float)[:, :30]
        ok = np.isfinite(c) & np.isfinite(v)
        with np.errstate(all="ignore"):
            am[d] = np.where(ok, c * v, 0).sum(1) / np.where(ok, v, 0).sum(1)
    return p.dates.astype(str), list(p.symbols.astype(str)), close, am, p.member & p.valid


def groups(night: np.ndarray, allowed: np.ndarray, dates: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Average night return of the top fifth, the bottom fifth and all stocks. Row d is the night that ends on the morning of day d.
    The list for a month is fixed after the last close of the month before."""
    month = np.array([x[:7] for x in dates])
    top, low, every = (np.full(len(dates), np.nan) for _ in range(3))
    last = np.flatnonzero(month[1:] != month[:-1])
    for i, e in enumerate(last):
        rows = np.flatnonzero(month == month[e])
        n = night[rows]
        good = allowed[e] & (np.isfinite(n).sum(0) >= 15)
        past = np.where(good, np.nansum(np.log1p(n), 0), np.nan)
        stop = last[i + 1] if i + 1 < len(last) else len(dates) - 1
        if good.sum() < 25:
            continue
        r = pd.Series(past).rank(pct=True).to_numpy()
        t = slice(e + 1, stop + 1)
        for out, pick in ((top, r > .8), (low, r <= .2), (every, good)):
            out[t] = np.nanmean(night[t][:, pick], 1)
    return top, low, every


def nights(close: np.ndarray, am: np.ndarray, ok: np.ndarray) -> np.ndarray:
    x = np.full(close.shape, np.nan)
    x[1:] = np.where(ok[1:] & ok[:-1], am[1:] / close[:-1] - 1, np.nan)
    return x


def forms(top, low, q_night, q_day, stock: float = STOCK) -> dict[str, np.ndarray]:
    """Daily returns, close to close."""
    side = 2 * (stock + FUND) + 2 * SEC  # sell QQQ, buy stocks at the close; sell stocks, buy QQQ in the morning
    return {"switch": (1 + top) * (1 + q_day) - 1 - side,
            "overlay": (1 + q_night) * (1 + q_day) - 1 + top - low - 4 * stock - 2 * SEC - BORROW / 252}


def sharpe(x: np.ndarray) -> float:
    return float(np.mean(x) / np.std(x) * 252 ** .5)


def check() -> None:
    rng = np.random.default_rng(1)
    dates = np.array([str(x)[:10] for x in pd.bdate_range("2020-01-01", "2021-12-31")])
    edge = np.linspace(-.001, .001, 50)
    night = edge + rng.normal(0, .0001, (len(dates), 50))
    allowed = np.ones(night.shape, bool)
    top, low, every = groups(night, allowed, dates)
    assert np.isnan(top[dates < "2020-02"]).all() and np.isfinite(top[dates >= "2020-02"]).all()
    assert abs(np.nanmean(top) - .0008) < 1e-4 and abs(np.nanmean(low) + .0008) < 1e-4 and abs(np.nanmean(every)) < 1e-4
    later = night.copy()
    later[300:] = rng.normal(0, .01, later[300:].shape)
    assert np.array_equal(groups(later, allowed, dates)[0][:300], top[:300], equal_nan=True)  # no look-ahead
    f = forms(np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3))
    assert abs(f["switch"][0] + 5.556e-4) < 1e-9 and abs(f["overlay"][0] + 8.556e-4 + BORROW / 252) < 1e-9
    c = np.array([[100.], [100.], [200.]])
    assert np.isnan(nights(c, c, np.array([[True], [False], [True]]))).all()
    print("toy checks passed")


def draws(T: int):
    rng = np.random.default_rng(7)
    return [(rng.integers(0, T, -(-T // 20))[:, None] + np.arange(20)).ravel()[:T] % T for _ in range(10000)]


def main() -> None:
    dates, symbols, close, am, ok = panel()
    qi = symbols.index("QQQ")
    from engine import BENCH
    for b in BENCH:
        ok[:, symbols.index(b)] = False
    n = nights(close, am, np.isfinite(close))
    q_split_night, q_split_day = n[:, qi], close[:, qi] / am[:, qi] - 1
    y = pd.read_parquet(U.BARS / "QQQ-1d.parquet")
    y.index = y.index.strftime("%Y-%m-%d")
    total = y["adj"].pct_change().reindex(dates).to_numpy()
    q_night = (1 + total) / (1 + q_split_day) - 1
    valid = np.load(U.ROOT / "data/daytrade/panel/meta.npz")["valid"]
    n = np.where(np.vstack([np.zeros((1, len(symbols)), bool), valid[1:] & valid[:-1]]), n, np.nan)
    top, low, every = groups(n, ok, dates)
    bil = pd.read_parquet(U.ROOT / "data/intraday-hf/BIL-1d-yahoo.parquet")
    rf = pd.Series(bil.adjclose.to_numpy(float), index=pd.to_datetime(bil.date).dt.strftime("%Y-%m-%d")).pct_change().reindex(dates).fillna(0).to_numpy()
    k = np.isfinite(top) & np.isfinite(total)
    d, q, T = dates[k], (total - rf)[k], int(k.sum())
    ix = draws(T)
    cut = lambda a, b: (d >= a) & (d < b if b == "2027" else d <= b)
    out = {"from": d[0], "to": d[-1], "days": T, "qqq": {"all": sharpe(q), **{h: sharpe(q[cut(*p)]) for h, p in HALVES.items()}}, "bp_a_night": {}, "forms": {}}
    t = lambda v: float(v.mean() / v.std() * len(v) ** .5)
    for name, v in {"top": top, "low": low, "all": every, "QQQ": q_night, "top - all": top - every, "top - QQQ": top - q_night, "top - low": top - low}.items():
        out["bp_a_night"][name] = {"all": float(v[k].mean() * 1e4), "t": t(v[k]), **{h: float(v[k][cut(*p)].mean() * 1e4) for h, p in HALVES.items()}}
    runs = {c: forms(top, low, q_night, q_split_day, c) for c in (STOCK, 3e-4)}
    for form in ("switch", "overlay"):
        x, x3 = ((runs[c][form] - rf)[k] for c in (STOCK, 3e-4))
        gap = sharpe(x) - sharpe(q)
        b = np.array([sharpe(x[i]) - sharpe(q[i]) for i in ix])
        p = float((b - b.mean() >= gap).mean())
        part = {h: sharpe(x[cut(*w)]) - sharpe(q[cut(*w)]) for h, w in HALVES.items()}
        part3 = {h: sharpe(x3[cut(*w)]) - sharpe(q[cut(*w)]) for h, w in HALVES.items()}
        e = np.cumprod(1 + x + rf[k])
        out["forms"][form] = {"sharpe": sharpe(x), "gap": gap, "p": p, "detectable": float(3.9 * b.std()), "gaps": part, "gap_3bp": sharpe(x3) - sharpe(q), "gaps_3bp": part3, "growth": float(e[-1] ** (252 / T) - 1),
                              "drawdown": float((e / np.maximum.accumulate(e) - 1).min()), "checks": [bool(gap > 0 and p < .05 / TRIES), min(part.values()) > 0, min(part3.values()) > 0 and sharpe(x3) > sharpe(q)]}

    sp = members(dates)
    nasdaq = pd.DataFrame(np.load(U.ROOT / "data/daytrade/panel/meta.npz")["member"], index=dates, columns=symbols)
    have = [s for s in sp if (DIR / f"{s}.parquet").exists()]
    f = {s: pd.read_parquet(DIR / f"{s}.parquet") for s in have}
    c2, a2, o2 = (np.column_stack([f[s][w].to_numpy() for s in have]) for w in ("close", "am", "ok"))
    allowed = sp[have].to_numpy() & o2.astype(bool) & ~nasdaq.reindex(columns=have, fill_value=False).to_numpy()
    top2, low2, every2 = groups(nights(c2, a2, o2.astype(bool)), allowed, dates)
    k2 = np.isfinite(top2)
    g, d2 = (top2 - every2)[k2], dates[k2]
    ix2 = draws(len(g))
    b = np.array([g[i].mean() for i in ix2])
    p = float((b - b.mean() >= g.mean()).mean())
    cut2 = lambda a, b: (d2 >= a) & (d2 < b if b == "2027" else d2 <= b)
    part = {h: float(g[cut2(*w)].mean() * 1e4) for h, w in HALVES.items()}
    need = (2 * (STOCK + FUND) + 2 * SEC) * 1e4
    out["sp500"] = {"companies": len(have), "no_data": int(sum((sp[s].any()) for s in sp if s not in have)), "stocks_a_day": float(allowed[k2].sum(1).mean()), "top_minus_all_bp": float(g.mean() * 1e4), "t": t(g), "p": p, "halves": part,
                    "top_minus_low_bp": float((top2 - low2)[k2].mean() * 1e4), "needed_bp": need, "checks": [bool(g.mean() > 0 and p < .05 / TRIES), min(part.values()) > need]}
    for v in out["forms"].values():
        v["checks"] += out["sp500"]["checks"]
        v["accepted"] = all(v["checks"])
    short = lambda v: {a: short(w) for a, w in v.items()} if isinstance(v, dict) else [short(w) for w in v] if isinstance(v, list) else round(v, 4 if abs(v) < .01 else 2) if isinstance(v, float) else v
    for a, v in out.items():
        print(a, json.dumps(short(v)))
    (HERE / "nights.json").write_text(json.dumps(out, indent=1, default=float) + "\n")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    elif "--fetch" in sys.argv:
        dates, _ = U.calendar()
        sp = members(dates)
        nas = set(np.load(U.ROOT / "data/daytrade/panel/meta.npz")["symbols"].astype(str))
        todo = [s for s in sp if sp[s].any()]
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda s: reduce(s, dates), todo))
        print(len(todo), "tickers;", len(list(DIR.glob("*.parquet"))), "with data;", len(list(DIR.glob("*.missing"))), "missing;", len(nas & set(todo)), "also in the Nasdaq panel")
    else:
        main()
