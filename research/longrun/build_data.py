"""Data for the 1999-2026 long-run tests.

Minute bars only exist from 2016. Before that, each day's minutes are
reconstructed from its daily open, high, low and close: a straight-line path
open -> low -> high -> close or open -> high -> low -> close, turning at 1/3
and 2/3 of the session. Which of the two a day gets is a fixed pseudo-random
choice from a hash of its date (`low_first`), never from its prices: picking
low-first on up days, as earlier builds did, told the path the day's direction
before the close. The daily open, high, low and close are exact; everything
inside the day is made up. Strategies that read intraday patterns therefore see
fake intraday data before 2016.

Two datasets, each laid out like data/ so the research code runs unchanged:

  data/longrun/hybrid/   1999-03-10 .. the newest session (data/live/ when present)
      intraday-hf/{QQQ,TQQQ,BIL}-1m.parquet  reconstructed minutes before 2016, real minutes from 2016
      intraday-hf/{QQQ,TQQQ,BIL}-1d-yahoo.parquet  data/history/*-1d-1999.parquet (synthetic TQQQ
                                                    before 2010-02-11, synthetic BIL before 2007-05-30)
      external/*.parquet, round3/yahoo/SPY-1d-yahoo.parquet
            Yahoo daily from each symbol's first day; from 2015 the same rows as
            data/live/ (the frozen files, extended with real values after 2026-09-21)

  data/longrun/pseudo/   2016-01-04 .. 2026-10-23 (dates.RESEARCH_FREEZE), the accuracy check
      intraday-hf/*-1m.parquet  reconstructed from the frozen daily bars, for every day
      intraday-hf/*-1d-yahoo.parquet  the frozen files

Running a strategy on `pseudo` and comparing with its published (real-minute)
curve measures how much the reconstruction changes that strategy.

    python research/longrun/build_data.py            # uses cached downloads
    python research/longrun/build_data.py --refresh  # downloads the external series again
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
import bt  # noqa: E402
import fetch_external  # noqa: E402
from dates import LONG_START, REAL_MINUTES_START as REAL_MINUTES, RESEARCH_FREEZE as END, nyse_half_days  # noqa: E402

OUT = ROOT / "data" / "longrun"
RAW = OUT / "raw"
PATH_SEED = "longrun-minute-path-v1"  # changing it reshuffles every rebuilt day's path order
SYMBOLS = ("QQQ", "TQQQ", "BIL")
NY = "America/New_York"
BIL_SPLIT = date(2017, 11, 30)  # bt.load_1m doubles raw BIL minutes before this


def half_days(days: list[date]) -> set[date]:
    """bt.HALF_DAYS, plus the NYSE 13:00 closes by rule (dates.nyse_half_days: the
    day after Thanksgiving, July 3 and December 24) for every year of `days`,
    where they were trading days."""
    out = set(bt.HALF_DAYS)
    trading = set(days)
    if trading:
        out |= nyse_half_days(min(trading).year, max(trading).year) & trading
    return out


def low_first(d: date) -> bool:
    """Path order for a rebuilt day: True for open -> low -> high -> close.

    A fixed coin flip from a hash of the date (and PATH_SEED), so builds are
    reproducible and the order says nothing about the day's own prices."""
    return hashlib.sha256(f"{PATH_SEED}:{d}".encode("ascii")).digest()[0] < 128


def reconstruct(daily: dict[str, pd.DataFrame], days: list[date], halves: set[date]) -> dict[str, pd.DataFrame]:
    """Minute bars for `days` from daily bars, raw like the 1m files (BIL halved before its split).
    All three symbols turn at the same minutes, in the same order (`low_first`)."""
    rows = {s: [] for s in SYMBOLS}
    for d in days:
        n = 210 if d in halves else 390
        lo_first = low_first(d)  # not from the day's close: that would leak its direction
        x = [0.0, n / 3, 2 * n / 3, float(n)]
        start = pd.Timestamp(f"{d} 09:30", tz=NY).tz_convert("UTC")
        ts = start + pd.to_timedelta(np.arange(n), unit="min")
        for s in SYMBOLS:
            b = daily[s].loc[d]
            o, h, lo, c = (float(b[k]) for k in ("open", "high", "low", "close"))
            h, lo = max(h, o, c), min(lo, o, c)
            y = [o, lo, h, c] if lo_first else [o, h, lo, c]
            p = np.interp(np.arange(n + 1), x, y)
            scale = 0.5 if (s == "BIL" and d < BIL_SPLIT) else 1.0
            opens, closes = p[:-1] * scale, p[1:] * scale
            rows[s].append(pd.DataFrame({
                "ts": ts, "open": opens, "high": np.maximum(opens, closes), "low": np.minimum(opens, closes),
                "close": closes, "volume": float(b["volume"]) / n}))
    out = {}
    for s in SYMBOLS:
        df = pd.concat(rows[s], ignore_index=True)
        df.insert(1, "symbol", s)
        out[s] = df
    return out


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)


def minute_frame(df: pd.DataFrame) -> pd.DataFrame:
    df = df[["ts", "symbol", "open", "high", "low", "close", "volume"]].copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True).astype("datetime64[us, UTC]")
    df["symbol"] = df["symbol"].astype("string")
    df["volume"] = df["volume"].astype(float)
    return df


# --------------------------------------------------------------------------- #
# External daily series back to each symbol's first day
# --------------------------------------------------------------------------- #

def _yahoo(symbol: str, refresh: bool) -> dict:
    path = RAW / f"{symbol.replace('^', 'IDX_').replace('=', '_')}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
           f"?period1=631152000&period2=1793000000&interval=1d&events=div%2Csplits")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                payload = json.load(r)
            break
        except Exception:  # noqa: BLE001 - retry rate limits and timeouts
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    RAW.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def extend_external(frozen_path: Path, live_path: Path, symbol: str, refresh: bool) -> tuple[pd.DataFrame, dict]:
    """Yahoo rows before the frozen file's first date + the live file (frozen rows, extended)."""
    base = pd.read_parquet(live_path if live_path.exists() else frozen_path)
    date_kind = "datetime" if np.issubdtype(base["date"].dtype, np.datetime64) else "date"
    base_dates = pd.to_datetime(base["date"])
    r = _yahoo(symbol, refresh)["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
    y = pd.DataFrame({
        "date": fetch_external.bar_dates(symbol, r),  # FX/crypto: the bar's own calendar day
        "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"], "adjclose": adj,
        "volume": q["volume"]}).dropna(subset=["close"]).drop_duplicates("date", keep="last")
    first = base_dates.iloc[0]
    ov = y.merge(pd.DataFrame({"date": base_dates, "adj_b": base["adjclose"].to_numpy()}), on="date").head(20)
    scale = float((ov["adj_b"] / ov["adjclose"]).mean()) if len(ov) else 1.0
    early = y[(y["date"] < first) & (y["date"] >= pd.Timestamp("1990-01-01"))].copy()
    early["adjclose"] *= scale
    early["volume"] = early["volume"].fillna(0).astype(base["volume"].dtype)
    if date_kind == "date":
        early["date"] = early["date"].dt.date
    else:
        early["date"] = early["date"].astype(base["date"].dtype)
    out = pd.concat([early[base.columns], base], ignore_index=True)
    info = {"first": str(pd.to_datetime(out["date"].iloc[0]).date()), "added_rows": int(len(early)),
            "adjclose_scale": scale, "scale_spread": float((ov["adj_b"] / ov["adjclose"]).std()) if len(ov) > 1 else None}
    return out, info


def build(refresh: bool) -> dict:
    report: dict = {}
    long_daily = {s: pd.read_parquet(ROOT / "data" / "history" / f"{s}-1d-1999.parquet").drop(columns="source")
                  for s in SYMBOLS}
    # Up to now: the paper trader's live data (frozen rows + every session since, research/paper).
    live = ROOT / "data" / "live"
    if (live / "store" / "QQQ-1m.parquet").exists():
        for s in SYMBOLS:
            ld = pd.read_parquet(live / "intraday-hf" / f"{s}-1d-yahoo.parquet")
            last = long_daily[s]["date"].max()
            new = ld[ld["date"] > last][long_daily[s].columns]
            long_daily[s] = pd.concat([long_daily[s], new], ignore_index=True)
    frozen_daily = {s: pd.read_parquet(bt.DATA_DIR / f"{s}-1d-yahoo.parquet") for s in SYMBOLS}

    # ---- hybrid: reconstructed minutes before 2016, real after ------------- #
    hy = OUT / "hybrid"
    days = [d for d in long_daily["QQQ"]["date"] if str(d) >= LONG_START]
    halves = half_days(days)
    early_days = [d for d in days if str(d) < REAL_MINUTES]
    idx = {s: long_daily[s].set_index("date") for s in SYMBOLS}
    made = reconstruct(idx, early_days, halves)
    for s in SYMBOLS:
        src = live / "store" / f"{s}-1m.parquet"
        real = pd.read_parquet(src if src.exists() else bt.DATA_DIR / f"{s}-1m.parquet")
        write_parquet(minute_frame(pd.concat([made[s], real], ignore_index=True)), hy / "intraday-hf" / f"{s}-1m.parquet")
        write_parquet(long_daily[s], hy / "intraday-hf" / f"{s}-1d-yahoo.parquet")
    report["hybrid"] = {"reconstructed_days": len(early_days), "first": str(early_days[0]),
                        "end": str(long_daily["QQQ"]["date"].max()),
                        "half_days_before_2016": sorted(str(d) for d in halves if str(d) < REAL_MINUTES)}

    ext_info = {}
    for frozen in sorted((ROOT / "data" / "external").glob("*.parquet")):
        name = frozen.stem
        indices = ("VIX", "VIX3M", "TNX", "IRX", "TYX", "FVX", "MOVE", "SKEW", "VVIX")
        yahoo = {"JPY_X": "JPY=X"}.get(name, f"^{name}" if name in indices else name)
        df, info = extend_external(frozen, ROOT / "data" / "live" / "external" / frozen.name, yahoo, refresh)
        write_parquet(df, hy / "external" / frozen.name)
        ext_info[name] = info
    spy, info = extend_external(ROOT / "data" / "round3" / "yahoo" / "SPY-1d-yahoo.parquet",
                                ROOT / "data" / "live" / "round3" / "yahoo" / "SPY-1d-yahoo.parquet", "SPY", refresh)
    write_parquet(spy, hy / "round3" / "yahoo" / "SPY-1d-yahoo.parquet")
    ext_info["round3/SPY"] = info
    report["external"] = ext_info

    # ---- pseudo: reconstructed minutes for the research window ------------- #
    ps = OUT / "pseudo"
    pdays = [d for d in frozen_daily["QQQ"]["date"] if REAL_MINUTES <= str(d) <= END]
    pidx = {s: frozen_daily[s].set_index("date") for s in SYMBOLS}
    pmade = reconstruct(pidx, pdays, half_days(pdays))
    for s in SYMBOLS:
        write_parquet(minute_frame(pmade[s]), ps / "intraday-hf" / f"{s}-1m.parquet")
        shutil.copy2(bt.DATA_DIR / f"{s}-1d-yahoo.parquet", ps / "intraday-hf" / f"{s}-1d-yahoo.parquet")
    report["pseudo"] = {"reconstructed_days": len(pdays)}
    (OUT / "build_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    rep = build(ap.parse_args().refresh)
    print(f"hybrid: {rep['hybrid']['reconstructed_days']} reconstructed days from {rep['hybrid']['first']}")
    for k, v in rep["external"].items():
        print(f"  {k:12s} from {v['first']}  (+{v['added_rows']} rows, adjclose x{v['adjclose_scale']:.6f})")
    print(f"pseudo: {rep['pseudo']['reconstructed_days']} reconstructed days")
