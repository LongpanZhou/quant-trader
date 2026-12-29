# VWAP trend: strongest stocks

**Development data only, 2016-2023.** This fails. It earns almost nothing before costs, so no realistic cost level saves it.

## Hypothesis
Stated before testing: a stock that is far from its session VWAP after an hour, relative to its own volatility, has one-sided order flow that is not finished, and it keeps going until price crosses back through VWAP. The idea adapts [Zarattini & Aziz (2023)](https://ssrn.com/abstract=4631351), who hold QQQ long above VWAP and short below it and flip on each cross. We kept the signal and cut the turnover to one entry a day in a few names.

## Rule
1. At 10:30, score each index member: (price / session VWAP - 1) / its 20-day daily volatility.
2. Take the 10 largest absolute scores. Long above VWAP, short below.
3. Enter at the next minute's open with 1/10 of equity each.
4. Exit after the first 1-minute close on the other side of VWAP, otherwise at the close. No re-entry.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 0.0% | 0.05 | 20.9% | 0.16 bp |
| 2 bp | -9.5% | -1.14 | 58.0% | -3.84 bp |
| 5 bp | -22.0% | -2.92 | 86.4% | -9.84 bp |

There were 19,910 trades, held 177 minutes on average. The average trade earns 0.16 bp before costs, and the breakeven cost is 0.08 bp per side.

## Why it fails
- **Winners and losers cancel.** The 5,838 trades that never cross back average +116.55 bp net, but the 14,072 stopped at VWAP average -53.78 bp. That is the normal shape of a trailing exit, not evidence of a trend.
- **Picking the most stretched stocks does not help.** Random stocks with the same times and sides have a mean Sharpe of -0.77 over 10 draws, better than the rule's -1.14. That comparison is rough, because the random stocks inherit the original exit times.
- **The side has at most a small value.** Random sides average a Sharpe of -1.84.
- **It loses at 2 bp in all three subperiods.** Only 2021 and 2023 were positive years. Shorts (-5.29 bp net) did worse than longs (-2.48 bp).

## Variants
We looked at 7: this rule, its 4 neighbours below, the same entries held to the close, and the published always-in rule on QQQ.

| Parameter | Value | CAGR | Sharpe | Trades |
|---|---|---|---|---|
| minutes | 30 | -12.5% | -1.58 | 19,910 |
| minutes | 60 (chosen) | -9.5% | -1.14 | 19,910 |
| minutes | 120 | -8.7% | -1.02 | 19,910 |
| top | 5 | -8.4% | -0.75 | 9,955 |
| top | 10 (chosen) | -9.5% | -1.14 | 19,910 |
| top | 20 | -9.3% | -1.33 | 39,820 |

Every neighbour loses. Holding to the close was slightly negative even before costs. The published QQQ rule was clearly profitable at 0 bp but trades about 17 times a day, and at 2 bp it lost nearly everything. Its small edge per trade did not carry over to the stretched stocks.

## Limits
Only a price-to-VWAP score was tested, without news or relative volume filters. Locates and the short-sale restriction are not modelled; both would make the short side worse.
