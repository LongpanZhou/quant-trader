# VWAP reversion

**Development data only (2016-2023). Result: loses money after costs.** Numbers come from `result_dev.json` unless marked otherwise.

## Hypothesis
A large move away from VWAP on ordinary volume is a temporary order imbalance and drifts back. Heavy volume suggests news, and those moves are left alone. The volume idea comes loosely from Llorente, Michaely, Saar & Wang (2002), who studied daily data. Heston, Korajczyk & Sadka (2010) mainly document return continuation at the same time on later days, but also note reversal that fades in under an hour. We found no peer-reviewed test of this exact VWAP rule on stocks, so the thresholds are our own.

## Rule
- From the 10:01 close to the 15:01 close (12:01 on half days), take the first 1-minute close at least 0.5 ATR (14-day) from session VWAP, if volume so far is at most 1.2x its 14-day average for that time of day.
- Trade against the stretch at the next minute's open. One trade per stock per day, 1/20 of equity each, no leverage. Signals in the same minute are served in a fixed symbol order, which matters only when the book is full.
- Target: VWAP as it stood at the signal. Stop: 0.25 ATR beyond the signal price. Time exit: 90 minutes.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 1.47% | 0.38 | 9.1% | 1.03 bp |
| 2 bp | -4.41% | -1.06 | 31.6% | -2.97 bp |
| 5 bp | -12.60% | -3.07 | 66.4% | -8.97 bp |

There were 23,804 trades with an average hold of 68 minutes. Breakeven cost is 0.52 bp per side. Holding QQQ returned 17.97% a year over the same period. The deflated Sharpe probability, which allows for all 74 variants of the programme, is 0.00.

These figures replace an earlier version. The price panel was rebuilt with split-adjusted volume, blank minutes before a stock's first trade, repaired split errors and bad prints, and two recovered stocks (WBD and WDC). The conclusion did not change.

## What was tried
Seven variants. The starting rule was kept.
- Stretch 0.35 ATR: Sharpe -2.41. Stretch 0.75 ATR: Sharpe -0.25, on only 2,894 trades.
- Hold 45 minutes: Sharpe -1.33. Hold 180 minutes: Sharpe -0.89.
- Before the data fix, and not rerun: no volume filter, Sharpe -1.31; stop at 0.5 ATR, Sharpe -0.99.

## Why it fails
- **The effect is too small.** The average trade earns 1.03 bp before costs and pays about 4 bp. Even at zero cost the t-statistic is 1.07, so the gross profit could be chance.
- **At best a trace of direction.** Before costs the rule makes 1.03 bp per trade. The same trades with random sides average 0.08 bp (spread between draws 0.33 bp), and random stocks average -0.32 bp (spread 0.25 bp). The rule is outside both spreads. That is weak evidence, because coin flips cancel out market moves that the rule's own trades share; the t-statistic of 1.07 does include them. Either way, the gain is about a quarter of the cost.
- **Stops outweigh targets.** Stops cost 2.79 times starting equity in summed P&L; targets made 1.03 and timed exits 1.30.
- **It is not stable.** Average gross profit was 1.51 bp in 2016-2019, 1.83 bp in 2020-2021 and -0.43 bp in 2022-2023. Only 2020 was a positive year after costs.

## Limits
- 17.7% of member-days in 2016-2023 cannot be traded: 14.3% have no usable prices (mostly companies later acquired or delisted) and 3.4% have prices but fail the trading-activity test. These shares come from the panel and membership list.
- Some trades are in stocks first stretched on heavy volume whose relative volume later fell below the limit. The rule allows them, but they are not ordinary-volume moves.
- A bar that touches both stop and target counts as a stop, which is slightly pessimistic.
- Fills are at the next open plus a flat cost. A resting limit order might pay less, but it would fill most often when the price keeps moving against it. That was not tested.
