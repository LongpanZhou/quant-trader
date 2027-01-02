"""Fetch daily cross-asset series from Yahoo for new-family research.

Writes `data/external/<symbol>.parquet` with date/open/high/low/close/adjclose/volume.
The TQQQ execution panel remains the local 1-minute QQQ/TQQQ/BIL data.

    python research/fetch_external.py            # missing files only (existing ones are kept)
    python research/fetch_external.py --update   # append the sessions since each file's last date
    python research/fetch_external.py --refresh  # download every file again, through today

--update (the daily job) downloads only the last OVERLAP_DAYS of each symbol.
The overlap must agree with the stored file (raw closes within SPLIT_TOL),
otherwise the symbol is downloaded in full: a split or a restatement changes
past prices, and appending to the old file would leave a jump in the series.
Stored rows are never rewritten; new adjusted closes are scaled to continue
the stored ones (Yahoo restates past adjusted closes after each dividend).

Dates: an equity, ETF or index bar is dated by its New York session. A 24/7
crypto bar (BTC-USD, any "-USD") or an FX bar ("=X") is dated by the calendar
day in its own exchange timezone (Yahoo's meta.exchangeTimezoneName: UTC for
crypto, Europe/London for FX). Converting those to New York first, as older
downloads did, labelled every bar one day early.

Cboe's own closes replace Yahoo's for ^SKEW and ^VIX (`official`). Yahoo's SKEW
history repeats the previous session's value on about 300 days, most of them in
2019-2021, and its VIX close of 2026-02-06 is 20.37 where Cboe published 17.76.
"""
from __future__ import annotations

import argparse
import functools
import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "external"
SYMBOLS = [
    "^VIX", "^VIX3M", "^TNX", "^IRX", "^TYX", "^FVX", "^MOVE",
    "^SKEW", "^VVIX",
    "TLT", "IEF", "SHY", "HYG", "LQD", "TIP", "UUP", "GLD", "USO", "CPER",
    "XLU", "XLK", "XLE", "XLF", "XLV", "XLY", "XLP", "XLI", "XLB", "XLRE",
    "XLC", "IWM", "EEM", "EFA", "RSP", "SPY",
    "QUAL", "MTUM", "GDX", "SLV", "SMH", "XBI", "XHB", "XRT",
    "BTC-USD", "JPY=X",
    "SSO",  # 2x S&P 500; traded asset for the S&P 500 2x Trend strategy
]
P1 = 1420070400  # 2015-01-01; the end is "now" at fetch time
OVERLAP_DAYS = 14  # calendar days re-downloaded before a file's last date (~9 sessions)
CBOE = {"^SKEW": "SKEW", "^VIX": "VIX"}  # closes taken from the exchange, both read by published strategies
SPLIT_TOL = 0.005  # largest relative raw-close difference accepted on the overlap


def own_calendar(symbol: str) -> bool:
    """24/7 crypto and FX: bars are dated in their own timezone, not New York's."""
    return symbol.endswith("=X") or symbol.endswith("-USD")


def bar_dates(symbol: str, result: dict) -> pd.DatetimeIndex:
    """tz-naive, normalized dates for a Yahoo chart `result` (daily bars).

    Equity/ETF/index bars: the New York session date. Crypto/FX bars: the calendar
    date in the bar's exchange timezone (meta.exchangeTimezoneName, else UTC)."""
    ts = pd.to_datetime(result["timestamp"], unit="s", utc=True)
    tz = "America/New_York"
    if own_calendar(symbol):
        tz = (result.get("meta") or {}).get("exchangeTimezoneName") or "UTC"
        try:
            ts.tz_convert(tz)
        except Exception:  # noqa: BLE001 - unknown zone name: fall back to UTC
            tz = "UTC"
    return pd.DatetimeIndex(ts.tz_convert(tz).tz_localize(None).normalize())


@functools.lru_cache(maxsize=None)
def _cboe_close(name: str) -> pd.Series:
    """Cboe's published daily closes by date. Raises after four tries: a caller then
    keeps its stored file, which is better than going back to Yahoo's values."""
    url = f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{name}_History.csv"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                df = pd.read_csv(io.BytesIO(r.read()))
            break
        except Exception:  # noqa: BLE001 - retry timeouts and rate limits
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    df.columns = [c.strip().lower() for c in df.columns]
    s = pd.Series(df["close" if "close" in df else name.lower()].to_numpy(float), index=pd.to_datetime(df["date"]))
    return s[~s.index.duplicated(keep="last")].sort_index()


def official(symbol: str, df: pd.DataFrame) -> pd.DataFrame:
    """`df` with Cboe's close on every date Cboe has published, plus the sessions Yahoo
    left out. Other symbols come back unchanged. The newest session can still be Yahoo's
    until Cboe posts it; the next download replaces it."""
    if symbol not in CBOE or df.empty:
        return df
    close = _cboe_close(CBOE[symbol])
    dates = pd.to_datetime(df["date"])
    kind = df["date"].dtype
    out = df.copy()
    got = close.reindex(dates).to_numpy()
    fix = ~pd.isna(got)
    for col in ("close", "adjclose"):
        out[col] = out[col].astype(float).where(~fix, got)
    gaps = close[(close.index > dates.min()) & (close.index < dates.max())]
    gaps = gaps[~gaps.index.isin(dates)]
    if len(gaps):
        add = pd.DataFrame({"date": gaps.index.date if kind == object else gaps.index.astype(kind),
                            **{c: gaps.to_numpy() for c in ("open", "high", "low", "close", "adjclose")}, "volume": 0})
        out = pd.concat([out, add[list(out.columns)]], ignore_index=True)
        out = out.iloc[pd.to_datetime(out["date"]).argsort(kind="stable")].reset_index(drop=True)
    out["high"] = out[["high", "close"]].max(axis=1)
    out["low"] = out[["low", "close"]].min(axis=1)
    return out


def fetch(symbol: str, period2: int | None = None, period1: int = P1) -> pd.DataFrame:
    q = urllib.parse.quote(symbol)
    p2 = period2 or int(time.time()) + 86400
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{q}"
           f"?period1={period1}&period2={p2}&interval=1d&events=div%2Csplits")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    result = payload["chart"]["result"][0]
    q = result["indicators"]["quote"][0]
    adj = result["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
    df = pd.DataFrame({
        "date": bar_dates(symbol, result),
        "open": q["open"], "high": q["high"], "low": q["low"],
        "close": q["close"], "adjclose": adj, "volume": q["volume"],
    }).dropna(subset=["close"]).drop_duplicates("date").sort_values("date")
    return official(symbol, df)


def since(last) -> int:
    """period1 for an incremental download: OVERLAP_DAYS before the last stored date."""
    return int((pd.Timestamp(last) - pd.Timedelta(days=OVERLAP_DAYS)).tz_localize(None).timestamp())


def append_new(old: pd.DataFrame, new: pd.DataFrame, symbol: str) -> pd.DataFrame | None:
    """`old` extended with the rows of `new` from old's last date on (that day is
    replaced: a 24/7 bar stored mid-day was incomplete). Columns and dtypes of `old`.

    None when the two disagree before that date (a split or restatement: download
    the whole series again) or when they share no date to check."""
    od = pd.to_datetime(old["date"])
    nd = pd.to_datetime(new["date"])
    last = od.max()
    a = pd.DataFrame({"date": od, "close": old["close"].to_numpy(float), "adj": old["adjclose"].to_numpy(float)})
    b = pd.DataFrame({"date": nd, "close_n": new["close"].to_numpy(float), "adj_n": new["adjclose"].to_numpy(float)})
    ov = a.merge(b, on="date")
    ov = ov[ov["date"] < last]
    if ov.empty:
        return None
    if float((ov["close_n"] / ov["close"] - 1).abs().max()) > SPLIT_TOL:
        return None
    take = (nd >= last).to_numpy()
    if not take.any():
        return old  # nothing new served (yet)
    ratio = 1.0 if own_calendar(symbol) else float((ov["adj"] / ov["adj_n"]).tail(5).mean())
    fresh = new[take].copy()
    fresh["adjclose"] = fresh["adjclose"].astype(float) * ratio
    fresh = fresh[list(old.columns)]
    for col, dtype in old.dtypes.items():
        if col == "date":
            if dtype.kind == "M":
                fresh[col] = pd.to_datetime(fresh[col]).astype(dtype)
            continue
        fresh[col] = fresh[col].fillna(0).astype(dtype) if dtype.kind in "iu" else fresh[col].astype(dtype)
    return pd.concat([old[(od < last).to_numpy()], fresh], ignore_index=True)


LETF = {"QLD": 2, "TQQQ": 3, "PSQ": -1, "QID": -2, "SQQQ": -3}  # ProShares' Nasdaq-100 funds and their leverage


def fetch_letf() -> pd.DataFrame:
    """Dollars the Nasdaq-100 leveraged funds must trade per 100% move of the index, by day:
    the sum of L(L-1) x assets, from the issuer's own daily history."""
    total = None
    for ticker, lev in LETF.items():
        url = f"https://accounts.profunds.com/etfdata/ByFund/{ticker}-historical_nav.csv"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            df = pd.read_csv(io.BytesIO(r.read()))
        s = pd.to_numeric(df["Assets Under Management"], errors="coerce")
        s.index = pd.to_datetime(df["Date"])
        s = s.dropna().sort_index() * lev * (lev - 1)
        total = s if total is None else total.add(s, fill_value=0)
    return total.round().astype("int64").rename("demand").rename_axis("date").reset_index()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--refresh", action="store_true",
                    help="download every symbol again (through today) and overwrite its file")
    ap.add_argument("--update", action="store_true",
                    help="append the newest sessions to each existing file (full download only on a mismatch)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for symbol in SYMBOLS:
        path = OUT / f"{symbol.replace('^', '').replace('=', '_')}.parquet"
        if path.exists() and not (args.refresh or args.update):
            print(f"{symbol}: cached")
            continue
        try:
            how = "full"
            df = None
            if path.exists() and args.update:
                old = official(symbol, pd.read_parquet(path))
                df = append_new(old, fetch(symbol, period1=since(pd.to_datetime(old["date"]).max())), symbol)
                how = "appended" if df is not None else "full (the overlap disagreed with the stored file)"
            if df is None:
                df = fetch(symbol)
            tmp = path.with_suffix(".tmp")
            df.to_parquet(tmp, index=False)
            tmp.replace(path)
            d = pd.to_datetime(df["date"])
            print(f"{symbol}: {how}, {len(df)} rows {d.min().date()}..{d.max().date()}")
        except Exception as exc:
            print(f"{symbol}: FAILED {exc}")
        time.sleep(0.5)
    path = OUT / "NDX_LETF.csv"  # not a price series, so not a .parquet like the others
    if args.refresh or args.update or not path.exists():
        try:
            df = fetch_letf()
            df.to_csv(path, index=False, lineterminator="\n")
            print(f"NDX_LETF: full, {len(df)} rows {df.date.min().date()}..{df.date.max().date()}")
        except Exception as exc:
            print(f"NDX_LETF: FAILED {exc}")


if __name__ == "__main__":
    main()
