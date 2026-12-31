"""Download 1-minute QQQ/TQQQ/BIL bars from Alpaca (SIP feed) into data/.

The research minute archive (data/intraday-hf/, gitignored) is not committed.
This script rebuilds it, and keeps the paper trader's live copy current:

  data/live/store/{SYM}-1m.parquet   every regular-session minute from 2016-01-04
                                     to the newest complete session (appended
                                     incrementally: only sessions after the last
                                     stored one are downloaded, so it can run daily)
  data/intraday-hf/{SYM}-1m.parquet  the frozen research files: the same rows up to
                                     dates.RESEARCH_FREEZE. Written only when missing
                                     (or with --write-frozen); never extended.
  data/intraday-hf/{SYM}-1d-yahoo.parquet, data/round3/yahoo/SPY-1d-yahoo.parquet
                                     frozen Yahoo daily files (2015 .. RESEARCH_FREEZE),
                                     downloaded only when missing.

After the download, data/live/intraday-hf/{SYM}-1m.parquet is republished
(research/paper/live_data.publish). Run "python research/paper/live_data.py"
afterwards to refresh the daily files in data/live/ as well.

Format (what bt.load_1m expects): columns ts (UTC, microseconds), symbol, open,
high, low, close, volume; regular session only (bar starts 09:30-15:59 New
York, 09:30-12:59 on NYSE half days; Alpaca's 16:00 / 13:00 closing-print bar
is dropped). Prices are NOT dividend-adjusted: bt.load_1m multiplies them by
the Yahoo daily adjclose/close factor. Yahoo's daily close is split-adjusted,
so QQQ and TQQQ are downloaded split-adjusted (adjustment=split); BIL is
downloaded raw (adjustment=raw) because bt.load_1m itself doubles BIL before
its 2017-11-30 1:2 reverse split. Alpaca applies split adjustments as of today,
so after a new QQQ/TQQQ split the stored history no longer joins the new bars;
the script checks the last stored session against a fresh download and stops
with a message to rerun with --full when they disagree.

Credentials come from the environment: APCA_API_KEY_ID and APCA_API_SECRET_KEY
(free plan; ~200 requests/minute, which the script stays under).

    python research/fetch_alpaca_minutes.py                # incremental
    python research/fetch_alpaca_minutes.py --full         # download everything again
    python research/fetch_alpaca_minutes.py --write-frozen # also rewrite data/intraday-hf/*-1m
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
from dates import REAL_MINUTES_START, RESEARCH_FREEZE, is_half_day  # noqa: E402

DATA = ROOT / "data"
STORE = DATA / "live" / "store"
FROZEN = DATA / "intraday-hf"
NY = "America/New_York"
SYMBOLS = ("QQQ", "TQQQ", "BIL")
ADJUSTMENT = {"QQQ": "split", "TQQQ": "split", "BIL": "raw",  # see the module docstring
              "SMH": "split"}  # only with --symbols: research/daytrade/live.py
URL = "https://data.alpaca.markets/v2/stocks/{sym}/bars"
MIN_INTERVAL = 0.33  # seconds between requests: ~180/minute, under the free plan's 200
COLUMNS = ["ts", "symbol", "open", "high", "low", "close", "volume"]
_last_request = 0.0


def _keys() -> dict[str, str]:
    key = os.environ.get("APCA_API_KEY_ID") or os.environ.get("ALPACA_API_KEY")
    secret = os.environ.get("APCA_API_SECRET_KEY") or os.environ.get("ALPACA_SECRET_KEY")
    if not key or not secret:
        raise SystemExit("set APCA_API_KEY_ID and APCA_API_SECRET_KEY in the environment")
    return {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret, "Accept": "application/json"}


def _get(url: str, headers: dict, tries: int = 8) -> dict:
    global _last_request
    for attempt in range(tries):
        wait = MIN_INTERVAL - (time.monotonic() - _last_request)
        if wait > 0:
            time.sleep(wait)
        _last_request = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            if exc.code == 429 or exc.code >= 500:
                retry = exc.headers.get("Retry-After")
                time.sleep(float(retry) if retry and retry.isdigit() else 5 * (attempt + 1))
                continue
            if exc.code == 401:  # 403 also means data the plan does not include, so it keeps Alpaca's own words
                raise SystemExit(f"Alpaca refused the keys (HTTP {exc.code}). Making a new key turns the old one off: "
                                 "run scripts/update_github_keys.command to renew the ones GitHub uses.") from None
            raise SystemExit(f"Alpaca HTTP {exc.code}: {exc.read()[:300]!r}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(3 * (attempt + 1))
    raise SystemExit(f"Alpaca request kept failing: {url.split('?')[0]}")


def fetch(sym: str, start: pd.Timestamp, end: pd.Timestamp, headers: dict) -> pd.DataFrame:
    """All 1-minute bars for sym in [start, end), regular session only."""
    end = min(end, pd.Timestamp.now(tz="UTC") - pd.Timedelta(minutes=16))  # SIP: nothing from the last 15 min
    params = {"timeframe": "1Min", "start": start.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
              "end": end.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), "feed": "sip",
              "adjustment": ADJUSTMENT[sym], "limit": 10000, "sort": "asc"}
    rows, token, pages = [], None, 0
    while True:
        q = dict(params, **({"page_token": token} if token else {}))
        body = _get(URL.format(sym=sym) + "?" + urllib.parse.urlencode(q), headers)
        rows.extend(body.get("bars") or [])
        pages += 1
        token = body.get("next_page_token")
        if pages % 25 == 0 and rows:
            print(f"  {sym}: {pages} pages, through {rows[-1]['t'][:10]}", flush=True)
        if not token:
            break
    if not rows:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.DataFrame(rows)
    df = pd.DataFrame({"ts": pd.to_datetime(df["t"], utc=True), "open": df["o"].astype(float),
                       "high": df["h"].astype(float), "low": df["l"].astype(float),
                       "close": df["c"].astype(float), "volume": df["v"].astype(float)})
    return regular_session(df, sym)


def regular_session(df: pd.DataFrame, sym: str) -> pd.DataFrame:
    local = df["ts"].dt.tz_convert(NY)
    minute = local.dt.hour * 60 + local.dt.minute
    half_days = {d for d in set(local.dt.date) if is_half_day(d)}
    close = local.dt.date.isin(half_days).map({True: 13 * 60, False: 16 * 60})
    df = df[(minute >= 9 * 60 + 30) & (minute < close)].copy()
    df.insert(1, "symbol", sym)
    return frame(df)


def frame(df: pd.DataFrame) -> pd.DataFrame:
    df = df[COLUMNS].copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True).astype("datetime64[us, UTC]")
    df["symbol"] = df["symbol"].astype("string")
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = df[c].astype(float)
    return df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def complete_until(now: pd.Timestamp) -> pd.Timestamp:
    """Request end (exclusive): SIP history excludes the latest 15 minutes, and only
    whole sessions are kept (today's only once it has closed)."""
    today = now.normalize()
    close = today + pd.Timedelta(hours=13 if is_half_day(today.date()) else 16)
    return today + pd.Timedelta(days=1) if now >= close + pd.Timedelta(minutes=16) else today


def write(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)


def update(sym: str, full: bool, headers: dict, end: pd.Timestamp) -> pd.DataFrame:
    path = STORE / f"{sym}-1m.parquet"
    have = None
    for src in (path, FROZEN / f"{sym}-1m.parquet"):
        if src.exists() and not full:
            have = pd.read_parquet(src)
            have["ts"] = pd.to_datetime(have["ts"], utc=True)
            break
    if have is None or have.empty:
        start = pd.Timestamp(REAL_MINUTES_START, tz=NY)
        have = pd.DataFrame(columns=COLUMNS)
    else:
        last_day = have["ts"].max().tz_convert(NY).normalize()
        start = last_day + pd.Timedelta(days=1)
        # Split guard: the last stored session must match a fresh download.
        check = fetch(sym, last_day, start, headers)
        if not check.empty:
            old = have[have["ts"] >= last_day.tz_convert("UTC")].set_index("ts")["close"]
            both = pd.concat([old, check.set_index("ts")["close"]], axis=1, join="inner").dropna()
            if len(both) and abs(float((both.iloc[:, 0] / both.iloc[:, 1]).median()) - 1) > 0.005:
                raise SystemExit(f"{sym}: stored prices on {last_day.date()} differ from Alpaca's "
                                 f"(a split since the last download?). Rerun with --full.")
    if start >= end:
        print(f"{sym}: up to date through {have['ts'].max().tz_convert(NY):%Y-%m-%d %H:%M} ET")
        return frame(have)
    print(f"{sym}: downloading {start.date()} .. {(end - pd.Timedelta(days=1)).date()} "
          f"(adjustment={ADJUSTMENT[sym]})", flush=True)
    new = fetch(sym, start, end, headers)
    out = frame(pd.concat([have, new], ignore_index=True)) if len(have) else frame(new)
    write(out, path)
    days = out["ts"].dt.tz_convert(NY).dt.date
    print(f"{sym}: +{len(new):,} bars; {len(out):,} bars, {days.nunique():,} sessions "
          f"{days.min()} .. {days.max()} -> {path.relative_to(ROOT)}", flush=True)
    return out


def ensure_frozen_daily() -> None:
    """Create the frozen Yahoo daily files the research reads, when missing:
    data/intraday-hf/{QQQ,TQQQ,BIL}-1d-yahoo.parquet and
    data/round3/yahoo/SPY-1d-yahoo.parquet, 2015-01-02 .. RESEARCH_FREEZE, with
    scripts/intraday_1m_backtest.download_yahoo_daily (the original downloader:
    date as datetime.date, open/high/low/close split-adjusted, adjclose, volume).
    data/live/ extends them past the freeze (research/paper/live_data.py)."""
    import importlib.util

    targets = [(s, FROZEN / f"{s}-1d-yahoo.parquet") for s in SYMBOLS]
    targets.append(("SPY", DATA / "round3" / "yahoo" / "SPY-1d-yahoo.parquet"))
    missing = [(s, p) for s, p in targets if not p.exists()]
    if not missing:
        return
    spec = importlib.util.spec_from_file_location("intraday_1m_backtest", ROOT / "scripts" / "intraday_1m_backtest.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for sym, path in missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        mod.download_yahoo_daily(sym, path, "2015-01-01", RESEARCH_FREEZE)
        df = pd.read_parquet(path)
        df = df[df["date"] <= pd.Timestamp(RESEARCH_FREEZE).date()].reset_index(drop=True)
        write(df, path)
        print(f"{sym}: daily {path.relative_to(ROOT)} {df['date'].min()} .. {df['date'].max()} ({len(df):,} rows)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--symbols", nargs="+", default=list(SYMBOLS))
    ap.add_argument("--full", action="store_true", help="download everything from 2016-01-04 again")
    ap.add_argument("--write-frozen", action="store_true",
                    help="rewrite data/intraday-hf/*-1m.parquet (rows up to RESEARCH_FREEZE)")
    ap.add_argument("--no-publish", action="store_true", help="skip live_data.publish()")
    args = ap.parse_args()
    headers = _keys()
    ensure_frozen_daily()
    end = complete_until(pd.Timestamp.now(tz=NY))
    for sym in args.symbols:
        out = update(sym, args.full, headers, end)
        frozen_path = FROZEN / f"{sym}-1m.parquet"
        if args.write_frozen or not frozen_path.exists():
            cut = pd.Timestamp(RESEARCH_FREEZE, tz=NY) + pd.Timedelta(days=1)
            frozen = out[out["ts"] < cut.tz_convert("UTC")]
            write(frozen.reset_index(drop=True), frozen_path)
            print(f"{sym}: frozen file {frozen_path.relative_to(ROOT)} ({len(frozen):,} bars, "
                  f"through {frozen['ts'].max().tz_convert(NY):%Y-%m-%d})")
    if not args.no_publish and set(args.symbols) >= set(SYMBOLS):
        sys.path.insert(0, str(ROOT / "research" / "paper"))
        import live_data
        live_data.publish()
        print("published data/live/intraday-hf/{QQQ,TQQQ,BIL}-1m.parquet")


if __name__ == "__main__":
    main()
