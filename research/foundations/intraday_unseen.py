"""The test in PLAN7.md: three day-trading rules on securities they have never seen.

    python research/foundations/intraday_unseen.py --fetch   # download (about 1 GB, public dataset) and check the data
    python research/foundations/intraday_unseen.py           # run
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "research"), str(ROOT / "research" / "daytrade"), str(ROOT / "research" / "foundations")]
from dates import is_half_day  # noqa: E402
from fetch_foreign import yahoo  # noqa: E402
from round4 import etf_bars, noise_on  # noqa: E402

HERE, BARS = Path(__file__).resolve().parent, ROOT / "data" / "daytrade" / "unseen"
HF = "https://huggingface.co/datasets/syncster-data/historical-market-data/resolve/main/data/stocks/1m/{}/{}.parquet"
SEEN_NOISE = "SPY IWM DIA SMH XLE EEM".split()
A = SEEN_NOISE + "MDY IJR EFA EWJ EWZ FXI XLK XLF XLV XLI XLY XLP XLU XLB XBI KRE XRT VNQ VTI VGT SOXX IBB ITB".split()
B = "JPM XOM JNJ GE WFC PG VZ PFE CVX KO HD MRK DIS BAC V MA IBM ORCL UNH CVS BA MMM MCD NKE C GS CAT WMT LLY ABT MS F GM SLB COP UPS AXP BRK.B".split()
RULES, TRIES, WARM = ("relvol", "noise", "pair"), 28, 253
SEC, TAF = 27.80 / 1e6, 0.0002


def calendar() -> tuple[np.ndarray, np.ndarray]:
    ts = pd.to_datetime(pd.read_parquet(ROOT / "data/daytrade/raw/QQQ.parquet", columns=["ts"])["ts"], utc=True).dt.tz_convert("America/New_York")
    c = ts.dt.strftime("%Y-%m-%d").value_counts().sort_index()
    dates = c.index[(c >= 200) & (c.index <= "2026-10-23")].to_numpy(dtype=str)
    return dates, np.array([210 if is_half_day(pd.Timestamp(d).date()) else 390 for d in dates])


def fetch() -> None:
    BARS.mkdir(parents=True, exist_ok=True)
    for s in ["QQQ", *A, *B]:
        m, y = BARS / f"{s}.parquet", BARS / f"{s}-1d.parquet"
        if not m.exists():
            old = [p for p in (ROOT / "data/daytrade/etf" / f"{s}.parquet", ROOT / "data/daytrade/raw" / f"{s}.parquet") if p.exists()]
            if old:
                m.symlink_to(old[0])
            else:
                with urllib.request.urlopen(urllib.request.Request(HF.format(s[0], s), headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
                    m.with_suffix(".tmp").write_bytes(r.read())
                m.with_suffix(".tmp").rename(m)
        if not y.exists():
            yahoo(s.replace(".", "-")).to_parquet(y)


def load(s: str, dates, n):
    """Minute bars with a split-consistent previous close and volume, Yahoo's daily total return, and the share of days on which both agree."""
    bars = etf_bars(s, dates, n, BARS)
    y = pd.read_parquet(BARS / f"{s}-1d.parquet")
    y.index = y.index.strftime("%Y-%m-%d")
    ret = y["adj"].pct_change().reindex(dates).to_numpy()
    close = y["close"].reindex(dates).to_numpy()
    last = np.array([np.nan if b is None else b[3, -1] for b in bars])
    k = pd.Series(last / close).rolling(5, min_periods=1, center=True).median().ffill().bfill().to_numpy()  # source price over split-adjusted price
    for b, f in zip(bars, k):
        if b is not None:
            b[:4] /= f
            b[4] *= f
    last = last / k
    ours = np.r_[np.nan, last[1:] / last[:-1] - 1]
    theirs = np.r_[np.nan, close[1:] / close[:-1] - 1]
    return bars, ret, float(np.nanmean((np.abs(ours - theirs) < .01)[1:] & np.isfinite(ours[1:])))


def relvol_side(bars: list) -> list:
    v = pd.Series([np.nan if b is None else b[4, :15].sum() for b in bars])
    r = (v / v.rolling(14).mean().shift(1)).to_numpy()
    out = []
    for b, x in zip(bars, r):
        side = np.zeros(0 if b is None else b.shape[1])
        if b is not None and x > 1:
            side[14:] = np.sign(b[3, 14] / b[0, 0] - 1)
        out.append(side)
    return out


def added(b: np.ndarray | None, side: np.ndarray | None, cost: float) -> float:
    """Return added to holding one unit, on the day's first price."""
    if b is None or side is None or not side.any():
        return 0.0
    o = b[0]
    pos = np.r_[0.0, side[:-1]]
    trade, at = np.diff(np.r_[0.0, pos, 0.0]), np.r_[o, b[3, -1]]
    fee = np.abs(trade) * np.maximum(.01, at * 1e-4) + np.maximum(-trade, 0) * (at * SEC + TAF)
    return float(((pos * (np.r_[o[1:], b[3, -1]] - o)).sum() - cost * fee.sum()) / o[0])


def overlay(bars: list) -> dict[tuple[str, int], np.ndarray]:
    s = {"relvol": relvol_side(bars), "noise": [None if x is None else np.asarray(x, float) for x in noise_on(bars)]}
    s["pair"] = [None if a is None or b is None else (a + b) / 2 for a, b in zip(s["relvol"], s["noise"])]
    return {(r, c): np.array([added(b, x, c) for b, x in zip(bars, s[r])]) for r in RULES for c in (1, 2)}


def sharpe(x: np.ndarray) -> np.ndarray:
    return x.mean(0) / x.std(0) * 252 ** .5


def main() -> None:
    dates, n = calendar()
    bil = pd.read_parquet(ROOT / "data/intraday-hf/BIL-1d-yahoo.parquet")
    rf = pd.Series(bil.adjclose.to_numpy(float), index=pd.to_datetime(bil.date).dt.strftime("%Y-%m-%d")).pct_change().reindex(dates).fillna(0).to_numpy()
    hold, add, dropped = {}, {}, {}
    for s in ["QQQ", *A, *B]:
        bars, ret, ok = load(s, dates, n)
        if ok < .97 or np.isnan(ret[WARM:]).any():
            dropped[s] = round(ok, 3)
            continue
        hold[s] = (ret - rf)[WARM:]
        if s == "QQQ":
            o = overlay(bars)
            d = dates[WARM:]
            for r, want in (("relvol", (1.08, 1.66)), ("noise", None)):
                x = ret[WARM:] + o[r, 1][WARM:]
                got = [round(float(sharpe(x[k])), 2) for k in (d <= "2023-12-29", d >= "2024-01-02")]
                print("check on QQQ,", r, got, "known", want)
                if want and max(abs(a - b) for a, b in zip(got, want)) > .05:
                    raise SystemExit("the code does not reproduce the known result")
            add[s] = o
            if "--check" in sys.argv:
                return
        else:
            add[s] = overlay(bars)
        print(s, end=" ", flush=True)
    print("\ndropped before any rule was run:", dropped)
    d, rng, out = dates[WARM:], np.random.default_rng(7), {"dropped": dropped, "rows": []}
    T = len(d)
    draws = [(rng.integers(0, T, -(-T // 20))[:, None] + np.arange(20)).ravel()[:T] % T for _ in range(5000)]
    half = d < "2022"
    for group, names in (("A funds", A), ("B stocks", B)):
        for r in RULES:
            use = [s for s in names if s in hold and not (group[0] == "A" and r != "relvol" and s in SEEN_NOISE)]
            h = np.column_stack([hold[s] for s in use])
            x, x2 = (np.column_stack([add[s][r, c][WARM:] for s in use]) for c in (1, 2))
            gaps = sharpe(h + x) - sharpe(h)
            obs = gaps.mean()
            b = np.array([(sharpe((h + x)[k]) - sharpe(h[k])).mean() for k in draws])
            p = float((b - b.mean() >= obs).mean())
            halves = [float((sharpe((h + x)[k]) - sharpe(h[k])).mean()) for k in (half, ~half)]
            twice = float((sharpe(h + x2) - sharpe(h)).mean())
            m, q = x.mean(1), add["QQQ"][r, 1][WARM:]
            beta = np.cov(m, q)[0, 1] / q.var()
            e = m - beta * q
            t = lambda v: float(v.mean() / v.std() * len(v) ** .5)
            checks = [bool(obs > 0 and p < .05 / TRIES), bool((gaps > 0).mean() >= 2 / 3), min(halves) > 0, twice > 0]
            out["rows"].append({"group": group, "rule": r, "n": len(use), "sharpe_hold": float(sharpe(h).mean()), "sharpe_rule": float(sharpe(h + x).mean()), "gap": float(obs), "p": p,
                                "better_in": int((gaps > 0).sum()), "halves": halves, "twice_cost": twice, "detectable": float(3.7 * b.std()), "added_bp_a_day": float(m.mean() * 1e4), "added_t": t(m),
                                "left_without_qqq_bp": float(e.mean() * 1e4), "left_t": t(e), "checks": checks, "works": all(checks), "gaps": {s: round(float(g), 2) for s, g in zip(use, gaps)}})
    for r in out["rows"]:
        print({k: (round(v, 3) if isinstance(v, float) else [round(z, 3) if isinstance(z, float) else z for z in v] if isinstance(v, list) else v) for k, v in r.items() if k != "gaps"})
        print("   ", r["gaps"])
    (HERE / "intraday_unseen.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    fetch() if "--fetch" in sys.argv else main()
