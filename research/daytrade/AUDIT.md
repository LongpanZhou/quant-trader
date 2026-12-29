# Independent audit: shared code, data and the four trend / opening-range strategies

Audited 2026-12-28. Results cover development data only (2016-2023). Data after 2023-12-29 was used only for quality checks
(closes against Yahoo, split factors, volume coverage, membership). `evaluate.py --holdout` and `run.py` were not run.
One slip: a scratch script built the array of daily close-to-close changes over all dates before masking it to 2016-2023.
Nothing after 2023 from that array was printed, stored or looked at.

**Conclusion.** The simulator, statistics, four strategies and four reports are correct on development data. The panel's
volume is wrong around many splits (H1). That barely moves development results but affects more of the holdout, so
fix it, and set the programme-wide trial count (H2), before the holdout is run.

## Checks

| Check | Result | Evidence |
|---|---|---|
| Panel = raw bars x one factor per day | pass | Rebuilt from raw for all 177 symbols. Largest relative error 1.1e-7 in price and volume. No duplicate minutes, no bad bars |
| `bars.npy` newer than `meta.npz` / `daily.npz` | pass | Daily totals agree with bars on every 7th development day |
| Price split factors (NVDA, AAPL, TSLA, AMZN, GOOGL) | pass | Only AAPL 2020 needed rescaling (0.25 before 2020-08-31); the source had already adjusted the others. Tradable closes vs Yahoo: median 1.2 bp, 99% within 16 bp, max 291 bp |
| Volume scaling direction | pass | Dividing by the price factor is right where the factor is not 1 (AAPL, CSX, TTD, CSGP ratios stay level across the split) |
| Volume where the source adjusted price only | **FAIL** | H1 |
| Time zone, sessions | pass | Opening and closing volume peaks at bars 0 and 389; session list identical to Yahoo's |
| Half days | pass | 15 in development, 6 in 2024-2026, all correct. The 13:00 bar (closing print) is left out, like the 16:00 bar on full days |
| Flat fills | pass | Only 15 tradable development stock-days start late (at most 20 minutes); no audited trade enters before a first real trade |
| `valid` uses prior information only | **FAIL**, tiny effect | M1 |
| Membership | pass | About 40 changes checked from memory, not a second source: FB/META, TSLA, FISV leaving 2023-06-06 and similar. 100-107 members a day |
| Ticker reuse | pass | SNDK 2016, BBBY 2016 and pre-2019 FOX/FOXA are absent or rejected, never filled with another company. SPCX prices start 2026-06-12, before its 2026-07-07 entry |
| Coverage | **weak** | M2 |
| Simulator vs reference | pass | 400 random order sets, 10,169 trades (1,519 target, 2,983 stop, 2,809 planned, 2,858 close), 15 half days in the pool. 0 trade differences. Largest daily return gap 7e-8 (float32 rounding in my reference) |
| Statistics in `evaluate.py` | pass | Own Sharpe, CAGR, drawdown, deflated Sharpe, yearly and breakeven match. Own bootstrap (20-day blocks) within 0.002 |
| Placebo | pass, noisy | Own random-side version agrees. See L3 |
| Verdict code vs docstring | pass by reading | But see H2 for its input |
| Strategy rules vs code | pass | Four independent rewrites give identical orders: 1,721 / 2,007 / 19,910 / 25,025, same bars, stops, weights and exits |
| Look-ahead | pass | `check.py` cuts plus 22 of my own: no differences |
| `result.json` reproducible | pass | All four reproduce exactly at 2 bp |
| Report numbers | pass | Every results and variants table row matches. Main prose figures match. Rejected variants described in prose also reproduce |
| Citations | pass | All four papers exist with these authors and links. I could not read the ORB paper's full text, so its 10% ATR stop and sizing are unconfirmed |

The reference simulator was not written from the docstring alone: I had already read `engine.py`. Two behaviours it needed
are not in the docstring (L1).

## Findings

### H1. Volume is not split-adjusted when the source adjusted only the price
`build_data.py:166`. Volume is divided by the price factor. From 2021-10-04 the source's prices are usually already
split-adjusted (factor 1) but its volumes are not, so volume jumps by the split ratio on the split date.

Reproduce: median panel volume / Yahoo volume, 15 days before and after the split.

| Split | Before | After |
|---|---|---|
| GOOGL 20:1, 2022-07-18 | 0.025 | 0.455 |
| AMZN 20:1, 2022-06-06 | 0.021 | 0.377 |
| TSLA 3:1, 2022-08-25 | 0.127 | 0.374 |
| NVDA 10:1, 2024-06-10 | 0.033 | 0.325 |
| NFLX 10:1, 2025-11-17 | 0.042 | 0.387 |

The 14-day relative volume is then inflated for up to 14 sessions, by up to the split ratio, so "stocks in play" picks
the stock because it split. It is deflated after 2021-10-04, where the unadjusted stretch begins.

There are also two steps in venue coverage for all stocks: 0.85 to 0.52 of Yahoo volume at 2021-10-04, and 0.38 to 0.75
around 2026-04-21. The second one, inside the holdout, roughly doubles every stock's relative volume for up to 14 sessions.

Size: tradable stock-days inflated more than 1.5x by splits alone are 73 in development and **121 in the holdout**
(NVDA, AVGO, LRCX, SMCI, NFLX, ORLY, CTAS, KLAC, BKNG, CRWD, PANW, FAST, ODFL).

Effect on development at 2 bp, using my repair (multiplier chosen per split-free stretch by comparison with Yahoo volume;
a heuristic, with a few spurious short stretches in CPRT, ODFL, PCAR):

| Strategy | Sharpe now | Splits fixed | Splits and coverage fixed |
|---|---|---|---|
| orb-stocks-in-play | -0.696 | -0.711 | -0.718 |
| gap-and-go | -0.884 | -0.884 | -0.902 |
| gap-fade | -0.815 | -0.835 | -0.812 |
| vwap-reversion | -1.135 | -1.130 | -1.156 |
| capitulation-bounce | -0.593 | -0.593 | -0.592 |

No development conclusion changes. The three QQQ/VWAP trend strategies do not compare volume across days and are unaffected.

Fix: add a separate volume multiplier in `build_data.py`, chosen per stock and stretch so panel/Yahoo volume stays near
that day's cross-section median, and remove the two coverage steps the same way. It must be per stretch, not per date:
GOOG was never affected and NFLX only from 2022-04-20. Then rebuild and rerun the five strategies above.

### H2. The deflated Sharpe uses each strategy's own trial count
`evaluate.py:123`. Without `--trials`, the default is that strategy's `VARIANTS_TRIED` (7 to 9). The programme has tried 74.
The verdict's 0.95 test then faces too low a bar. Noise-area momentum is 0.43 with 8 trials and 0.12 with 74.
No current strategy passes either way.

Fix: pass the final programme total with `--trials` in the holdout run (74 when I counted; the count was still changing),
or make evaluate.py sum it over the registry.

### M1. A day is rejected using that day's own close
`build_data.py:158,174`. `valid` needs the session's last price to be within 3% of Yahoo's close, which is unknown at the
open. `check.py` cannot see this because `truncate()` keeps the final `valid` flag. Four genuine member days were dropped because the
closing auction moved: PEP 2020-03-18, AMZN 2020-10-16, TSLA 2020-12-18 (S&P 500 entry), LBTYK 2018-05-08. The
stock's ATR and relative volume are then missing for 14 more sessions, its 20-day volatility for longer.

Effect of restoring the four days: ORB Sharpe -0.696 to -0.675; every other strategy moves by at most 0.003.
In the holdout only ARM 2026-06-11 and 2026-06-15 are affected this way.

Fix: compare the stretch's median ratio, not one day's, and reject whole stretches.

### M2. Missing stocks are not a random sample, and the reports do not say so
`data_quality.json`. Development coverage is 72% of member-days in 2016 and 74% to 83% in 2017-2021. The gaps are mostly
companies later acquired or delisted (ATVI, XLNX, CERN, MXIM, ALXN, CTXS, CELG and others), so there is survivorship bias in the
stock strategies. I could not measure its size. Two gaps are recoverable:
* WBD: 950 member-days (259 development, 691 holdout) rejected only because Yahoo's file starts 2026-10-05.
* WDC: 909 development member-days rejected because the source is dividend-adjusted and drifts more than 3% from Yahoo.

Fix: state the coverage in each stock strategy's Limits. Recover WBD and WDC in the same rebuild as H1.

### L1. Two undocumented simulator rules
`engine.py:285,291`. Orders whose next open is already beyond the stop are skipped, and so are orders with
`exit_bar <= signal_bar`. A real market order would fill and stop out at once. This skips 126 ORB orders (8 more were
last-bar signals); charging them two sides costs 0.25% of equity in total over eight years. Fix: document both.

### L2. Fills in minutes without a trade
`engine.py:273,287`. An untraded minute fills at the stale previous close. A long halt would be filled the same way.

| Strategy | Trades with such a fill | Their P&L (sum, equity units) | Change if filled at the next real trade | In March 2020 |
|---|---|---|---|---|
| noise-area-momentum | 0 | 0 | 0 | 0 |
| last-half-hour-momentum | 0 | 0 | 0 | 0 |
| vwap-trend-stocks | 335 of 19,910 | -0.092 | +0.006 | 2 trades, -0.003 |
| orb-stocks-in-play | 151 of 24,891 | -0.015 | +0.003 | 5 trades, -0.003 |

The median wait is 1 minute, the longest 43. Negligible, and slightly against the strategies. No fix needed; add a line to the docstring.

### L3. Ten placebo draws are few
`evaluate.py:51`. For ORB, 60 random-side draws average -1.36 (standard deviation 0.23), against -1.48 from the 10 published
draws. The conclusion holds. Do not quote the second decimal, or use 50 draws.

### L4. Report wording
* ORB report says "Risk 1% of equity per day split over 20 slots"; META says "per trade split over the 20 slots". The code risks
  0.05% per trade, 1% per day in total. The report is right, META is misleading (`orb-stocks-in-play/strategy.py`, rules).
* After the holdout run, `breakdown` and `yearly` in result.json switch to the full period (`evaluate.py:151`), so the
  "development only" reports will no longer match the file they cite. Keep the development versions as well.

## Before the holdout
1. Fix volume (H1), with M1, WBD and WDC in the same rebuild.
2. Rerun `evaluate.py` on development, refresh the reports, freeze.
3. Run the holdout with `--trials` set to the final programme total (H2).
