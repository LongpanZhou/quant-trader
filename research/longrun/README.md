# Long-run tests, 1999 to now

Every strategy in `research/strategies/` was built and published on 1-minute
data from 2016-01-04. This folder runs the same code from QQQ's first trading
day, 1999-03-10, to the newest session in the paper trader's live data
(`data/live/`, currently 2026-11-27). Free minute data does not go back that far, so these runs are
**approximations**, and each one is graded for how far it can be trusted.

```powershell
python research/history/build_from_1999.py   # daily QQQ/TQQQ/BIL from 1999 (data/history/)
python research/longrun/build_data.py        # long-run datasets (data/longrun/)
python research/longrun/run.py               # every strategy, both datasets (~15 min)
python research/longrun/inverse_check.py <slug...>  # signal-complement curves
python research/longrun/inverse_default.py   # default-window inverse results
python research/longrun/export_web.py        # website long-run files + RESULTS.md
python research/longrun/earliest.py          # data_from / run_from table
python research/export_compare_full.py       # 2016-2026 all-strategies data
node web/scripts/split-compare.mjs           # all.min.json + per-strategy curve files
python research/export_research_rebuild.py   # library cards
python research/export_web_catalog.py        # catalog cards pick up the long-run numbers
python research/export_research_detail.py    # strategy pages and briefs
python research/write_manifest.py            # web/public/data/manifest.json (asOf = newest published session)
```

## How the data is made

| | before 2016 | from 2016 |
|---|---|---|
| QQQ daily | real (from 1999-03-10) | real (frozen research file) |
| TQQQ daily | synthetic 3x Nasdaq-100 before 2010-02-11, then real | real |
| BIL daily | synthetic T-bill fund before 2007-05-30, then real | real |
| minutes | **rebuilt from each day's open, high, low, close** | real |
| cross-asset series | Yahoo daily from each fund's first day | the research files, extended past 2026-09-21 with real values (needs `data/live/`: a series more than 5 sessions older than the panel end is an error, see `data/external/SOURCE.md`) |

### TQQQ before 2010-02-11

`build_from_1999.py` builds the pre-2010 TQQQ from the Nasdaq-100 index's own
daily OHLC (`data/history/raw/IDX_NDX-1d.json`), not from `3 x QQQ`:

```
r_syn = 3 * r_NDX_total - 2 * (T-bill + spread) - fee,   daily reset
```

- `r_NDX_total` = NDX price return + the dividend yield implied by QQQ's
  adjusted/close ratio (QQQ's 0.18%/yr fee added back). Mean yield: 0.80%/yr.
- Financing: T-bill (^IRX, prior day) + a fixed 0.80%/yr swap spread.
- Fee: 0.94%/yr, ProShares' gross expense ratio.
- Validation where the real fund exists: 2010-02-11..2026-10-23 synthetic
  CAGR **41.41%** vs real **41.44%**, end ratio **0.998**, daily correlation
  **0.9984**. Full calibration in `data/history/calibration-1999.json`.

The pre-2010 path is a hypothetical, and it collapses: 1999-03-10 to
2010-02-10 returns **-37.96%/yr**, ending at **0.55%** of the starting value.
A real 3x daily-reset fund would likely have been closed in 2002 or 2008. It
is not used as the TQQQ benchmark before 2010-02-11.

Rebuilt minutes follow a straight line, either open, low, high, close or open,
high, low, close, turning at 1/3 and 2/3 of the session. Which order a day gets
is a fixed pseudo-random choice from a hash of its date (`build_data.low_first`),
so builds are reproducible and the path never depends on the day's own close.
(Earlier builds went low-first on up days and high-first on down days, which
told the intraday path the day's direction before the close.) Each day's open,
high, low and close are exact; the path inside the day is made up. Half days
(the day after Thanksgiving, July 3 and December 24 when they are Monday to
Thursday) close at 13:00; `research/dates.py` computes them by rule for any
year, and `bt.HALF_DAYS` uses the same rule.

## How a strategy runs

`run.py` loads each `strategy.py` the way the paper trader does
(`research/paper/compute.py`) and moves its hard-coded `2016-01-04` start to
1999-03-10. That covers the strategy file and the shared helpers
(`cross_asset`, `ext_*`). The research's 2015 warm-up year becomes 1999 where a
strategy needs one. A strategy that reads a series that started later (HYG in
2007, MTUM in 2013, BTC in 2014, ...) starts one year after its latest series
begins. Simulation is `bt.run` with the research costs: next-bar fills, 2%
band, 1 bp slippage.

## Earliest dates

`earliest.py` records two dates per strategy:

- `data_from`: the latest first date among every series the strategy reads.
  35 strategies have all their inputs from 1999-03-10. The other 12 depend on
  an ETF or index that began later (EFA 2001, MOVE 2002, RSP 2003, TIP 2003,
  XHB 2006, GDX 2006, XRT 2006, HYG 2007, MTUM 2013, QUAL 2013, BTC 2014,
  XLRE 2015).
- `run_from`: the date the unchanged strategy can start, i.e. `data_from` plus
  its rolling-signal warm-up. This is what the website curve and metrics use.

The table is in `EARLIEST.md`; it is also copied into the compare page so a
later start is visible as a data/warm-up limit, not missing data.

## Inversion test

`inverse_check.py` runs the long-only signal complement for any strategy.
`inverse_default.py` slices the original and inverse curves to the default
window, 2016-10-07 (`dates.DEFAULT_START`) to the last session in
`compare/all-long.min.json`, and writes
`web/public/data/inverse/results.json` for `/inverse`. The default-window test
is the current one; the old 1999 and 2016-2026 inverse tables are retired.

## Accuracy grade

Each strategy also runs on `data/longrun/pseudo/`: the research window,
2016-2026, with every minute rebuilt from daily bars. Comparing that run with
the published real-minute curve shows how much the rebuilding alone changes
the strategy:

| grade | 2016-2026 CAGR gap | daily-return correlation |
|---|---|---|
| close | within 3 points a year | at least 0.90 |
| rough | within 10 points | at least 0.70 |
| unreliable | worse | worse |

A strategy whose signal comes from real intraday moves (time-of-day effects,
intraday momentum, volume skew) gets "unreliable". Its pre-2016 curve shows
what the code does on made-up minutes, not what the real rule would have done.

Results: `RESULTS.md`. Website: `web/public/data/compare/long/<slug>.json` (strategy
pages), `compare/all-long.min.json` (the compare chart and the library cards), and
the lab, where `research/web_runner.py` runs any range before 2016-01-04 or after
2026-10-23 on this data through `run.load_long`. Ranges inside the research
window still run exactly as published.

After new live data arrives (`python research/paper/live_data.py`), rerun
`build_data.py`, `run.py --dataset hybrid` and `export_web.py`, then rebuild the site.
Restart a running `next start` afterwards, or its pages will ask for files the
rebuild removed.

## Known limits

- Calendars written into strategies (FOMC and option-expiry dates in
  `fomc-opex-window`) start in 2016, so before 2016 those strategies see no events.
- ML strategies train on whatever comes before each refit. From 1999 that
  includes years of rebuilt minutes.
- Synthetic TQQQ before 2010 is a hypothetical, not a tradable history. It
  reproduces the real fund's 2010-2026 CAGR within 0.03%/yr and its daily
  correlation is 0.9984, but its 1999-2010 path falls to 0.55% of the starting
  value. The TQQQ benchmark and the Above-TQQQ filter start at the real
  2010-02-11 inception and compare each strategy over the overlapping dates.
- The bot windows in the lab (5y / 10y / 20y / 26y / since 1999) come from the
  Rust bot on daily bars and are separate from these runs.
