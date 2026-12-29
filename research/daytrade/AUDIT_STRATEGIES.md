# Audit: day-trade strategies

Independent audit, 2026-12-28. Development data only (2016-01-04 to 2023-12-29). No holdout return was computed and no existing file was edited.
Part 1 covers the reversion strategies, part 2 the opening strategies. Findings are numbered F1 to F9 across both.

Method: `check.py`; extra cuts of my own (13-16 per strategy, 109 in all), each run twice, once with later minutes blank and once with later minutes replaced by garbage prices and volume; five random trades per strategy rebuilt from the raw parquet files with separate code; every variant named in a report rerun. Scripts are in the session scratchpad (`audit2/`) and are not kept with the repo.

## Summary

| Strategy | Look-ahead | Rule equals code | Loss is real | Report equals result.json | Variants | Citations |
|---|---|---|---|---|---|---|
| vwap-reversion | pass | pass, wording gaps (F4) | pass | pass; wording F2 | 7, pass | pass |
| relative-reversal | pass | pass | pass | pass | 7, pass | pass |
| capitulation-bounce | pass | was **FAIL**, code now fixed (F1) | pass | **FAIL until rerun (F1)** | 7 after the fix | pass |
| gap-and-go | pass | pass, wording gap (F8) | pass | pass | 7, pass | pass |
| gap-fade | pass | pass | pass | pass; wording F2 | 8, pass | pass |
| first-half-hour-reversal | pass | pass; stale name in text (F7) | pass | pass; wording F2 | 7, pass | pass |
| orb-stocks-in-play | pass | **sizing text wrong (F6)** | pass | pass; reading F5 | 7, pass | pass; undisclosed differences (F6) |

**Must be settled before the holdout:**
1. **F1:** rerun `evaluate.py capitulation-bounce` and rewrite its report. The code was fixed at 22:16, but `result.json` (21:59) and the report still describe the old code.
2. **F6:** decide whether ORB is meant to size by risk or by equal weight, and make the text match the code.
3. **The pre-first-trade fill in `build_data.py`:** after it is fixed, rerun `evaluate.py` for all strategies. The effect on these seven is tiny (see the table in part 2).

Nothing found turns a losing strategy into a winning one.

# Part 1: reversion

## vwap-reversion

| Check | Result | Evidence |
|---|---|---|
| Look-ahead | pass | `check.py` 9/9; own 16 cuts x 2 modes, 0 differences, including one bar before, at and after three signals, the last signal bar (330), and half days 2019-07-03 and 2020-12-24 |
| Code read for leaks | pass | ATR is lagged; volume base is updated after the day is processed; VWAP is cumulative; `exit_bar` is `t + hold` |
| Trades by hand | 5/5 | TRIP 2016-12-14, LRCX 2019-09-25, AAPL 2019-10-03, INTU 2021-07-20, NTES 2022-06-06: signal bar, stop, target, fill, exit reason and net all match |
| Sign | right, no signal | No stop or target: -0.19 bp gross; flipped: +0.19 bp. Both lose about 4 bp after costs |
| Stops too tight? | no | Median stop is 58 bp, 6.4x the mean 1-minute range. 2.0% of stop-outs come within a minute of entry, 8.2% within five. Stop 0.5 ATR: 0.72 bp gross; no stop: -0.01 bp |
| Orders dropped | harmless | 464 of 24,061, all from the gross cap, on 75 days. No cap: Sharpe -1.02. Random order among ties: -1.14 to -1.17 (reported -1.14) |
| Target side | pass | 10 entries open beyond the target and exit at once at that price. One bar in the sample touches both stop and target |
| Variants not in result.json | match | No volume filter: Sharpe -1.31, gross 1.03 bp. Stop 0.5 ATR: Sharpe -0.99 |

## relative-reversal

| Check | Result | Evidence |
|---|---|---|
| Look-ahead | pass | `check.py` 9/9; own 16 cuts x 2 modes, 0 differences, including bars 58, 59 and 60 on three full days and half day 2019-11-29 |
| Trades by hand | 5/5 | BIDU 2016-10-04, LULU 2020-03-19, CHTR 2021-11-17, BIIB 2022-02-01, AMD 2023-10-19: morning return, rank, fills and net match |
| Timing | pass | Bar 59 closes at 10:30; fill at the 10:30 bar's open; exit fills at 12:30, half days included |
| Dollar neutrality | pass | 20 orders on every traded day; net weight 0, gross 1.0 at entry; none cut or skipped |
| Sign | right, no signal | Gross -0.13 bp; flipped +0.13 bp, Sharpe -2.02 after costs |
| Variants not in result.json | match | 5 per side: -1.66. Window 30 and hold 30: -2.81. Hold 60: gross 0.86 bp |

## capitulation-bounce

| Check | Result | Evidence |
|---|---|---|
| Look-ahead | pass | `check.py` 9/9, but only one of its cuts has an order that day. Own 13 cuts x 2 modes sit on real signals: 0 differences. The strategy has no half-day orders, so half days test only the absence of false signals |
| Whole-day value at line 58 | harmless | The day's full range is used only to skip stocks that can never meet the crash test |
| Rule equals code | **FAIL** in the audited version | F1; fixed since |
| Trades by hand | fills 5/5, signal bar 2/5 | ORLY 2017-04-27, ADBE 2017-12-04, WYNN 2018-07-02, ADP 2018-09-25, FOXA 2021-11-04. Stops, fills and net all match. For ORLY, ADBE and FOXA the written rule fires earlier: bar 145 not 214, 42 not 69, 12 not 23 |
| Sign | right, no signal | No stop: 1.35 bp gross (t 0.17); flipped -1.35 bp |
| Stops too tight? | no | Median distance 139 bp. Removing the stop changes gross from -2.63 to 1.35 bp, well inside the noise |
| Reported events | match | 16 trades in February 2020 (+1.12% of equity), 1 in March 2020 (-0.08%); 81% of signals come in the first two hours |
| Variant not in result.json | match | No volume filter: 899 trades, Sharpe -0.05, gross 3.11 bp |

## Findings

### F1. High: capitulation-bounce ignores the turn while the crash condition still holds
**Status at 22:29: code fixed by the author, results not rerun.** The current `signals()` returns exactly the 670 orders of my corrected version. Still to do: rerun `evaluate.py`, replace every number in `report.md`, and change its "Six variants" to seven. The text below describes the audited version.

`strategies/capitulation-bounce/strategy.py:64-66`. `since` is the latest crash bar *including the current bar*, and the signal needs `np.arange(n) > since`. A turn is therefore rejected on any bar whose low is still 2 ATR under the 60-minute high on heavy volume. The rules, docstring and report all say "the first" close above the previous five highs within 60 minutes of the sell-off. The code waits until the price has recovered part of the drop, the volume has faded or the high has rolled out of the window, so it buys later, especially after deep drops.

Reproduce: add `.shift(1)` after `.ffill()` on line 64, so that the sell-off must come on an earlier bar.

| 2016-2023 | As coded | As written |
|---|---|---|
| Trades | 662 | 670 |
| Same entry bar / coded one later | 368 / 294 (median 21.5 minutes later) | |
| Gross per trade | -2.63 bp | -7.79 bp |
| Net per trade at 2 bp | -6.63 bp | -11.79 bp |
| CAGR at 0 / 2 / 5 bp | -0.23 / -0.56 / -1.06% | -0.67 / -1.00 / -1.50% |
| Sharpe at 0 / 2 / 5 bp | -0.13 / -0.33 / -0.63 | -0.39 / -0.59 / -0.89 |
| Max drawdown at 2 bp | 8.9% | 12.3% |
| Stopped out | 217 | 269 |

The other variants as written stay negative at 2 bp: drop 1.5 ATR -0.40, 3 ATR -0.50, hold 60 -0.59, hold 240 -0.71, no volume filter -0.27. The report's conclusions hold. The shifted version passed six cuts of its own.

Proposed fix: change the code to match the rule, rerun `evaluate.py` and rewrite the report's numbers. The written rule is the stated hypothesis and it scores worse, so this choice cannot be mistaken for picking the better result. Keeping the code and rewriting the rule is possible, but would keep the better of two versions after seeing both. Either way, raise `VARIANTS_TRIED` to at least 7.

### F2. Medium: three reports read skill into a volatility effect
`strategies/vwap-reversion/report.md:30`. It compares Sharpe -2.99 for random sides with -1.14 for the rule and says "the direction may carry a little information". Random sides offset each other, so that book has half the volatility (2.0% against 4.0%), and the same cost gives a much worse Sharpe. A book with zero gross profit and the rule's own volatility would score about -1.4, so most of the gap is not skill. Before costs the comparison is 0.82 bp per trade for the rule against -0.20 bp for random sides, and the rule's own t-statistic is 0.85.

The same reading appears in two opening reports:
* `gap-fade/report.md:28`: "the rule beats chance slightly" (-0.82 against -1.65). Before costs the rule makes 0.08 bp and random sides -0.39 bp, with a spread between draws of 0.98 bp. Volatility is 6.7% against 3.7%. There is no evidence that it beats chance.
* `first-half-hour-reversal/report.md:25`: "the choice of stocks helps a little" (-1.15 against -1.65). Before costs it is 0.69 bp against -0.15 bp, with a spread of 0.74 bp.

`relative-reversal` has a smaller version of the same effect (4.1% against 4.8% volatility); its conclusion is unaffected. The cause is `evaluate.py:75`, which returns only the net Sharpe, so every strategy's placebo is affected.

Proposed fix: have the placebo also report average gross bp, and compare on that. Reword the three lines.

### F3. Low: "no price data" is overstated in all three reports
**Status: fixed in all three reports.**

`vwap-reversion/report.md:36`, `relative-reversal/report.md:38`, `capitulation-bounce/report.md:40`. 18.3% of 2016-2023 member-days are not tradable, but only 14.9% have no prices in the panel (missing from the source, or blanked because they did not reconcile with Yahoo). The other 3.4% have prices and fail the liquidity test. Fix: "About 18% of member-days cannot be traded: 15% have no usable prices and 3% fail the liquidity test."

### F4. Low: small gaps between rule text and code
* `vwap-reversion/strategy.py:39` says "from the 10:00 close to the 15:00 close", but bar 30 closes at 10:01 and bar 330 at 15:01. Shifting both by one bar gives Sharpe -1.10 instead of -1.14. Fix the wording, not the code.
* `vwap-reversion/strategy.py:57`: on half days the last signal is bar 150. Not in the rules.
* `capitulation-bounce/strategy.py:66`: no entries in roughly the last 30 minutes. Not in the rules. Without that limit there are 5 more trades and Sharpe stays -0.33.
* Signals on the same bar are served in panel symbol order. This matters only at the gross cap and is harmless here.

### Notes: facts worth a line under Limits
* `relative-reversal` can hold both share classes of one company on the same side: LBTYA/LBTYK on 277 days, FOX/FOXA on 172, GOOG/GOOGL on 151. Those slots are one bet, not two.
* `relative-reversal`: 300 of 40,220 entries (0.7%) fill in a minute with no trade, at the previous price.
* `vwap-reversion`: 979 trades come from stocks first stretched on heavy volume whose relative volume later fell under 1.2x. This follows the rule as written, but these are not ordinary-volume moves. They earned -0.70 bp gross against 0.89 bp for the rest.

## Numbers and sources, part 1

Every figure in the three reports was compared with `result.json`, and a rerun matched all three equity curves to rounding (5e-6). The only mismatches are the wording errors in F2 and F3. This applies to the audited versions; capitulation-bounce has since changed (F1). `VARIANTS_TRIED` counts the base, the four other NEIGHBOURS runs and the runs named in each report; I can verify only the variants the authors disclosed.

| Source | Status |
|---|---|
| Heston, Korajczyk & Sadka (2010), arXiv 1005.3535 | Page read. The abstract attributes short-term reversal to bid-ask bounce and imbalances lasting under an hour, as claimed. Its main finding is return continuation at the same half-hour on later days, which the reports do not mention |
| Zawadowski, Andor & Kertesz (2004), arXiv cond-mat/0406696 | Page read. Reversal on NYSE and Nasdaq, as claimed |
| Nagel (2012), SSRN 1988706 | Confirmed through search results (CEPR DP8775); SSRN blocks direct reading. The claim matches the abstract |
| Llorente, Michaely, Saar & Wang (2002), SSRN 272115 | Confirmed through search results (NBER w8312); SSRN blocks direct reading. Daily data, as claimed. The paper's prediction depends on why investors trade, so it supports the volume filter only loosely |

# Part 2: the open

Common to all four: `check.py` passes 9/9 cuts, and my 16 cuts x 2 modes per strategy show 0 differences. They include the bar before, at and after real signals, the latest signal bar, and half days 2020-12-24 plus 2019-11-29 or 2021-11-26. All 20 trades rebuilt from raw bars match on signal, stop, target, fills, exit reason and net. Reruns match every equity curve to rounding, and no order is cut or skipped by the gross cap.

## gap-and-go

| Check | Result | Evidence |
|---|---|---|
| Code read for leaks | pass | The gap uses today's 9:30 open, the volatility and volume base are lagged, and the stop uses bars 0-4 only |
| Trades by hand | 5/5 | COST 2016-07-07, TCOM 2019-04-12, JD 2019-12-23, SIRI 2020-07-30, AMAT 2021-03-24 |
| Sign | right, no signal | No stop: -6.24 bp gross. Flipped: +6.24 bp gross (t 0.89), 2.24 bp net, Sharpe 0.11. That is noise, and the report rightly says so |
| Stops too tight? | not the cause | Median stop is 141 bp, 1.8x the 1-minute range at the open; 31% of stop-outs come within five minutes. Without stops it still loses |
| Variants not in result.json | match | Windows of 15 and 30 minutes: Sharpe -0.45 and -0.84, negative before costs too |

## gap-fade

| Check | Result | Evidence |
|---|---|---|
| Code read for leaks | pass | The target is yesterday's close; the stop mirrors it around the 9:35 price; the exit at 11:30 is fixed |
| Trades by hand | 5/5 | PYPL 2018-03-26, CHKP 2021-01-29, ASML 2022-05-17, JD 2022-12-30, MRVL 2023-09-29 |
| Sign | right, no signal | No stop or target: 0.48 bp gross; flipped -0.48 bp. Both lose at 2 bp |
| Orders dropped | harmless | 78 of 11,182, all because the 9:35 open was already through the stop. This happens when the gap has nearly closed and stop and target sit very near the price |
| Target side | pass | 58 entries open beyond the target and exit at once at that price |
| Stops too tight? | no | Median 100 bp. No stop: 0.63 bp gross. Stop 3x wider: 0.79 bp gross |
| Variants not in result.json | match | No volume filter -0.80, filter at 0.7x -0.85, stop 3x -0.61: all negative at 2 bp |

## first-half-hour-reversal

| Check | Result | Evidence |
|---|---|---|
| Direction | **reversal, confirmed** | `direction = -1` shorts the strongest and buys the weakest. Name, tagline, rules, report and `result.json` agree. In the hand trades REGN and MU (near the top) are shorts; CHTR, INCY and MRNA (near the bottom) are longs |
| Old name | F7 | No file still uses the old slug, but two sentences refer to it |
| Trades by hand | 5/5 | REGN 2017-03-09, MU 2019-02-13, CHTR 2019-08-12, INCY 2021-02-11, MRNA 2023-08-23 |
| Timing | pass | Bar 29 closes at 10:00; fill at the 10:00 open; everything closes at the last bar, half days included |
| Dollar neutrality | pass | 20 orders on each of 2,011 days, none cut or skipped |
| Sign | right, no signal | 0.69 bp gross (t 0.68); continuation -0.69 bp |
| Variants not in result.json | match | Continuation: Sharpe -1.64 and -0.69 bp before costs. 60-minute window: Sharpe -1.09 |

## orb-stocks-in-play

Rule and report only; the simulator side belongs to the engine audit.

| Check | Result | Evidence |
|---|---|---|
| Selection, side, break, stop | pass | Top 20 by volume before the direction is checked; a doji is skipped; strict break of the 5-minute range; stop is 0.10 ATR from the signal close |
| Sizing | **FAIL** | F6 |
| Trades by hand | 5/5 | FAST 2016-02-04, HSIC 2018-06-07, MELI 2019-08-06, WDC 2019-11-20, ZM 2023-03-03 |
| Orders dropped | harmless | 134 of 25,025: 126 opened through the stop, 8 came on the last bar |
| Stops too tight? | very tight, by design | Median 26 bp, 0.84x the mean 1-minute range. 19% of stop-outs come in the entry bar, 55% within five minutes. Without the stop, gross falls to 1.43 bp and Sharpe at 2 bp is -0.50 |
| Variants | pass | Base plus six NEIGHBOURS, all in `result.json` |

## Findings, part 2

### F5. Medium: over half of ORB's profit before costs does not come from its direction
`strategies/orb-stocks-in-play/report.md:27` says "there is some signal" (t = 2.88 before costs). I ran the exact mirror of every order (opposite side, stop mirrored) at 0 bp. The mirror also makes money: 0.28 bp per trade. Splitting the daily profit of 1.47 bp of equity:

| Part of the daily profit at 0 bp | bp per day | t |
|---|---|---|
| Same whichever side is taken, (rule + mirror) / 2 | 0.82 | 2.63 |
| Due to the direction, (rule - mirror) / 2 | 0.65 | 1.90 |

The first part is what a very tight stop with exact fills earns on volatile stocks. It may be real (moves that run) or a product of exact stop fills; this test cannot tell. It is fragile: 84% of trades exit at the stop, and 1 bp of slippage there cuts gross from 2.33 to 1.49 bp, 2 bp cuts it to 0.65 bp.

Proposed fix: replace "there is some signal" with this split and add the slippage figures to Limits. The verdict does not change.

### F6. Medium: ORB's risk sizing is almost never active
`strategies/orb-stocks-in-play/strategy.py:26,59` and `report.md:13`. The text says it risks 1% of equity split over 20 slots. The code takes the smaller of that size and 1/20 of equity, and the 1/20 cap applies to 24,862 of 25,025 orders (99.3%). If all 20 positions were stopped, the loss would average 0.29% of equity, not 1%. In practice this is an equal-weight strategy. The rule text says 1% "per trade", the report "per day".

The report lists two differences from the paper. The paper's rule sections show more:
* The paper risks 1% **per position** with leverage up to 4x. Here it is 0.05% per position and no leverage.
* The paper measures the stop from the fill; here it is measured from the signal close.
* The paper also requires a price above $5, average volume above 1 million shares and an ATR above $0.50.

Proposed fix: rewrite the text as "1/20 of equity per trade, less only when the stop is more than 1% away", and list the differences. Keep the code: changing the size now would be a new variant.

### F7. Low: first-half-hour-reversal still refers to its old name
`strategies/first-half-hour-reversal/strategy.py:3` ("The slug says continuation") and `report.md:6` ("even though the folder name says continuation"). Both are now false. Suggested: "We chose reversal before seeing any result."

### F8. Low: gap-and-go filters before it takes the top 10
`strategies/gap-and-go/strategy.py:52-53`. The rules read as "take the 10 highest", then "only if the price confirms". The code checks confirmation first. In the order written there are 2,087 trades instead of 2,134 and Sharpe is -0.86 instead of -0.88. Fix the wording.

### F9. Low: one company can fill two slots
In `first-half-hour-reversal`, both share classes sit on the same side for LBTYA/LBTYK on 273 days, FOX/FOXA on 162 and GOOG/GOOGL on 155. Worth a line under Limits.

## Known data bug: prices filled in before the first trade

`build_data.py` fills minutes before a stock's first trade with that later price. No final order of these seven strategies was decided or filled before the stock's first trade, so none used a future price. Some orders are in stocks that first traded after 9:30, so a fix that blanks those minutes changes them slightly. I reran all seven that way, without touching the panel:

| Strategy | Orders | In stocks first traded after 9:30 | Decided before the first trade | Orders dropped / added after blanking | Sharpe at 2 bp |
|---|---|---|---|---|---|
| vwap-reversion | 24,061 | 8 | 0 | 8 / 0 | -1.14 to -1.13 |
| relative-reversal | 40,220 | 5 | 0 | 5 / 5 | -2.16 to -2.19 |
| capitulation-bounce (fixed code) | 670 | 1 | 0 | 1 / 1 | -0.59 to -0.58 |
| gap-and-go | 2,134 | 0 | 0 | 0 / 0 | unchanged |
| gap-fade | 11,182 | 0 | 0 | 0 / 0 | unchanged |
| first-half-hour-reversal | 40,220 | 7 | 0 | 7 / 7 | -1.15 to -1.16 |
| orb-stocks-in-play | 25,025 | 0 | 0 | 0 / 0 | unchanged |

The test sets the 9:30 open to missing when there was no trade in that minute; a different fix may give slightly different counts. VWAP loses its 8 orders because a missing first price makes the running VWAP missing all day, so `features.vwap` should skip minutes without a price.

## Numbers and sources, part 2

Every figure in the four reports was compared with `result.json` or, for runs not stored there, with my reruns. No number is wrong; F2 and F5 concern how they are read.

| Source | Status |
|---|---|
| Zarattini, Barbon & Aziz (2024), SSRN 4729284 | Rule and sizing sections read from a copy. Rules as cited, except for F6 |
| Heston, Korajczyk & Sadka (2010) | Abstract, reversal and cost sections read. It finds reversal over the next hours, attributes everything past the first half-hour to bid-ask bounce, and shows losses after the spread, as the report says. That makes it weak support for a six-hour hold |
| Stübinger & Schneider (2019), JRFM 12(2) 51 | Page read. Ten stocks, 120 minutes, index hedge, jump test, 1998-2015, profitable after costs, as claimed |
| Berkman, Koch, Tuttle & Zhang (2012), SSRN 1625495 | Abstract confirmed through search results. Opens too high on average, partly reversed in the day, as claimed |
| Chan (2003), JFE 70(2) | Reference confirmed. The linked page has no abstract, so I did not verify the finding from it |
