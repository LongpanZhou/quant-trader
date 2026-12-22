"""Daily QQQ / TQQQ / BIL from QQQ's first trading day (1999-03-10) to the end of
the frozen research files (2026-10-23 today; read from data/intraday-hf, not
written here). research/longrun/build_data.py appends the live sessions after it.

The funds themselves, plus one explicit synthetic series:

  QQQ   real Yahoo daily bars from 1999-03-10. QQQ is the Invesco ETF that
        tracks the Nasdaq-100 total return net of its ~0.18%/yr fee. No
        synthetic QQQ is used: the real fund exists for the whole window.
  TQQQ  real Yahoo daily bars from 2010-02-11 (official inception 2010-02-09).
        Before that, synthetic from the Nasdaq-100 index's own daily OHLC
        (data/history/raw/IDX_NDX-1d.json):

            r_syn = 3 * r_NDX_total - 2 * (T-bill + swap spread)
                    - 0.94% / 252

        with a daily reset. NDX total return is the NDX price return plus the
        dividend yield implied by QQQ's adjusted/close ratio (QQQ's own fee
        added back). The swap spread is fixed at 0.80%/yr, the value that
        reproduces real TQQQ's 2010-2026 CAGR; see calibration-1999.json.
  BIL   real from 2007-05-30. Before that, synthetic: the 1-3 month T-bill
        total return from the U.S. Treasury's daily bill rates (13-week
        coupon-equivalent; ^IRX discount rate before 2002), compounded daily,
        minus the fund's 0.1352%/yr fee. This follows the Bloomberg 1-3 Month
        U.S. Treasury Bill Index that BIL tracks.

The pre-2010 TQQQ is a hypothetical. A 3x daily-reset Nasdaq-100 fund would
have been effectively wiped out by the 2000-2002 and 2008 drawdowns; the
synthetic series shows that path, and it is not used as a benchmark before
the real fund's inception. QQQ and TQQQ minute bars before 2016 are rebuilt
from daily OHLC by research/longrun/build_data.py.

From 2015-01-02 the frozen research files (data/intraday-hf/*-1d-yahoo.parquet)
are copied as they are. Earlier real rows come from the cached Yahoo downloads
in data/history/raw/, with adjclose rescaled to join the frozen files.

    python research/history/build_from_1999.py

Writes data/history/{QQQ,TQQQ,BIL}-1d-1999.parquet and calibration-1999.json.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "history" / "raw"
OUT = ROOT / "data" / "history"
FROZEN = ROOT / "data" / "intraday-hf"
sys.path.insert(0, str(ROOT / "research"))
from dates import LONG_START  # noqa: E402


def _frozen_end() -> str:
    """Last session in the frozen QQQ daily file: the output is copied from it from
    2015 on, so it ends there too (no hard-coded date)."""
    d = pd.read_parquet(FROZEN / "QQQ-1d-yahoo.parquet", columns=["date"])["date"]
    return str(pd.to_datetime(d).max().date())


START, FROZEN_START, END = LONG_START, "2015-01-02", _frozen_end()
TQQQ_START, BIL_START = "2010-02-11", "2007-05-30"
LEVERAGE, TQQQ_FEE, BIL_FEE, QQQ_FEE = 3.0, 0.0094, 0.001352, 0.0018
# Fixed all-in financing spread on the borrowed 2x (swap spread + rebalancing
# frictions). 0.80%/yr is the value that matches real TQQQ's 2010-2026 CAGR
# within 0.05%/yr; it sits inside the usual 0.50-1.00% swap-financing range.
TQQQ_SPREAD = 0.0080
COLS = ["date", "open", "high", "low", "close", "adjclose", "volume"]


def yahoo(name: str) -> pd.DataFrame:
    r = json.loads((RAW / f"{name}-1d.json").read_text(encoding="utf-8"))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({
        "date": pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d"),
        "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
        "adjclose": r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"],
        "volume": q["volume"],
    })
    df = df.dropna(subset=["close"]).drop_duplicates("date", keep="last")
    return df[(df["date"] >= START) & (df["date"] <= END)].reset_index(drop=True)


def ndx() -> pd.DataFrame:
    """Nasdaq-100 price index daily OHLC (no dividends; dividends are added below)."""
    r = json.loads((RAW / "IDX_NDX-1d.json").read_text(encoding="utf-8"))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({
        "date": pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d"),
        "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
    })
    df = df.dropna(subset=["close"]).drop_duplicates("date", keep="last")
    return df[(df["date"] >= START) & (df["date"] <= END)].reset_index(drop=True)


def frozen(sym: str, raw: bool = False) -> pd.DataFrame:
    """The frozen research file; dates as "YYYY-MM-DD" strings unless raw (datetime.date, as stored)."""
    df = pd.read_parquet(FROZEN / f"{sym}-1d-yahoo.parquet")[COLS]
    if not raw:
        df["date"] = df["date"].astype(str)
    return df


def join_real(sym: str, fresh: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Fresh Yahoo rows before 2015 + the frozen file. Fresh adjclose is rescaled
    by the mean frozen/fresh ratio over the first 20 overlapping days."""
    fz = frozen(sym)
    ov = fresh.merge(fz, on="date", suffixes=("", "_f")).head(20)
    ratio = (ov["adjclose_f"] / ov["adjclose"]).to_numpy()
    close_diff = float(np.abs(ov["close_f"] / ov["close"] - 1).max())
    early = fresh[fresh["date"] < FROZEN_START].copy()
    early["adjclose"] *= ratio.mean()
    early["volume"] = early["volume"].fillna(0).astype("int64")
    early["source"] = "real"
    fz = fz.copy()
    fz["source"] = "real"
    note = {"adjclose_scale": float(ratio.mean()), "adjclose_scale_spread": float(ratio.max() - ratio.min()),
            "close_max_rel_diff_on_overlap": close_diff}
    return pd.concat([early, fz], ignore_index=True), note


def tbill(dates: pd.Series) -> np.ndarray:
    """^IRX (percent) from the trading day before each date: nothing from the day itself."""
    s = _irx_all().set_index("date")["close"].sort_index()
    out = np.empty(len(dates))
    keys = s.index.to_numpy()
    vals = s.to_numpy()
    for i, d in enumerate(dates):
        j = np.searchsorted(keys, d, side="left") - 1  # strictly before
        out[i] = max(vals[j], 0.0) / 100 if j >= 0 else 0.02
    return out


def _irx_all() -> pd.DataFrame:
    r = json.loads((RAW / "IDX_IRX-1d.json").read_text(encoding="utf-8"))["chart"]["result"][0]
    df = pd.DataFrame({"date": pd.to_datetime(r["timestamp"], unit="s", utc=True)
                      .tz_convert("America/New_York").strftime("%Y-%m-%d"),
                       "close": r["indicators"]["quote"][0]["close"]})
    return df.dropna().drop_duplicates("date", keep="last")


def _treasury_bill_csv(year: int) -> Path | None:
    """Cached Treasury daily bill-rate CSV, downloaded on first use."""
    p = RAW / f"treasury_bills_{year}.csv"
    if p.exists() and p.stat().st_size > 0:
        return p
    url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
           f"daily-treasury-rates.csv/{year}/all?type=daily_treasury_bill_rates"
           f"&field_tdr_date_value={year}&page&_format=csv")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        if data:
            p.write_bytes(data)
            return p
    except Exception:  # noqa: BLE001 - fall back to ^IRX for this year
        return None
    return None


def treasury_bill_yields(dates: pd.Series) -> np.ndarray:
    """13-week coupon-equivalent T-bill yield (percent) from the Treasury's
    daily bill rates.  Before 2002 the Treasury files are empty, so the ^IRX
    13-week discount rate is converted to a coupon-equivalent yield."""
    frames = []
    for year in range(1999, int(END[:4]) + 1):
        p = _treasury_bill_csv(year)
        if p is None:
            continue
        try:
            d = pd.read_csv(p)
        except Exception:  # noqa: BLE001 - skip a malformed/empty year
            continue
        if "Date" not in d or "13 WEEKS COUPON EQUIVALENT" not in d:
            continue
        d["date"] = pd.to_datetime(d["Date"]).dt.strftime("%Y-%m-%d")
        d = d.set_index("date")
        frames.append(d[["13 WEEKS COUPON EQUIVALENT"]].rename(
            columns={"13 WEEKS COUPON EQUIVALENT": "y"}))
    if frames:
        tb = pd.concat(frames).sort_index()
        tb = tb[~tb.index.duplicated(keep="last")]
        tb = tb.reindex(dates).ffill()["y"].to_numpy()
    else:
        tb = np.full(len(dates), np.nan)

    irx = _irx_all().set_index("date")["close"].sort_index()
    keys, vals = irx.index.to_numpy(), irx.to_numpy()
    ce = np.empty(len(dates))
    for i, d in enumerate(dates):
        j = np.searchsorted(keys, d, side="left") - 1  # strictly before
        r = max(vals[j], 0.0) if j >= 0 else 2.0
        ce[i] = r / (1.0 - (r / 100.0) * 91.0 / 360.0)
    return np.clip(np.where(np.isfinite(tb), tb, ce), 0.0, None)


def ndx_total_return(qqq: pd.DataFrame) -> np.ndarray:
    """Daily NDX total return = NDX price return + the dividend yield implied by
    QQQ's adjusted/close ratio. QQQ total return = price return + dividends -
    QQQ fee, so adding the QQQ fee back isolates the index dividend."""
    tr = qqq["adjclose"].pct_change().fillna(0.0).to_numpy()
    px = qqq["close"].pct_change().fillna(0.0).to_numpy()
    return np.clip(tr - px + QQQ_FEE / 252, 0.0, None)


def leveraged(ndx_px: pd.DataFrame, div: np.ndarray, rate: np.ndarray, spread: float) -> pd.DataFrame:
    """Synthetic daily-reset 3x fund on NDX total return, indexed to 1.0 on day 0.

    Close:  prev * (1 + 3*(NDX close return + dividend) - financing - fee)
    Intraday legs use the same 3x transform on NDX open/high/low from the
    previous close, with the dividend added. The daily reset is the fund's
    stated objective; the borrowed 2x pays T-bill + spread.
    """
    c = ndx_px["close"].to_numpy()
    prev = np.r_[np.nan, c[:-1]]
    n = len(ndx_px)

    def leg(col: str) -> np.ndarray:
        r = ndx_px[col].to_numpy() / prev - 1.0
        r[0] = 0.0
        return 1.0 + LEVERAGE * (r + div)

    op, hi, lo = leg("open"), leg("high"), leg("low")
    close_gross = 1.0 + LEVERAGE * (c / prev - 1.0 + div)
    close_gross[0] = 1.0
    cost = ((LEVERAGE - 1) * (rate + spread) + TQQQ_FEE) / 252

    px = np.empty(n)
    o, h, low = np.empty(n), np.empty(n), np.empty(n)
    px[0] = o[0] = h[0] = low[0] = 1.0
    for i in range(1, n):
        p = px[i - 1]
        px[i] = max(p * (close_gross[i] - cost[i]), 1e-9)
        o[i] = max(p * op[i], 1e-9)
        h[i] = max(p * hi[i], 1e-9)
        low[i] = max(p * lo[i], 1e-9)
    h = np.maximum.reduce([h, o, px])
    low = np.minimum.reduce([low, o, px])
    return pd.DataFrame({"date": ndx_px["date"].to_numpy(), "open": o, "high": h, "low": low, "close": px})


def cagr(v: np.ndarray, days: int) -> float:
    return float((v[-1] / v[0]) ** (252 / days) - 1)


def daily_stats(syn: np.ndarray, real: np.ndarray) -> dict:
    sr, rr = syn[1:] / syn[:-1] - 1, real[1:] / real[:-1] - 1
    days = len(syn) - 1
    return {"syn_cagr": cagr(syn, days), "real_cagr": cagr(real, days),
            "end_ratio": float((syn[-1] / syn[0]) / (real[-1] / real[0])),
            "tracking_error": float(np.std(sr - rr) * np.sqrt(252)),
            "daily_corr": float(np.corrcoef(sr, rr)[0, 1])}


def build() -> dict:
    report: dict = {"start": START, "end": END}
    qqq, report["QQQ"] = join_real("QQQ", yahoo("QQQ"))
    cal = qqq["date"]
    if cal.duplicated().any() or not cal.is_monotonic_increasing:
        raise SystemExit("QQQ dates are not a clean calendar")

    # ---- NDX total-return inputs, aligned to QQQ's calendar ----------------
    raw_ndx = ndx().set_index("date").reindex(cal)
    missing = int(raw_ndx["close"].isna().sum())
    raw_ndx = raw_ndx.ffill().bfill()
    for k in ("open", "high", "low"):
        raw_ndx[k] = raw_ndx[k].fillna(raw_ndx["close"])
    # Yahoo's ^NDX open/high/low are stale before ~2001 (the open equals the
    # previous close on 54% of 1999 days and 15% of 2000 days, while real QQQ
    # gaps). The intraday legs come from QQQ's own open/high/low relative to its
    # previous close instead (QQQ tracks NDX; its ex-dividend drop is offset by
    # `div`, added in leveraged()). The close return stays NDX's.
    q_prev = qqq["close"].shift(1).to_numpy()
    n_prev = raw_ndx["close"].shift(1).to_numpy()
    for k in ("open", "high", "low"):
        legs = n_prev * (qqq[k].to_numpy() / q_prev)
        raw_ndx[k] = np.where(np.isfinite(legs), legs, raw_ndx[k].to_numpy())
    raw_ndx["high"] = np.maximum.reduce([raw_ndx["high"], raw_ndx["open"], raw_ndx["close"]])
    raw_ndx["low"] = np.minimum.reduce([raw_ndx["low"], raw_ndx["open"], raw_ndx["close"]])
    div = ndx_total_return(qqq)
    rate = tbill(cal)
    report["NDX"] = {"missing_qqq_dates_filled": missing, "dividend_yield_mean": float(div.mean() * 252),
                     "dividend_yield_max_day": float(div.max())}

    # ---- TQQQ: real from 2010; synthetic NDX 3x before ---------------------
    tq_real, report["TQQQ"] = join_real("TQQQ", yahoo("TQQQ"))
    ov_mask = (cal >= TQQQ_START).to_numpy()
    ov_ndx = raw_ndx[ov_mask].reset_index()
    ov_div, ov_rate = div[ov_mask], rate[ov_mask]
    real = tq_real.set_index("date").loc[ov_ndx["date"], "adjclose"].to_numpy()
    fits = []
    for spread in np.round(np.arange(0.0, 0.02001, 0.0005), 4):
        syn = leveraged(ov_ndx, ov_div, ov_rate, float(spread))["close"].to_numpy()
        fits.append({"spread": float(spread), **daily_stats(syn, real)})
    best = min(fits, key=lambda x: abs(x["syn_cagr"] - x["real_cagr"]))
    halves = {}
    mid = len(ov_ndx) // 2
    for name, sl in (("first_half", slice(0, mid + 1)), ("second_half", slice(mid, None))):
        sub = ov_ndx.iloc[sl].reset_index(drop=True)
        rr = real[sl]
        g = []
        for sp in np.round(np.arange(0.0, 0.02001, 0.0005), 4):
            sy = leveraged(sub, ov_div[sl], ov_rate[sl], float(sp))["close"].to_numpy()
            g.append((abs(cagr(sy, len(sy) - 1) - cagr(rr, len(rr) - 1)), float(sp)))
        halves[name] = {"dates": [sub["date"].iloc[0], sub["date"].iloc[-1]], "best_spread": min(g)[1]}
    used = next(x for x in fits if abs(x["spread"] - TQQQ_SPREAD) < 1e-12)
    report["TQQQ"].update({"spread_used": TQQQ_SPREAD, "fit": used, "best_fit": best,
                           "zero_spread": fits[0], "halves": halves})

    syn = leveraged(raw_ndx.reset_index(), div, rate, TQQQ_SPREAD)
    pre = (cal < TQQQ_START).to_numpy()
    j = int((~pre).argmax())  # first real TQQQ day
    first = tq_real[tq_real["date"] == TQQQ_START].iloc[0]
    # Scale so the synthetic close on the day before the join leads into the real
    # first day by the synthetic's own return for that day.
    scale_close = first["close"] / syn["close"].iloc[j]
    scale_adj = first["adjclose"] / syn["close"].iloc[j]
    tq_syn = syn[pre].copy()
    for k in ("open", "high", "low", "close"):
        tq_syn[k] *= scale_close
    tq_syn["adjclose"] = syn.loc[pre, "close"].to_numpy() * scale_adj
    tq_syn["volume"] = 0
    tq_syn["source"] = "synthetic_ndx"
    tqqq = pd.concat([tq_syn, tq_real[tq_real["date"] >= TQQQ_START]], ignore_index=True)
    report["TQQQ"]["synthetic_pre2010"] = {
        "first": str(tq_syn["date"].iloc[0]), "last": str(tq_syn["date"].iloc[-1]),
        "cagr": cagr(tq_syn["close"].to_numpy(), len(tq_syn) - 1),
        "multiple": float(tq_syn["close"].iloc[-1] / tq_syn["close"].iloc[0]),
    }
    report["TQQQ"]["full_1999_synthetic_then_real_cagr"] = cagr(
        tqqq["close"].to_numpy(), len(tqqq) - 1)

    # ---- BIL ----------------------------------------------------------------
    bil_real, report["BIL"] = join_real("BIL", yahoo("BIL"))
    pre_b = qqq["date"] < BIL_START
    jb = int((~pre_b).argmax())
    bil_yield = treasury_bill_yields(cal) / 100.0
    growth = np.ones(len(qqq))
    growth[1:] = (1.0 + bil_yield[:-1]) ** (1.0 / 252.0) - BIL_FEE / 252.0
    level = np.cumprod(growth)
    fb = bil_real[bil_real["date"] == BIL_START].iloc[0]
    b = pd.DataFrame({"date": cal[pre_b].to_numpy()})
    for k in ("open", "high", "low", "close"):
        b[k] = level[pre_b] * fb["close"] / level[jb]
    b["adjclose"] = level[pre_b] * fb["adjclose"] / level[jb]
    b["volume"] = 0
    b["source"] = "synthetic"
    bil = pd.concat([b, bil_real[bil_real["date"] >= BIL_START]], ignore_index=True)
    rb = bil_real[bil_real["date"] >= BIL_START]
    syn_b = level[jb:jb + len(rb)] / level[jb] * rb["adjclose"].iloc[0]
    syn_ret = syn_b[1:] / syn_b[:-1] - 1
    real_ret = rb["adjclose"].to_numpy()[1:] / rb["adjclose"].to_numpy()[:-1] - 1
    report["BIL"].update({
        "fee": BIL_FEE,
        "rate_source": "Treasury 13-week coupon-equivalent; ^IRX CE before 2002",
        "yield_mean_full": float(bil_yield.mean()),
        "synthetic_vs_real_cagr": [cagr(syn_b, len(syn_b) - 1),
                                   cagr(rb["adjclose"].to_numpy(), len(rb) - 1)],
        "tracking_error": float(np.std(syn_ret - real_ret) * np.sqrt(252)),
        "daily_corr": float(np.corrcoef(syn_ret, real_ret)[0, 1]),
    })

    # ---- checks -------------------------------------------------------------
    checks = {}
    for sym, df in (("QQQ", qqq), ("TQQQ", tqqq), ("BIL", bil)):
        df = df[COLS + ["source"]].reset_index(drop=True)
        df["volume"] = df["volume"].astype("int64")
        fz = frozen(sym, raw=True)
        df["date"] = pd.to_datetime(df["date"]).dt.date  # stored like the frozen files
        tail = df[df["date"] >= fz["date"].iloc[0]].reset_index(drop=True)[COLS]
        checks[sym] = {
            "rows": len(df), "first": str(df["date"].iloc[0]), "last": str(df["date"].iloc[-1]),
            "same_dates_as_qqq": bool(df["date"].astype(str).equals(cal.reset_index(drop=True))),
            "frozen_overlap_identical": bool(tail.equals(fz)),
            "nans": int(df[COLS].isna().sum().sum()),
            "nonpositive_prices": int((df[["open", "high", "low", "close", "adjclose"]] <= 0).sum().sum()),
            "high_low_ok": bool(((df["high"] >= df[["open", "close"]].max(axis=1) - 1e-9) &
                                 (df["low"] <= df[["open", "close"]].min(axis=1) + 1e-9)).all()),
            "sources": df["source"].value_counts().to_dict(),
            "largest_daily_move": float(np.abs(np.diff(np.log(df["adjclose"].to_numpy()))).max()),
        }
        tmp = OUT / f"{sym}-1d-1999.tmp"
        df.to_parquet(tmp, index=False)
        tmp.replace(OUT / f"{sym}-1d-1999.parquet")
    report["checks"] = checks
    (OUT / "calibration-1999.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = build()
    f = rep["TQQQ"]["fit"]
    z = rep["TQQQ"]["zero_spread"]
    print(f"TQQQ {TQQQ_START}..{END}: spread {f['spread']:.2%} -> synthetic {f['syn_cagr']:.2%} vs real "
          f"{f['real_cagr']:.2%}/yr, end ratio {f['end_ratio']:.3f}, tracking error {f['tracking_error']:.2%}, "
          f"corr {f['daily_corr']:.5f}")
    print(f"  best fit: {rep['TQQQ']['best_fit']['spread']:.2%} -> {rep['TQQQ']['best_fit']['syn_cagr']:.2%}/yr")
    print(f"  with no spread: {z['syn_cagr']:.2%}/yr, end ratio {z['end_ratio']:.3f}")
    print(f"  best spread by half: {rep['TQQQ']['halves']}")
    p = rep["TQQQ"]["synthetic_pre2010"]
    print(f"  synthetic 1999..2010: {p['cagr']:.2%}/yr, x{p['multiple']:.4f}")
    print(f"  full 1999..2026 synthetic-then-real CAGR: {rep['TQQQ']['full_1999_synthetic_then_real_cagr']:.2%}")
    print(f"NDX dividend yield used: {rep['NDX']['dividend_yield_mean']:.2%}/yr, "
          f"filled QQQ dates {rep['NDX']['missing_qqq_dates_filled']}")
    print(f"BIL synthetic vs real CAGR 2007-2026: {rep['BIL']['synthetic_vs_real_cagr']}")
    for s, c in rep["checks"].items():
        print(s, c)
