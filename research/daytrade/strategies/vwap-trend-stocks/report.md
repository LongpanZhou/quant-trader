# VWAP trend: strongest stocks

**Development data only, 2016-2023.** This fails. It earns almost nothing before costs, and randomly chosen stocks did better. Source of all results: `result_dev.json`; coverage figures come from `data_quality.json`.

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
| 0 bp | -0.1% | 0.03 | 22.2% | 0.10 bp |
| 2 bp | -9.6% | -1.15 | 58.4% | -3.90 bp |
| 5 bp | -22.2% | -2.93 | 86.6% | -9.90 bp |

There were 19,910 trades, held 177 minutes on average. The average trade earns 0.10 bp before costs, and the breakeven cost is 0.05 bp per side.

These numbers differ slightly from the first version because the panel was rebuilt after an audit: volume is now split-adjusted, minutes before a stock's first trade are blank, intraday split flips and bad prints are repaired, and WBD and WDC are recovered.

## Why it fails
- **Picking the most stretched stocks did worse than picking at random.** Random stocks with the same times and sides average 2.01 bp gross over 20 draws (standard deviation 0.61), against 0.10 bp for the rule. The random trades inherit the original exit times, so this is a rough comparison, and their gross profit would not cover 2 bp per side either.
- **The side shows no edge.** Random sides average -0.09 bp gross with a standard deviation of 0.66. The rule is within that spread.
- **Winners and losers cancel.** The 5,845 trades that never cross back average +116.76 bp net, but the 14,065 stopped at VWAP average -54.05 bp. That is the normal shape of a trailing exit, not evidence of a trend.
- **It loses at 2 bp in all three subperiods.** Only 2021 and 2023 were positive years. Shorts (-5.24 bp net) did worse than longs (-2.65 bp).

## Variants
We looked at 7: this rule, its 4 neighbours below, the same entries held to the close, and the published always-in rule on QQQ.

| Parameter | Value | CAGR | Sharpe | Trades |
|---|---|---|---|---|
| minutes | 30 | -12.5% | -1.57 | 19,910 |
| minutes | 60 (chosen) | -9.6% | -1.15 | 19,910 |
| minutes | 120 | -8.3% | -0.95 | 19,910 |
| top | 5 | -8.4% | -0.74 | 9,955 |
| top | 10 (chosen) | -9.6% | -1.15 | 19,910 |
| top | 20 | -9.2% | -1.31 | 39,820 |

Every neighbour loses. The other two were run before the data fix and not rerun. Holding to the close was slightly negative even before costs. The published QQQ rule was profitable at 0 bp, but it trades many times a day and lost nearly everything at 2 bp.

## Limits
- **Missing stocks and survivorship bias.** The panel covers 72.9% of index member-days in 2016, 75.5% to 83.1% in 2017-2021, 92.9% in 2022 and 93.7% in 2023. The gaps are mostly companies later acquired or delisted, such as ATVI, XLNX, CERN and CELG, so the sample leans towards survivors. We could not measure the size of the bias.
- **Fills in minutes without a trade.** The simulator fills these at the previous close, which may not have been available. Before the data fix, the audit counted 335 such trades of 19,910, and filling them at the next real trade barely changed the result.
- **Not tested or modelled.** We did not try news or relative-volume filters. Locates and the short-sale restriction are not modelled; both would make the short side worse.
