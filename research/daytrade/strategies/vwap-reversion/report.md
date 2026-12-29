# VWAP reversion

**Development data only (2016-2023). Result: loses money after costs.**

## Hypothesis
A large move away from VWAP on ordinary volume is a temporary order imbalance and drifts back. Heavy volume suggests news, and those moves are left alone. The volume idea comes from Llorente, Michaely, Saar & Wang (2002), who studied daily data. Heston, Korajczyk & Sadka (2010) document short-lived intraday reversal. We found no peer-reviewed test of this exact VWAP rule on stocks, so the thresholds are our own.

## Rule
- From 10:00 to 15:00, take the first 1-minute close at least 0.5 ATR (14-day) from session VWAP, if volume so far is at most 1.2x its 14-day average for that time of day.
- Trade against the stretch at the next minute's open. One trade per stock per day, 1/20 of equity each, no leverage.
- Target: VWAP as it stood at the signal. Stop: 0.25 ATR beyond the signal price. Time exit: 90 minutes.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 1.14% | 0.30 | 9.7% | 0.82 bp |
| 2 bp | -4.67% | -1.14 | 33.1% | -3.18 bp |
| 5 bp | -12.77% | -3.14 | 66.9% | -9.18 bp |

There were 23,597 trades with an average hold of 68 minutes. Breakeven cost is 0.41 bp per side. Holding QQQ returned 17.97% a year over the same period.

## What was tried
Seven variants, all negative at 2 bp. The starting rule was kept.
- Stretch 0.35 ATR: Sharpe -2.40. Stretch 0.75 ATR: Sharpe -0.26, on only 2,885 trades.
- Hold 45 minutes: Sharpe -1.33. Hold 180 minutes: Sharpe -0.92.
- No volume filter: Sharpe -1.31, average gross 1.03 bp. Stop at 0.5 ATR: Sharpe -0.99. These two come from our tuning runs and are not in result.json.

## Why it fails
- **The effect is too small.** The average trade earns 0.82 bp before costs and pays about 4 bp. Even at zero cost the t-statistic is 0.85, so the gross profit could be chance.
- **The direction may carry a little information.** With random sides the same trades average a Sharpe of -2.99, against -1.14 for the rule. That gain is far smaller than the costs.
- **The volume filter does not help.** Without it the average gross profit was slightly higher, which gives the central idea no support.
- **Stops outweigh targets.** Stops cost 2.77 of starting equity in summed P&L; targets made 1.01 and timed exits 1.27.
- **It is not stable.** Average gross profit was 1.31 bp in 2016-2019, 1.77 bp in 2020-2021 and -0.80 bp in 2022-2023. Only 2020 was a positive year after costs.

## Limits
- About 18% of member-days in 2016-2023 cannot be traded: 15% have no usable prices (mostly companies later acquired or delisted) and 3% fail the liquidity test.
- A bar that touches both stop and target counts as a stop, which is slightly pessimistic.
- Fills are at the next open plus a flat cost. A resting limit order might pay less, but it would fill most often when the price keeps moving against it. That was not tested.
