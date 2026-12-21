"""Fetch daily cross-asset series from Yahoo for new-family research.

Writes `data/external/<symbol>.parquet` with date/open/high/low/close/adjclose/volume.
The TQQQ execution panel remains the local 1-minute QQQ/TQQQ/BIL data.

    python research/fetch_external.py            # missing files only (existing ones are kept)
    python research/fetch_external.py --refresh  # download every file again, through today

Dates: an equity, ETF or index bar is dated by its New York session. A 24/7
crypto bar (BTC-USD, any "-USD") or an FX bar ("=X") is dated by the calendar
day in its own exchange timezone (Yahoo's meta.exchangeTimezoneName: UTC for
crypto, Europe/London for FX). Converting those to New York first, as older
downloads did, labelled every bar one day early.
"""
from __future__ import annotations

import argparse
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


def fetch(symbol: str, period2: int | None = None) -> pd.DataFrame:
    q = urllib.parse.quote(symbol)
    p2 = period2 or int(time.time()) + 86400
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{q}"
           f"?period1={P1}&period2={p2}&interval=1d&events=div%2Csplits")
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
    return df


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--refresh", action="store_true",
                    help="download every symbol again (through today) and overwrite its file")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for symbol in SYMBOLS:
        path = OUT / f"{symbol.replace('^', '').replace('=', '_')}.parquet"
        if path.exists() and not args.refresh:
            print(f"{symbol}: cached")
            continue
        try:
            df = fetch(symbol)
            tmp = path.with_suffix(".tmp")
            df.to_parquet(tmp, index=False)
            tmp.replace(path)
            print(f"{symbol}: {len(df)} rows {df.date.min().date()}..{df.date.max().date()}")
        except Exception as exc:
            print(f"{symbol}: FAILED {exc}")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
