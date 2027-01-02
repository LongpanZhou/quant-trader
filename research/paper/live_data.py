"""Keep an up-to-date copy of every data file the strategies read.

The research data is frozen: 1-minute QQQ/TQQQ/BIL ends 2026-10-23 and the
cross-asset daily series end 2026-09-21. Paper trading needs today's prices,
so this module mirrors those files into data/live/ (same names, same columns)
and extends them from Yahoo Finance. The frozen files are never modified.

  1-minute bars: frozen history + Yahoo 5-minute bars for the days Yahoo no
                 longer serves at 1 minute (each split into five 1-minute rows)
                 + Yahoo 1-minute bars for the last ~29 days. Raw, unadjusted
                 prices, like the frozen files; bt.load_1m applies the daily
                 adjustment factor.
  daily files:   re-downloaded in full from Yahoo (with adjclose), so dividend
                 and split adjustments stay current.

`use_live_data()` points the research code (bt.DATA_DIR and any hard-coded
data/... path read with pandas.read_parquet) at data/live/.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
LIVE = DATA / "live"
INTRADAY = ("QQQ", "TQQQ", "BIL")
NY = "America/New_York"

sys.path.insert(0, str(ROOT / "research"))


def _get(url: str, tries: int = 4) -> dict:
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as exc:  # noqa: BLE001 - retry network errors
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Yahoo request failed: {url}: {last}")


def _chart(symbol: str, interval: str, p1: int, p2: int) -> dict | None:
    q = urllib.parse.quote(symbol)
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?interval={interval}"
           f"&period1={p1}&period2={p2}&includePrePost=false&events=div%2Csplits")
    res = _get(url)["chart"]["result"]
    if not res or not res[0].get("timestamp"):
        return None
    return res[0]


def _bars(symbol: str, interval: str, p1: int, p2: int) -> pd.DataFrame:
    r = _chart(symbol, interval, p1, p2)
    if r is None:
        return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({
        "ts": pd.to_datetime(r["timestamp"], unit="s", utc=True),
        "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
        "volume": q["volume"],
    })
    return df.dropna(subset=["open", "close"])


def _regular_session(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:  # e.g. a weekend request: nothing new
        return df
    local = df["ts"].dt.tz_convert(NY)
    minutes = local.dt.hour * 60 + local.dt.minute
    return df[(minutes >= 9 * 60 + 30) & (minutes < 16 * 60)]


def _expand_5m(df: pd.DataFrame) -> pd.DataFrame:
    """Split each 5-minute bar into five 1-minute rows (open on the first, close on all)."""
    if df.empty:
        return df
    rows = []
    for k in range(5):
        part = df.copy()
        part["ts"] = part["ts"] + pd.Timedelta(minutes=k)
        if k:
            part["open"] = part["close"]
        part["volume"] = part["volume"] / 5.0
        rows.append(part)
    return pd.concat(rows).sort_values("ts")


STORE = LIVE / "store"  # completed bars only; the files strategies read are rebuilt from it
_STORE: dict[str, pd.DataFrame] = {}  # in-memory copy, so a cycle does not re-read 1.1M rows


def _store(sym: str) -> pd.DataFrame:
    if sym not in _STORE:
        path = STORE / f"{sym}-1m.parquet"
        df = pd.read_parquet(path if path.exists() else DATA / "intraday-hf" / f"{sym}-1m.parquet")
        df["ts"] = pd.to_datetime(df["ts"], utc=True)
        _STORE[sym] = df
    return _STORE[sym]


def refresh_minutes(now: float | None = None) -> dict[str, str]:
    """Append every newly completed regular-session minute to data/live/store/."""
    now = int(now or time.time())
    STORE.mkdir(parents=True, exist_ok=True)
    report = {}
    for sym in INTRADAY:
        have = _store(sym)
        have_end = have["ts"].max()
        new = []
        # Days older than Yahoo's 1-minute limit (~30 days): 5-minute bars.
        one_minute_floor = now - 29 * 86400
        if have_end.timestamp() < one_minute_floor:
            five = _bars(sym, "5m", max(int(have_end.timestamp()) + 60, now - 59 * 86400), one_minute_floor)
            new.append(_expand_5m(_regular_session(five)))
        # 1-minute bars, in 7-day requests.
        start = max(int(have_end.timestamp()) + 60, one_minute_floor)
        while start < now:
            end = min(start + 7 * 86400, now)
            new.append(_regular_session(_bars(sym, "1m", start, end)))
            start = end
        new = [n for n in new if not n.empty]
        if new:
            add = pd.concat(new)
            # Drop the bar still forming: a 1-minute bar is complete 60 s after it starts.
            add = add[add["ts"] + pd.Timedelta(seconds=60) <= pd.Timestamp(now, unit="s", tz="UTC")]
            add = add[add["ts"] > have_end].drop_duplicates("ts").sort_values("ts")
            if not add.empty:
                add.insert(1, "symbol", sym)
                have = pd.concat([have, add[have.columns]], ignore_index=True)
                _STORE[sym] = have
                tmp = STORE / f"{sym}-1m.tmp"
                have.to_parquet(tmp, index=False)
                tmp.replace(STORE / f"{sym}-1m.parquet")
        report[sym] = f"through {have['ts'].max().tz_convert(NY):%Y-%m-%d %H:%M} ET"
    return report


def last_completed() -> pd.Timestamp:
    """Start time of the newest completed QQQ minute."""
    return _store("QQQ")["ts"].max().tz_convert(NY)


def tip_time(now: pd.Timestamp | None = None) -> pd.Timestamp:
    """The bar after the newest completed one: today's 09:30 at the open, else +1 minute."""
    now = (now or pd.Timestamp.now(tz=NY)).tz_convert(NY)
    last = last_completed()
    if last.date() < now.date():
        return now.normalize() + pd.Timedelta(hours=9, minutes=30)
    return last + pd.Timedelta(minutes=1)


def session_close(day) -> pd.Timestamp:
    """16:00 New York, or 13:00 on NYSE half days (bt.HALF_DAYS, or by rule for any year)."""
    import bt
    import dates

    day = pd.Timestamp(day).tz_convert(NY) if pd.Timestamp(day).tzinfo else pd.Timestamp(day, tz=NY)
    early = day.date() in bt.HALF_DAYS or dates.is_half_day(day.date())
    return day.normalize() + pd.Timedelta(hours=13 if early else 16)


def synthetic_session(sym: str, start, price: float, columns, dtypes) -> pd.DataFrame:
    """Flat bars at `price` from `start` to the session close (the minutes not traded yet)."""
    start = pd.Timestamp(start).tz_convert(NY)
    stamps = pd.date_range(start, session_close(start) - pd.Timedelta(minutes=1), freq="1min")
    n = len(stamps)
    df = pd.DataFrame({"ts": stamps.tz_convert("UTC"), "symbol": [sym] * n, "open": price, "high": price,
                       "low": price, "close": price, "volume": 0.0})
    return df[list(columns)].astype(dtypes)


def publish(tip: dict | None = None) -> None:
    """Write the files the strategies read: the completed bars, plus (optionally) the
    rest of today's session as flat bars at the live price, from `tip["ts"]` (the
    minute now forming) to the close.

    In research every session is complete, so the weights of bar i are computed
    knowing that bar i+1 (and the rest of the session) exists -- they fill at its
    open. Some strategies treat the panel's last bar, or a short session,
    differently (fomc-opex-window looks at the next session's date;
    family-session-timing writes the next session's first row). Padding the
    forming session makes every completed bar's row identical to research; the
    runner trades the row of the newest completed bar, never a padded one.
    """
    out_dir = LIVE / "intraday-hf"
    out_dir.mkdir(parents=True, exist_ok=True)
    for sym in INTRADAY:
        df = _store(sym)
        if tip is not None:
            ts = pd.Timestamp(tip["ts"]).tz_convert("UTC")
            if ts > df["ts"].max():
                pad = synthetic_session(sym, ts, float(tip["prices"][sym]), df.columns, df.dtypes.to_dict())
                df = pd.concat([df, pad], ignore_index=True)
        tmp = out_dir / f"{sym}-1m.tmp"
        df.to_parquet(tmp, index=False)
        tmp.replace(out_dir / f"{sym}-1m.parquet")


def _daily(symbol: str, date_kind: str, period1: int = 1420070400) -> pd.DataFrame:
    import fetch_external

    r = _chart(symbol, "1d", period1, int(time.time()) + 86400)  # default: from 2015-01-01
    if r is None:
        raise RuntimeError(f"no daily data for {symbol}")
    q = r["indicators"]["quote"][0]
    adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
    # New York session dates; crypto/FX bars keep their own calendar day (a
    # UTC/London midnight bar converted to New York lands on the previous day).
    dates = fetch_external.bar_dates(symbol, r)
    df = pd.DataFrame({
        "date": dates.date if date_kind == "date" else dates,
        "open": q["open"], "high": q["high"], "low": q["low"],
        "close": q["close"], "adjclose": adj, "volume": q["volume"],
    }).dropna(subset=["close"]).drop_duplicates("date", keep="last").sort_values("date")
    return fetch_external.official(symbol, df.reset_index(drop=True))


def _daily_targets() -> list[tuple[Path, str]]:
    """(frozen file, Yahoo symbol) for every daily file a strategy may read."""
    import fetch_external  # the cross-asset symbol list

    by_name = {s.replace("^", "").replace("=", "_"): s for s in fetch_external.SYMBOLS}
    targets = [(DATA / "intraday-hf" / f"{s}-1d-yahoo.parquet", s) for s in INTRADAY]
    targets += [(p, by_name[p.stem]) for p in sorted((DATA / "external").glob("*.parquet")) if p.stem in by_name]
    targets += [(p, p.name.split("-1d")[0]) for p in sorted((DATA / "round3" / "yahoo").glob("*-1d-yahoo.parquet"))]
    return targets


def quotes() -> dict[str, dict]:
    """Latest regular-session trade price for QQQ/TQQQ/BIL (Yahoo chart meta)."""
    now = int(time.time())
    out = {}
    for sym in INTRADAY:
        r = _chart(sym, "1m", now - 3 * 86400, now)
        if r is None:
            raise RuntimeError(f"no quote for {sym}")
        meta = r["meta"]
        out[sym] = {"price": float(meta["regularMarketPrice"]), "time": int(meta["regularMarketTime"])}
    return out


def refresh_events() -> dict[str, dict]:
    """Dividends and splits for the traded symbols, saved to data/live/events/<SYM>.json."""
    out_dir = LIVE / "events"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for sym in INTRADAY:
        r = _chart(sym, "1d", int(time.time()) - 400 * 86400, int(time.time()) + 86400)
        ev = (r or {}).get("events", {})
        data = {
            "dividends": sorted(
                ({"date": f"{pd.Timestamp(int(k), unit='s', tz='UTC').tz_convert(NY):%Y-%m-%d}",
                  "amount": float(v["amount"])} for k, v in ev.get("dividends", {}).items()),
                key=lambda x: x["date"]),
            "splits": sorted(
                ({"date": f"{pd.Timestamp(int(k), unit='s', tz='UTC').tz_convert(NY):%Y-%m-%d}",
                  "ratio": float(v["numerator"]) / float(v["denominator"])}
                 for k, v in ev.get("splits", {}).items()),
                key=lambda x: x["date"]),
        }
        (out_dir / f"{sym}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
        out[sym] = data
    return out


def refresh_daily() -> dict[str, str]:
    """Extend every daily file in data/live/ (same relative path and columns).

    Incremental: the live copy (or, the first time, the frozen file) gets the
    sessions since its last date, from a short download. If the overlap
    disagrees (a split), the series is rebuilt from the frozen file and a full
    download, as before."""
    import fetch_external

    report = {}
    for frozen, symbol in _daily_targets():
        out = LIVE / frozen.relative_to(DATA)
        out.parent.mkdir(parents=True, exist_ok=True)
        old = pd.read_parquet(frozen)
        kind = "date" if old["date"].dtype == object else "timestamp"
        try:
            if out.exists():
                cur = fetch_external.official(symbol, pd.read_parquet(out))  # also repairs rows stored before
                if list(cur.columns) == list(old.columns) and \
                        pd.to_datetime(cur["date"]).max() >= pd.to_datetime(old["date"]).max():
                    last = pd.to_datetime(cur["date"]).max()
                    ext = fetch_external.append_new(cur, _daily(symbol, kind, fetch_external.since(last)), symbol)
                    if ext is not None:
                        _write_parquet(ext, out)
                        report[symbol] = f"{pd.Timestamp(ext['date'].iloc[-1]):%Y-%m-%d}"
                        continue
            df = _daily(symbol, kind)
            for col, dtype in old.dtypes.items():
                if col != "date" and col in df:
                    df[col] = df[col].astype(dtype) if dtype.kind != "i" else df[col].fillna(0).astype(dtype)
            df = df[list(old.columns)]
            # Keep the frozen rows exactly and append only the new days. Yahoo
            # restates past adjusted closes after each dividend (and they differ
            # in the last digits run to run), so new adjusted closes are scaled
            # to continue the frozen series; raw prices are kept as served.
            last = old["date"].max()
            overlap = old.merge(df, on="date", suffixes=("", "_y")).tail(5)
            ratio = float((overlap["adjclose"] / overlap["adjclose_y"]).mean()) if len(overlap) else 1.0
            if fetch_external.own_calendar(symbol):
                # Crypto/FX pay no dividends (adjclose = close), and frozen files
                # downloaded before the date fix are labelled a day early, so an
                # overlap ratio would compare different days.
                ratio = 1.0
            fresh = df[df["date"] > last].copy()
            fresh["adjclose"] = fresh["adjclose"] * ratio
            df = pd.concat([old, fresh], ignore_index=True)
            _write_parquet(df, out)
            report[symbol] = f"{pd.Timestamp(df['date'].iloc[-1]):%Y-%m-%d}"
        except Exception as exc:  # noqa: BLE001 - keep the previous live copy
            if not out.exists():
                shutil.copy2(frozen, out)
            report[symbol] = f"FAILED ({exc}); using previous copy"
    return report


def _write_parquet(df: pd.DataFrame, out: Path) -> None:
    tmp = out.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(out)


_ORIGINAL_READ_PARQUET = pd.read_parquet


def _live_read_parquet(path, *args, **kwargs):
    try:
        p = Path(path).resolve()
        rel = p.relative_to(DATA.resolve())
        if rel.parts and rel.parts[0] != "live":
            live = LIVE / rel
            if live.exists():
                path = live
    except (TypeError, ValueError):
        pass
    return _ORIGINAL_READ_PARQUET(path, *args, **kwargs)


def use_live_data() -> None:
    """Point the research code at data/live/ for this process."""
    import bt

    bt.DATA_DIR = LIVE / "intraday-hf"
    # bt.panel caches each panel to disk keyed by file mtimes. Live files change
    # every minute, so disk caching would write ~50 MB a minute. Pointing
    # CACHE_DIR at a plain file makes its mkdir/savez fail inside bt's own
    # try/except, which leaves only the in-memory cache.
    blocker = LIVE / "no-panel-cache"
    LIVE.mkdir(parents=True, exist_ok=True)
    if not blocker.exists():
        blocker.write_text("bt.panel disk cache is disabled for live data (research/paper/live_data.py)\n")
    bt.CACHE_DIR = blocker
    pd.read_parquet = _live_read_parquet
    # Half days (13:00 close) after the frozen data, by rule for any year.
    import dates
    bt.HALF_DAYS |= dates.nyse_half_days(2016, pd.Timestamp.now(tz=NY).year + 1)


def last_session_end() -> str:
    """Date (YYYY-MM-DD, New York) of the newest minute in the published QQQ file."""
    df = pd.read_parquet(LIVE / "intraday-hf" / "QQQ-1m.parquet", columns=["ts"])
    return f"{pd.to_datetime(df['ts'].max(), utc=True).tz_convert(NY):%Y-%m-%d}"


if __name__ == "__main__":
    print("minutes:", json.dumps(refresh_minutes(), indent=1))
    publish()
    print("daily:", json.dumps(refresh_daily(), indent=1))
    print("events:", json.dumps(refresh_events(), indent=1))
    print("quotes:", json.dumps(quotes(), indent=1))
