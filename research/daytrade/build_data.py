"""Download and build the 1-minute Nasdaq-100 panel used by the day-trade research.

    python research/daytrade/build_data.py            # download what is missing, then build
    python research/daytrade/build_data.py --build    # build only

Source: the public Hugging Face dataset syncster-data/historical-market-data (the one
scripts/intraday_1m_backtest.py already uses). License "other": the raw files stay in
data/daytrade/ (gitignored) and are not redistributed.

Output, data/daytrade/panel/: bars.npy, float32 of shape (day, symbol, field, 390) with the
fields open, high, low, close, volume, regular session only, plus meta.npz (dates,
symbols, member, valid, nbars). A minute without a trade is flat at the previous close
with volume 0. Minutes after an early close are NaN.

Cleaning, all reported in quality.json:
* Splits: the source adjusts some splits and not others. Each session's last price is
  compared with Yahoo's split-adjusted close. A ratio within 3% of 1 is left alone;
  otherwise the session is rescaled when the ratio matches a product of the stock's
  own split factors, and marked invalid when it does not.
* A stock-day is valid when its price reconciles and at least 80% of the minutes of the
  PREVIOUS session traded (today's own bar count is not known until the close).
* Volume: the source's venue coverage changes over the years, so raw share counts are
  not comparable across years. Use only volume relative to the stock's own last days.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "research" / "daytrade"))
import membership  # noqa: E402
from dates import RESEARCH_FREEZE, is_half_day  # noqa: E402

RAW = ROOT / "data" / "daytrade" / "raw"
YAHOO = ROOT / "data" / "daytrade" / "yahoo"
PANEL = ROOT / "data" / "daytrade" / "panel"
BENCH = ("QQQ", "TQQQ", "SPY")
START = "2016-01-04"
FIELDS = ("open", "high", "low", "close", "volume")
HF = "https://huggingface.co/datasets/syncster-data/historical-market-data/resolve/main/data/stocks/1m/{}/{}.parquet"
CHART = ("https://query1.finance.yahoo.com/v8/finance/chart/{}?period1=1420070400&period2=1798761600"
         "&interval=1d&events=split&includeAdjustedClose=true")


def get(url: str, tries: int = 6) -> bytes | None:
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=180).read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
        except OSError:
            pass
        time.sleep(3 * 2**k)
    raise RuntimeError(f"could not download {url}")


def download(symbols: list[str]) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    YAHOO.mkdir(parents=True, exist_ok=True)

    def one(s: str) -> None:
        for path, url in ((RAW / f"{s}.parquet", HF.format(s[0], s)), (YAHOO / f"{s}.json", CHART.format(s))):
            if path.exists():
                continue
            body = get(url)
            if body is None:
                print(f"  {s}: not in {'price source' if path.parent == RAW else 'Yahoo'}", flush=True)
                continue
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(body)
            tmp.replace(path)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, symbols))


def yahoo_daily(symbol: str) -> tuple[pd.Series, list[float]] | None:
    path = YAHOO / f"{symbol}.json"
    if not path.exists():
        return None
    res = (json.loads(path.read_text())["chart"]["result"] or [None])[0]
    if not res or "timestamp" not in res:
        return None
    day = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d")
    close = pd.Series(res["indicators"]["quote"][0]["close"], index=day, dtype=float)
    splits = res.get("events", {}).get("splits", {}).values()
    return close[~close.index.duplicated()], [x["numerator"] / x["denominator"] for x in splits]


def split_factors(session_close: pd.Series, symbol: str) -> tuple[pd.Series, dict]:
    """Price multiplier per session (NaN = cannot be reconciled with Yahoo)."""
    y = yahoo_daily(symbol)
    if y is None:
        jump = session_close.pct_change().abs()
        return pd.Series(1.0, index=session_close.index), {"yahoo": False, "moves_over_40pct": int((jump > 0.4).sum())}
    close, splits = y
    ratio = close.reindex(session_close.index) / session_close
    products = {float(np.prod(c)) for n in range(1, len(splits) + 1) for c in itertools.combinations(splits, n)}
    options = np.array([1.0] + [1 / p for p in products] + list(products))
    nearest = options[np.abs(np.log(ratio.to_numpy()[:, None] / options[None, :])).argmin(axis=1)]
    error = np.abs(ratio.to_numpy() / nearest - 1)
    factor = pd.Series(np.where(error <= 0.03, nearest, np.nan), index=ratio.index)
    factor[ratio.isna()] = np.nan
    return factor, {"yahoo": True, "rescaled_days": int((factor.notna() & (factor != 1)).sum()),
                    "unreconciled_days": int((ratio.notna() & factor.isna()).sum()),
                    "no_yahoo_close": int(ratio.isna().sum()),
                    "median_close_error_bp": round(float(np.nanmedian(error)) * 1e4, 2)}


def session_frame(symbol: str) -> pd.DataFrame:
    df = pd.read_parquet(RAW / f"{symbol}.parquet", columns=["ts", *FIELDS])
    ts = pd.to_datetime(df["ts"], utc=True).dt.tz_convert("America/New_York")
    df["m"] = ts.dt.hour * 60 + ts.dt.minute - 570
    df["d"] = ts.dt.strftime("%Y-%m-%d")
    df = df[(df["m"] >= 0) & (df["m"] < 390) & (df["d"] >= START) & (df["d"] <= RESEARCH_FREEZE)]
    ok = (df[["open", "high", "low", "close"]] > 0).all(axis=1) & (df["high"] >= df["low"])
    return df[ok].drop_duplicates(["d", "m"])


def build(symbols: list[str]) -> None:
    PANEL.mkdir(parents=True, exist_ok=True)
    dates = sorted(session_frame("QQQ")["d"].unique())
    symbols = [s for s in symbols if (RAW / f"{s}.parquet").exists()]
    di = {d: i for i, d in enumerate(dates)}
    n, k = len(dates), len(symbols)
    nbars = np.array([210 if is_half_day(d) else 390 for d in dates], dtype=np.int32)
    out = np.lib.format.open_memmap(PANEL / "bars.npy", mode="w+", dtype=np.float32, shape=(n, k, len(FIELDS), 390))
    valid = np.zeros((n, k), dtype=bool)
    quality = {}
    late = np.arange(390)[None, :] >= nbars[:, None]
    for j, s in enumerate(symbols):
        df = session_frame(s)
        df = df[df["d"].isin(di)]
        rows, mins = df["d"].map(di).to_numpy(), df["m"].to_numpy()
        inside = mins < nbars[rows]
        df, rows, mins = df[inside], rows[inside], mins[inside]
        grid = {f: np.full((n, 390), np.nan) for f in FIELDS}
        for f in FIELDS:
            grid[f][rows, mins] = df[f].to_numpy()
        traded = ~np.isnan(grid["close"])
        count = traded.sum(axis=1)
        close = pd.DataFrame(grid["close"]).ffill(axis=1).to_numpy()
        has = count > 0
        factor, q = split_factors(pd.Series(close[has, -1], index=np.array(dates)[has]), s)
        mult = np.full(n, np.nan)
        mult[has] = factor.to_numpy()
        # Flat-fill untraded minutes; minutes before the first trade take its open.
        first_open = np.where(has, grid["open"][np.arange(n), traded.argmax(axis=1)], np.nan)
        prev = np.where(np.isnan(close), first_open[:, None], close)
        for f in ("open", "high", "low", "close"):
            grid[f] = np.where(traded, grid[f], prev)
        grid["volume"] = np.where(traded, grid["volume"], 0.0) / mult[:, None]
        for i, f in enumerate(FIELDS):
            g = grid[f] if f == "volume" else grid[f] * mult[:, None]
            g[late] = np.nan
            g[~has] = np.nan
            out[:, j, i, :] = g.astype(np.float32)
        # Known before the open: yesterday's activity decides whether today is tradable.
        liquid = np.r_[False, (count >= 0.8 * nbars)[:-1]]
        valid[:, j] = has & liquid & ~np.isnan(mult)
        quality[s] = {**q, "sessions": int(has.sum()), "valid": int(valid[:, j].sum())}
        print(f"  {j + 1}/{k} {s}: {quality[s]}", flush=True)
    out.flush()

    member = np.zeros((n, k), dtype=bool)
    member_days = np.zeros(n)
    index = {s: j for j, s in enumerate(symbols)}
    D = np.array(dates)
    missing: dict[str, int] = {}
    for s, first, last in membership.load():
        span = (D >= first) & ((D <= last) if last else True)
        member_days += span
        if s in index:
            member[span, index[s]] = True
        elif span.any():
            missing[s] = missing.get(s, 0) + int(span.sum())
    np.savez(PANEL / "meta.npz", dates=D, symbols=np.array(symbols), member=member, valid=valid, nbars=nbars)
    year = np.array([d[:4] for d in dates])
    cover = {y: round(float((member & valid)[year == y].sum() / member_days[year == y].sum()), 4) for y in np.unique(year)}
    summary = {"first": dates[0], "last": dates[-1], "sessions": n, "symbols_with_prices": k,
               "member_day_coverage": round(float((member & valid).sum() / member_days.sum()), 4),
               "coverage_by_year": cover, "missing_member_days": dict(sorted(missing.items(), key=lambda x: -x[1])),
               "symbols": quality}
    for path in (PANEL / "quality.json", ROOT / "research" / "daytrade" / "data_quality.json"):
        path.write_text(json.dumps(summary, indent=1) + "\n")
    print({a: b for a, b in summary.items() if a != "symbols"})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="skip downloads")
    args = ap.parse_args()
    want = [*BENCH, *sorted({s for s, *_ in membership.load()} - set(BENCH))]
    if not args.build:
        download(want)
    build(want)
