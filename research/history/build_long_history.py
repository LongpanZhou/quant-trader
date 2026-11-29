"""Build long daily QQQ / TQQQ / BIL histories (back to 1985) for backtests.

Outputs (data/history/):
  QQQ-1d-long.parquet   real QQQ from 1999-03-10; before that the Nasdaq-100
                        index (^NDX) scaled to QQQ at the join, with an
                        approximate dividend yield and QQQ's expense ratio.
  TQQQ-1d-long.parquet  real TQQQ from 2010-02-11; before that a synthetic
                        daily-reset 3x fund on the long QQQ total return
                        (same formula as the Rust bot's synthetic_series).
  BIL-1d-long.parquet   real BIL from 2007-05-30; before that T-bill accrual
                        from ^IRX minus BIL's expense ratio.
  calibration.json      synthetic-vs-real overlap statistics.

Columns match data/intraday-hf/*-1d-yahoo.parquet (date, open, high, low,
close, adjclose, volume) plus `source` = real / ndx-derived / synthetic.
From 2015-01-02 to 2026-10-23 the rows are copied unchanged from the frozen
files, so results on that window are identical to the existing research.

DAILY DATA ONLY. No minute bars exist before 2016 in this project and none
are fabricated here.

Raw Yahoo responses are cached in data/history/raw/; the build is
deterministic given that cache. Re-download with --refresh.

    python research/history/build_long_history.py [--refresh]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "data" / "intraday-hf"
OUT = ROOT / "data" / "history"
RAW = OUT / "raw"
NY = "America/New_York"

SYMBOLS = ["QQQ", "TQQQ", "BIL", "^NDX", "^IRX", "^GSPC"]  # ^GSPC: calendar check only
P1 = 473385600  # 1985-01-01

# ---- assumptions (see research/history/README.md) ----
QQQ_JOIN = "1999-03-10"        # QQQ inception (first real bar)
TQQQ_JOIN = "2010-02-11"       # TQQQ inception
BIL_JOIN = "2007-05-30"        # BIL inception
NDX_DIV_YIELD = 0.005          # assumed Nasdaq-100 dividend yield before 1999, per year
QQQ_EXPENSE = 0.0020           # QQQ expense ratio, per year
LEVERAGE = 3.0
TQQQ_FEE = 0.0095              # fund fee used by the Rust bot (synthetic_fee_pct)
BIL_EXPENSE = 0.001356         # BIL gross expense ratio
CAL_START, CAL_END = TQQQ_JOIN, "2026-10-23"
SPREAD_GRID = np.round(np.arange(0.0, 0.0201, 0.0005), 4)


# ---------------------------------------------------------------- download --
def raw_path(sym: str) -> Path:
    return RAW / f"{sym.replace('^', 'IDX_')}-1d.json"


def download(sym: str) -> None:
    q = urllib.parse.quote(sym)
    p2 = int(time.time()) + 86400
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?period1={P1}&period2={p2}"
           f"&interval=1d&includePrePost=false&events=div%2Csplit")
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.load(r)
            if not body["chart"]["result"]:
                raise RuntimeError(body["chart"]["error"])
            RAW.mkdir(parents=True, exist_ok=True)
            raw_path(sym).write_text(json.dumps(body), encoding="utf-8")
            return
        except Exception as exc:  # noqa: BLE001 - retry network errors
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"download failed for {sym}: {last}")


def load_raw(sym: str) -> pd.DataFrame:
    r = json.loads(raw_path(sym).read_text(encoding="utf-8"))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
    ts = pd.to_datetime(r["timestamp"], unit="s", utc=True)
    df = pd.DataFrame({
        "ts": ts,
        "date": ts.tz_convert(NY).date,
        "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
        "adjclose": adj, "volume": q["volume"],
    }).dropna(subset=["close"])
    df = df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
    return df


def frozen(sym: str) -> pd.DataFrame:
    return pd.read_parquet(FROZEN / f"{sym}-1d-yahoo.parquet")


# ------------------------------------------------------------------ helpers --
def d(s: str):
    return pd.Timestamp(s).date()


def irx_at(bars_ts: pd.Series, irx: pd.DataFrame) -> np.ndarray:
    """^IRX (fraction) from the last ^IRX bar whose timestamp is strictly before
    each bar's timestamp; 2% when none. Mirrors src/backtest.rs synthetic_series."""
    def secs(x):
        t = pd.to_datetime(pd.Series(x).reset_index(drop=True), utc=True)
        return (t - pd.Timestamp(0, tz="UTC")) // pd.Timedelta("1s")
    left = pd.DataFrame({"ts": secs(bars_ts)}).reset_index()
    right = pd.DataFrame({"ts": secs(irx["ts"]), "close": irx["close"].to_numpy()}).sort_values("ts")
    m = pd.merge_asof(left.sort_values("ts"), right, on="ts", direction="backward",
                      allow_exact_matches=False).sort_values("index")
    rate = (m["close"].to_numpy() / 100.0)
    rate = np.where(np.isnan(rate), 0.02, np.maximum(rate, 0.0))
    return rate


def synthetic_tr(index: pd.DataFrame, irx: pd.DataFrame, lev: float, fee: float, spread: float):
    """Daily-reset leveraged fund on a total-return index (adjusted OHLC).

    r_fund = L*r_index - (L-1)*(T-bill + spread)/252 - fee/252   (close to close)
    open   = prev * (1 + L*(open_index/prev_close_index - 1))      (no costs, as in Rust)
    high/low use the same mapping of the index's high/low, widened to cover open/close.
    Returns (open, high, low, close) arrays starting at 100.
    """
    c = index["c"].to_numpy()
    r = np.empty_like(c)
    r[0] = 0.0
    r[1:] = c[1:] / c[:-1] - 1.0
    rate = irx_at(index["ts"], irx)
    step = 1.0 + lev * r - (lev - 1.0) * (rate + spread) / 252.0 - fee / 252.0
    step[0] = 1.0
    close = 100.0 * np.cumprod(step)
    prev = np.r_[100.0, close[:-1]]
    prev_c = np.r_[c[0], c[:-1]]

    def mapped(col):
        x = index[col].to_numpy()
        return prev * (1.0 + lev * (x / prev_c - 1.0))

    o, h, lo = mapped("o"), mapped("h"), mapped("l")
    o[0] = h[0] = lo[0] = close[0]
    hi = np.maximum.reduce([h, lo, o, close])
    low = np.minimum.reduce([h, lo, o, close])
    return o, hi, low, close


def adjusted_index(df: pd.DataFrame) -> pd.DataFrame:
    """OHLC scaled by adjclose/close (total-return bars), as src/yahoo.rs does."""
    k = df["adjclose"] / df["close"]
    return pd.DataFrame({"ts": df["ts"].values, "date": df["date"].values,
                         "o": (df["open"] * k).values, "h": (df["high"] * k).values,
                         "l": (df["low"] * k).values, "c": df["adjclose"].values})


def ann_stats(syn: np.ndarray, real: np.ndarray, dates) -> dict:
    rs, rr = syn[1:] / syn[:-1] - 1, real[1:] / real[:-1] - 1
    years = (pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days / 365.25
    cs = (syn[-1] / syn[0]) ** (1 / years) - 1
    cr = (real[-1] / real[0]) ** (1 / years) - 1
    yr = pd.Series(np.r_[np.nan, np.log1p(rs) - np.log1p(rr)], index=pd.to_datetime(list(dates)))
    yearly = (yr.groupby(yr.index.year).sum() * 100).round(3)
    return {
        "days": int(len(syn)), "years": round(years, 2),
        "tracking_error_ann_pct": round(float(np.std(rs - rr, ddof=1) * np.sqrt(252) * 100), 3),
        "daily_corr": round(float(np.corrcoef(rs, rr)[0, 1]), 5),
        "cagr_synthetic_pct": round(cs * 100, 3), "cagr_real_pct": round(cr * 100, 3),
        "cagr_gap_pct": round((cs - cr) * 100, 3),
        "terminal_ratio_syn_over_real": round(float((syn[-1] / syn[0]) / (real[-1] / real[0])), 4),
        "yearly_log_gap_pct": {str(k): float(v) for k, v in yearly.items()},
    }


def finish(df: pd.DataFrame) -> pd.DataFrame:
    df = df[["date", "open", "high", "low", "close", "adjclose", "volume", "source"]].copy()
    df["volume"] = df["volume"].fillna(0).astype("int64")
    return df.sort_values("date").reset_index(drop=True)


def splice_frozen(sym: str, fresh: pd.DataFrame, cols_src: str) -> tuple[pd.DataFrame, float]:
    """Fresh Yahoo rows before the frozen file's start + the frozen file verbatim.
    Fresh adjclose is rescaled to continue the frozen adjclose (Yahoo restates
    adjusted prices after every dividend)."""
    fz = frozen(sym)
    ov = fz.merge(fresh, on="date", suffixes=("", "_y"))
    close_diff = float((ov["close"] - ov["close_y"]).abs().max())
    if close_diff > 1e-6:
        raise RuntimeError(f"{sym}: fresh Yahoo closes differ from the frozen file "
                           f"(max {close_diff}); a split since the freeze? refusing to splice")
    first = fz["date"].min()
    head = ov[ov["date"] == first].iloc[0]
    ratio = head["adjclose"] / head["adjclose_y"]
    pre = fresh[fresh["date"] < first].copy()
    pre["adjclose"] = pre["adjclose"] * ratio
    pre["source"] = cols_src
    fz = fz.copy()
    fz["source"] = "real"
    return pd.concat([pre, fz], ignore_index=True), float(ratio)


# -------------------------------------------------------------------- build --
def build(refresh: bool) -> dict:
    for s in SYMBOLS:
        if refresh or not raw_path(s).exists():
            print(f"downloading {s}")
            download(s)
    qqq_y, tqqq_y, bil_y = load_raw("QQQ"), load_raw("TQQQ"), load_raw("BIL")
    ndx, irx, spx = load_raw("^NDX"), load_raw("^IRX"), load_raw("^GSPC")
    end = frozen("QQQ")["date"].max()
    report: dict = {"assumptions": {
        "ndx_dividend_yield": NDX_DIV_YIELD, "qqq_expense": QQQ_EXPENSE, "leverage": LEVERAGE,
        "tqqq_fee": TQQQ_FEE, "bil_expense": BIL_EXPENSE}, "raw_cached_last_bar": {}}
    for name, df in [("QQQ", qqq_y), ("TQQQ", tqqq_y), ("BIL", bil_y), ("^NDX", ndx),
                     ("^IRX", irx), ("^GSPC", spx)]:
        report["raw_cached_last_bar"][name] = str(df["date"].max())

    # ---- QQQ: real (fresh <2015 + frozen) ----
    qreal, qratio = splice_frozen("QQQ", qqq_y, "real")
    assert qreal["date"].min() == d(QQQ_JOIN), qreal["date"].min()
    # ---- QQQ: NDX-derived before the join ----
    j = d(QQQ_JOIN)
    n = ndx[ndx["date"] <= j].reset_index(drop=True)
    pr = n["close"].to_numpy()
    r = np.r_[0.0, pr[1:] / pr[:-1] - 1.0]
    price_step = 1.0 + r - QQQ_EXPENSE / 252.0                   # price (NAV) return
    tr_step = 1.0 + r + (NDX_DIV_YIELD - QQQ_EXPENSE) / 252.0    # total return
    price_step[0] = tr_step[0] = 1.0
    p_lvl, t_lvl = np.cumprod(price_step), np.cumprod(tr_step)
    jrow = qreal.iloc[0]
    k_close = jrow["close"] / p_lvl[-1]
    k_adj = jrow["adjclose"] / t_lvl[-1]
    close = p_lvl * k_close
    scale = close / pr  # bar-by-bar factor mapping NDX points to QQQ price
    der = pd.DataFrame({
        "ts": n["ts"], "date": n["date"],
        "open": n["open"] * scale, "high": n["high"] * scale, "low": n["low"] * scale,
        "close": close, "adjclose": t_lvl * k_adj, "volume": 0, "source": "ndx-derived",
    }).iloc[:-1]  # the join day itself is real
    qqq = finish(pd.concat([der, qreal], ignore_index=True))
    # timestamps for the Rust-style rate lookup (09:30 ET bar start)
    ts_map = pd.concat([ndx[["date", "ts"]], qqq_y[["date", "ts"]]]).drop_duplicates("date", keep="last")
    qqq_ts = qqq[["date"]].merge(ts_map, on="date", how="left")["ts"]
    if qqq_ts.isna().any():  # frozen dates missing from fresh download: 09:30 ET
        miss = qqq_ts.isna()
        qqq_ts[miss] = pd.to_datetime(qqq.loc[miss, "date"]).dt.tz_localize(NY) + pd.Timedelta("9h30min")
    qqq_ts = pd.to_datetime(qqq_ts, utc=True)
    report["QQQ"] = {"adjclose_rescale_fresh_to_frozen": qratio,
                     "join_ndx_points": float(pr[-1]), "join_qqq_close": float(jrow["close"])}

    # ---- TQQQ: real ----
    treal, tratio = splice_frozen("TQQQ", tqqq_y, "real")
    assert treal["date"].min() == d(TQQQ_JOIN), treal["date"].min()
    irx = irx.copy()
    irx["ts"] = pd.to_datetime(irx["ts"], utc=True)

    idx = adjusted_index(qqq.assign(ts=qqq_ts))
    # ---- calibration on the overlap (synthetic built from real QQQ only) ----
    ov_mask = (idx["date"] >= d(CAL_START)) & (idx["date"] <= d(CAL_END))
    ov_idx = idx[ov_mask].reset_index(drop=True)
    real_tq = treal.set_index("date").loc[ov_idx["date"], "adjclose"].to_numpy()
    grid = []
    for sp in SPREAD_GRID:
        c = synthetic_tr(ov_idx, irx, LEVERAGE, TQQQ_FEE, sp)[3]
        st = ann_stats(c, real_tq, ov_idx["date"].to_numpy())
        grid.append((float(sp), st))
    best_sp, best = min(grid, key=lambda g: abs(g[1]["cagr_gap_pct"]))
    rust_default = grid[0][1]
    report["TQQQ_calibration"] = {
        "window": [CAL_START, CAL_END],
        "rust_default_fee0.95_spread0": rust_default,
        "chosen_spread": best_sp,
        "chosen": best,
        "grid_cagr_gap_pct": {f"{g[0]:.4f}": g[1]["cagr_gap_pct"] for g in grid},
    }
    # Open-to-open check of the synthetic open mapping
    o_syn = synthetic_tr(ov_idx, irx, LEVERAGE, TQQQ_FEE, best_sp)
    tq_ov = treal.set_index("date").loc[ov_idx["date"]]
    k_real = (tq_ov["adjclose"] / tq_ov["close"]).to_numpy()
    real_open_gap = (tq_ov["open"].to_numpy() * k_real)[1:] / real_tq[:-1] - 1
    syn_open_gap = o_syn[0][1:] / o_syn[3][:-1] - 1
    report["TQQQ_calibration"]["overnight_gap_tracking_error_ann_pct"] = round(
        float(np.std(syn_open_gap - real_open_gap, ddof=1) * np.sqrt(252) * 100), 3)

    # ---- TQQQ: synthetic before the join ----
    pre_idx = idx[idx["date"] <= d(TQQQ_JOIN)].reset_index(drop=True)
    o, h, lo, c = synthetic_tr(pre_idx, irx, LEVERAGE, TQQQ_FEE, best_sp)
    trow = treal.iloc[0]
    ka = trow["adjclose"] / c[-1]
    kc = trow["close"] / trow["adjclose"]
    syn = pd.DataFrame({
        "date": pre_idx["date"], "open": o * ka * kc, "high": h * ka * kc, "low": lo * ka * kc,
        "close": c * ka * kc, "adjclose": c * ka, "volume": 0, "source": "synthetic",
    }).iloc[:-1]
    tqqq = finish(pd.concat([syn, treal], ignore_index=True))
    report["TQQQ"] = {"adjclose_rescale_fresh_to_frozen": tratio}

    # ---- BIL: real + T-bill accrual before 2007-05-30 ----
    breal, bratio = splice_frozen("BIL", bil_y, "real")
    assert breal["date"].min() == d(BIL_JOIN), breal["date"].min()
    rate = irx_at(qqq_ts, irx)
    b_step = 1.0 + (rate - BIL_EXPENSE) / 252.0
    b_lvl = pd.Series(np.cumprod(np.r_[1.0, b_step[1:]]), index=qqq["date"])
    # calibration on the overlap
    bov = breal[breal["date"] <= d(CAL_END)]
    bl = b_lvl.loc[bov["date"]].to_numpy()
    report["BIL_calibration"] = ann_stats(bl, bov["adjclose"].to_numpy(), bov["date"].to_numpy())
    report["BIL_calibration"].pop("yearly_log_gap_pct")
    brow = breal.iloc[0]
    pre_b = b_lvl[b_lvl.index <= d(BIL_JOIN)]
    adj_b = pre_b.to_numpy() * brow["adjclose"] / pre_b.iloc[-1]
    close_b = adj_b * brow["close"] / brow["adjclose"]
    bsyn = pd.DataFrame({"date": pre_b.index, "open": close_b, "high": close_b, "low": close_b,
                         "close": close_b, "adjclose": adj_b, "volume": 0,
                         "source": "synthetic"}).iloc[:-1]
    bil = finish(pd.concat([bsyn, breal], ignore_index=True))
    report["BIL"] = {"adjclose_rescale_fresh_to_frozen": bratio}

    # ---------------------------------------------------------- checks --
    checks = {}
    for sym, df in [("QQQ", qqq), ("TQQQ", tqqq), ("BIL", bil)]:
        fz = frozen(sym)
        m = fz.merge(df, on="date", suffixes=("", "_l"))
        cols = ["open", "high", "low", "close", "adjclose", "volume"]
        exact = all((m[c] == m[f"{c}_l"]).all() for c in cols) and len(m) == len(fz)
        num = df[["open", "high", "low", "close", "adjclose"]]
        checks[sym] = {
            "rows": len(df), "first": str(df["date"].min()), "last": str(df["date"].max()),
            "frozen_overlap_identical": bool(exact),
            "nans": int(df.isna().sum().sum()), "nonpositive": int((num <= 0).sum().sum()),
            "duplicate_dates": int(df["date"].duplicated().sum()),
            "segments": {s: [str(g["date"].min()), str(g["date"].max()), len(g)]
                         for s, g in df.groupby("source", sort=False)},
        }
    # trading-day calendar: ^GSPC (NYSE) days up to the frozen end, from 1985-10-01
    cal = spx[(spx["date"] >= qqq["date"].min()) & (spx["date"] <= end)]["date"]
    qd = set(qqq["date"])
    checks["calendar"] = {
        "nyse_days_missing_from_QQQ": sorted(str(x) for x in set(cal) - qd),
        "QQQ_days_not_on_NYSE": sorted(str(x) for x in qd - set(cal)),
        "TQQQ_dates_equal_QQQ": bool((tqqq["date"].values == qqq["date"].values).all()),
        "BIL_dates_equal_QQQ": bool((bil["date"].values == qqq["date"].values).all()),
        "max_calendar_gap_days": int(pd.Series(pd.to_datetime(qqq["date"])).diff().dt.days.max()),
    }
    report["checks"] = checks

    for sym, df in [("QQQ", qqq), ("TQQQ", tqqq), ("BIL", bil)]:
        df = df[df["date"] <= end]
        tmp = OUT / f"{sym}-1d-long.tmp"
        df.to_parquet(tmp, index=False)
        tmp.replace(OUT / f"{sym}-1d-long.parquet")
    (OUT / "calibration.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="re-download raw Yahoo data")
    args = ap.parse_args()
    rep = build(args.refresh)
    cal = rep["TQQQ_calibration"]
    print(json.dumps(rep["checks"], indent=1))
    print("TQQQ Rust default (fee 0.95%, spread 0):",
          {k: v for k, v in cal["rust_default_fee0.95_spread0"].items() if k != "yearly_log_gap_pct"})
    print(f"TQQQ chosen spread {cal['chosen_spread']:.4f}:",
          {k: v for k, v in cal["chosen"].items() if k != "yearly_log_gap_pct"})
    print("BIL:", rep["BIL_calibration"])
    bad = [s for s in ("QQQ", "TQQQ", "BIL") if not rep["checks"][s]["frozen_overlap_identical"]
           or rep["checks"][s]["nans"] or rep["checks"][s]["duplicate_dates"]]
    if bad or rep["checks"]["calendar"]["nyse_days_missing_from_QQQ"]:
        print("CHECKS FAILED:", bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
