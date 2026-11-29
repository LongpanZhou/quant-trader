# Long daily history: QQQ, TQQQ, BIL back to 1985

> **Current 1999+ pipeline:** `build_from_1999.py` builds the website's long-run
> data. It constructs pre-2010 TQQQ from the Nasdaq-100 index's own daily OHLC
> (3x daily reset, 2x financing, 0.94% fee), not from `3 x QQQ`. The 1985
> builder below is the older, separate series used by the Rust bot.

`build_long_history.py` builds daily QQQ, TQQQ and BIL from 1985-10-01 to
2026-10-23, the end of the frozen research data, so strategies can be
backtested on about 41 years instead of about 11.

```
python research/history/build_long_history.py            # build from the cached raw data
python research/history/build_long_history.py --refresh  # download Yahoo again first
```

**Daily data only.** Free minute data before 2016 does not exist in this
project, and the script does not make up minute bars. Intraday or minute
strategies still start on 2016-01-04.

## Outputs (`data/history/`)

| file | contents |
|---|---|
| `QQQ-1d-long.parquet`, `TQQQ-1d-long.parquet`, `BIL-1d-long.parquet` | `date, open, high, low, close, adjclose, volume, source` (same columns and types as `data/intraday-hf/*-1d-yahoo.parquet`, plus `source`) |
| `calibration.json` | assumptions, how synthetic data compares with real data where both exist, sanity checks |
| `raw/*.json` | cached Yahoo chart API responses (QQQ, TQQQ, BIL, ^NDX, ^IRX, ^GSPC). The build reads only these files, so it is deterministic. |

`source` is one of `real`, `ndx-derived` or `synthetic`. All three files have
10,346 rows on the same dates.

| symbol | segment | dates | source |
|---|---|---|---|
| QQQ | ^NDX scaled to QQQ | 1985-10-01 .. 1999-03-09 | `ndx-derived` |
| QQQ | Yahoo QQQ | 1999-03-10 .. 2014-12-31 | `real` |
| QQQ | frozen file, copied unchanged | 2015-01-02 .. 2026-10-23 | `real` |
| TQQQ | 3x daily-reset fund on long QQQ total return | 1985-10-01 .. 2010-02-10 | `synthetic` |
| TQQQ | Yahoo TQQQ, then the frozen file | 2010-02-11 .. 2026-10-23 | `real` |
| BIL | ^IRX T-bill accrual | 1985-10-01 .. 2007-05-29 | `synthetic` |
| BIL | Yahoo BIL, then the frozen file | 2007-05-30 .. 2026-10-23 | `real` |

Use `adjclose` (total return) for backtests. `close` is a price-only series.
The 1-minute files are not extended.

## Method

### Real segments
Yahoo daily data includes `adjclose`. From 2015-01-02 on, the rows are the
frozen files copied unchanged. Before that, Yahoo's newly downloaded
`adjclose` is multiplied by one constant (frozen/fresh on 2015-01-02; the
factor is 1 ± 3e-7) so the series runs on continuously. Yahoo restates
adjusted prices after each dividend. On the overlap, the newly downloaded
raw closes match the frozen closes exactly. The script stops with an error
if they don't, for example after a split.

### QQQ before 1999-03-10 (`ndx-derived`)
- Price (`close`): ^NDX daily return minus QQQ's expense ratio (0.20%/yr ÷ 252).
  It is chained backwards from QQQ's real close on 1999-03-10, so the two
  series meet with no jump. OHLC are scaled by the same factor on each bar.
- Total return (`adjclose`): ^NDX return + (dividend yield − expense) ÷ 252,
  with an **assumed dividend yield of 0.5%/yr**. It is chained backwards from
  QQQ's real `adjclose`.
  - Why: no free Nasdaq-100 total-return series goes back that far (^XNDX is
    not on Yahoo). QQQ paid no dividend at all until Dec 2003, so the index
    yield around 1999 was below the 0.18-0.20% fee. QQQ's dividend yield was
    about 0.3-0.9% in 2005-2011. A growth index in 1985-1995, when yields were
    generally higher, was probably around 0.3-1%. 0.5% is a middle value.
  - Sensitivity: each ±0.5%/yr of yield changes the 1985-1999 CAGR by about
    ±0.5%/yr. That is small next to NDX's price CAGR in those years, which was
    above 20%.
- `volume` is 0: index volume is not QQQ volume.
- The ^NDX trading dates match ^GSPC (the NYSE calendar) exactly for 1985-1999.

### TQQQ before 2010-02-11 (`synthetic`)
This is the same formula as `synthetic_series` in `src/backtest.rs`:

```
r_fund = L*r_QQQ_TR - (L-1)*(IRX + spread)/252 - fee/252      L = 3, fee = 0.95%/yr
open   = prev_close_fund * (1 + L*(open_QQQ/prev_close_QQQ - 1))   # as in Rust, no costs
```

- `r_QQQ_TR` is the close-to-close return of the long QQQ `adjclose`. The
  QQQ bars are scaled by adjclose/close, as `src/yahoo.rs` does.
- IRX is the last ^IRX close strictly before the bar's timestamp, ≥ 0, with 2%
  if none exists. This is the same lookup Rust uses.
- High and low use the same 3x mapping of QQQ's high and low, widened to cover
  open and close. These are only approximate, because an intraday path does
  not lever linearly.
- The series is scaled to TQQQ's real `adjclose` on 2010-02-11. `close` =
  `adjclose` × (real close/adjclose on that day), a constant ratio.
- There is no price floor. The synthetic fund falls about 99.95% from
  2000-03-10 to 2002-10-09, which a real 3x fund would also have done.
  `volume` is 0.

### BIL before 2007-05-30 (`synthetic`)
`r = (IRX − 0.1356%)/252` per trading day, with the same IRX lookup. OHLC all
equal the close.

## Calibration: synthetic TQQQ vs real TQQQ, 2010-02-11 .. 2026-10-23

The synthetic series here is built from real QQQ only (4,201 days, 16.7
years) and compared with real TQQQ `adjclose`.

| cost assumption | CAGR synthetic | CAGR real | CAGR gap | terminal ratio syn/real | tracking error (ann.) | daily corr |
|---|---|---|---|---|---|---|
| fee 0.95%, spread 0 (Rust default now) | 42.87% | 41.35% | **+1.52%/yr** | 1.195 | 2.93% | 0.99896 |
| **fee 0.95%, spread 0.55% (chosen)** | 41.31% | 41.35% | **−0.04%/yr** | 0.995 | 2.93% | 0.99896 |

- The spread was picked from a grid (0-2%, steps of 0.05%) as the value with
  the smallest gap in CAGR. Financing at T-bill + 0.55% on the borrowed 2x is
  realistic for swaps. It also absorbs real fund costs the formula leaves out:
  swap and trading costs, cash drag, and the fact that TQQQ tracks NDX while
  the synthetic levers QQQ's after-fee return.
- Tracking error of 2.9%/yr comes mostly from noise in daily closing prices
  (market price vs. NAV, and when the close is printed). It is not drift. The
  daily correlation is 0.999. Tracking error of the overnight gap (open vs.
  previous close) is 2.9%/yr.
- Yearly log gap with spread 0.55% (synthetic − real, %): 2010 −0.47, 2011
  −0.58, 2012 −1.27, 2013 −0.51, 2014 −0.40, 2015 −0.59, 2016 −0.80, 2017
  −0.31, 2018 −0.04, 2019 −0.36, 2020 +1.07, 2021 +0.13, 2022 +0.85, 2023
  +0.43, 2024 +0.64, 2025 +1.02, 2026 +0.67.
  - **Caveat:** the gap is not steady. With this spread the synthetic fund
    trails the real one by about 0.6%/yr in 2010-2017 (low rates, calm
    markets). It beats it by about 0.7%/yr in 2020-2026 (high volatility, and
    T-bills at 4-5% in 2023-25). Calibrated on each half alone, the best spread
    would be roughly 0.2% and 0.9%. Before 2010, T-bills were often 5-8% and
    markets were very volatile (1987, 2000-02, 2008), so the synthetic
    TQQQ is **probably slightly optimistic** there, by up to about 0.5-1%/yr.
- **To make Rust match:** add `synthetic_spread_pct = 0.0055` to a
  `bot-synthetic.toml`. With the current default of 0 the Rust synthetic is
  1.5%/yr too generous. This file is not edited here.

BIL check over 2007-05-30 .. 2026-10-23: synthetic CAGR 1.35% vs real 1.40%
(gap −0.05%/yr). Tracking error is 0.47%/yr, which is daily noise in a cash
fund's price.

## Sanity checks (in `calibration.json` → `checks`)
- On 2015-01-02 .. 2026-10-23 all columns (open/high/low/close/adjclose/volume)
  are **identical** to the frozen `data/intraday-hf/*-1d-yahoo.parquet` for
  QQQ, TQQQ and BIL (2,970 rows each).
- No NaNs, no zero or negative prices, no duplicate dates.
- Calendar: every ^GSPC (NYSE) trading day from 1985-10-01 to 2026-10-23 is
  present, and there are no extra days. All three files have identical dates.
  The longest gap is 7 calendar days (the 2001-09-11 closure).

## Caveats
- **Opens before about 2000 are not real.** In Yahoo's ^NDX data the open
  equals the previous close on 80-99% of days from 1985 to 1998 (54% in
  1999). So for ndx-derived QQQ and synthetic TQQQ, a "fill at next open"
  backtest before about 2000 really fills at the previous close, and the
  overnight gap is lost. High and low in those years are reasonable but
  unverified. Daily close-to-close signals with close fills are the most
  reliable use of the long history.
- The pre-1999 QQQ dividend yield (0.5%) is an assumption, not data.
- Real QQQ trailed ^NDX by more than its fee in 1999-2002 (−0.3% to −1.7%/yr
  in price terms). That is in the real data and is left as it is.
- The synthetic TQQQ cost model is fit to one period (see the calibration
  caveat). It ignores swap counterparty limits and any rebalancing at times
  other than the close.
- The data ends at the frozen end date, 2026-10-23, even though the raw cache
  runs to 2026-11-27, to stay in line with the 1-minute research files.

## The 1999 build (`build_from_1999.py`)

A second build starts on QQQ's first trading day, 1999-03-10. It uses the real
QQQ fund, the Nasdaq-100 index's own daily OHLC for pre-2010 TQQQ, and the U.S.
Treasury's daily bill rates for pre-2007 BIL.

    python research/history/build_from_1999.py

| file | 1999-03-10 .. | then real from |
|---|---|---|
| `data/history/QQQ-1d-1999.parquet` | real QQQ | (all real) |
| `data/history/TQQQ-1d-1999.parquet` | synthetic 3x NDX, spread 0.80%, fee 0.94% | 2010-02-11 |
| `data/history/BIL-1d-1999.parquet` | synthetic 1-3 month T-bill, fee 0.1352% | 2007-05-30 |

6,950 rows each, all on the same dates. From 2015-01-02 they are identical to
the frozen research files, with no NaNs and no non-positive prices; every high
and low brackets its open and close. Fit results and checks are in
`data/history/calibration-1999.json`.

### TQQQ

```
r_syn = 3 * (NDX price return + NDX dividend yield)
        - 2 * (T-bill + 0.80%) - 0.94%,   daily reset
```

- NDX dividend yield is implied by QQQ's adjusted/close ratio, with QQQ's own
  0.18%/yr fee added back. Mean: 0.80%/yr.
- The 0.80% financing spread is fixed, not fitted per year. It is the value
  that reproduces real TQQQ's 2010-2026 CAGR; the halves fit 0.60% and 0.95%.
- **Fit:** synthetic 41.41%/yr vs real 41.44%/yr over 2010-2026, ending ratio
  0.998, tracking error 3.75%/yr, daily correlation 0.99840.
- **What synthetic TQQQ went through:** -99.95% from the March 2000 peak to
  the October 2002 low, and -94.6% from October 2007 to March 2009. The
  1999-2010 leg ends at 0.55% of its starting value (-37.95%/yr), so buy-and-hold
  from 1999 to 2026 ends only 1.85x up. A real 3x fund would likely have been
  closed in 2002 or 2008; this is a hypothetical, not a tradable history.

### BIL

BIL tracks the Bloomberg 1-3 Month U.S. Treasury Bill Index (official gross
expense ratio 0.1352%). Before its 2007-05-30 inception, the synthetic series
compounds the Treasury's 13-week coupon-equivalent bill rate daily, minus the
fee. Before 2002 the Treasury daily bill files are unavailable, so the ^IRX
13-week discount rate is converted to a coupon-equivalent yield.

- **Fit:** synthetic 1.378%/yr vs real 1.403%/yr over 2007-2026 (gap 0.025%/yr),
  tracking error 0.47%/yr. The daily correlation is low (0.24) because a cash
  fund's NAV is flat between distributions while the synthetic accrues daily;
  the CAGR and cumulative path are the meaningful checks.
- **Pre-2007:** 3.17%/yr, which is the T-bill path of 1999-2007.
- The synthetic `close` is a total-return level, not a distributable NAV; the
  earlier T-bill accrual method (^IRX minus 0.1356%) is still used by the
  separate 1985 builder.
