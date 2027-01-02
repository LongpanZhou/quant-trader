"""Download daily prices of ten stock markets outside the US, and local three-month rates. Prints data checks only.

    python research/foundations/fetch_foreign.py
"""
from __future__ import annotations

import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "data" / "foreign"
FUNDS = {"China": "510300.SS", "China growth": "159915.SZ", "Japan": "1321.T", "Korea": "069500.KS", "Taiwan": "0050.TW",
         "Hong Kong": "2800.HK", "Germany": "EXS1.DE", "UK": "ISF.L", "India": "NIFTYBEES.NS", "Australia": "STW.AX"}
INDEXES = {"Japan": "^N225", "Korea": "^KS11", "Taiwan": "^TWII", "Hong Kong": "^HSI", "Germany": "^GDAXI",
           "UK": "^FTSE", "India": "^NSEI", "Australia": "^AXJO", "China": "000001.SS"}
RATES = {"China": "CN", "Japan": "JP", "Korea": "KR", "Germany": "EZ", "UK": "GB", "India": "IN", "Australia": "AU"}


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for i in range(3):
        try:
            return urllib.request.urlopen(req, timeout=25).read()
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"{url[:90]}: {err}")


def yahoo(sym: str) -> pd.DataFrame:
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1=0&period2=1798675200&interval=1d"
    r = json.loads(get(u))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")})
    d["adj"] = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    d.index = (pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(r["meta"]["exchangeTimezoneName"])
               .tz_localize(None).normalize())
    return d[~d.index.duplicated(keep="last")].dropna(subset=["open", "high", "low", "close", "adj"])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for kind, table in (("fund", FUNDS), ("index", INDEXES)):
        for name, sym in table.items():
            try:
                d = yahoo(sym)
            except Exception as e:  # noqa: BLE001
                print(kind, name, sym, "FAILED", e)
                continue
            d.to_parquet(OUT / f"{kind}-{name.replace(' ', '-')}.parquet")
            r = d.adj.pct_change()
            pc = d.close.shift()
            print(f"{kind:5s} {name:12s} {sym:13s} {d.index[0].date()}..{d.index[-1].date()} n={len(d):5d} "
                  f"gap>12d {int((pd.Series(d.index).diff().dt.days > 12).sum()):2d}  |ret|>11% {int((r.abs() > .11).sum()):2d}  "
                  f"flat bars {(d.high == d.low).mean():.3f}  open=prev close {(d.open == pc).mean():.3f}  "
                  f"low>6% under both open and close {int((d.low < d[['open', 'close']].min(axis=1) * .94).sum()):2d}  "
                  f"open outside range {int(((d.open > d.high * 1.0001) | (d.open < d.low * .9999)).sum()):3d}", flush=True)
    for name, cc in RATES.items():
        try:
            f = pd.read_csv(io.BytesIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=IR3TIB01{cc}M156N")))
            f.columns = ["date", "rate"]
            f = f[pd.to_numeric(f.rate, errors="coerce").notna()]
            f.to_csv(OUT / f"rate-{name}.csv", index=False)
            print("rate ", name, f.date.iloc[0], f.date.iloc[-1], "last", f.rate.iloc[-1], flush=True)
        except Exception as e:  # noqa: BLE001
            print("rate ", name, "FAILED", str(e)[:120], flush=True)


if __name__ == "__main__":
    main()
