# First half-hour reversal

**Development data only, 2016-2023.** Buying the morning's losers and shorting its winners earns 0.69 bp per trade before costs, far too little to pay for trading.

## Hypothesis
Early moves relative to the index are partly temporary price pressure, so the first half-hour's winners should lag its losers later in the day. We chose reversal **before seeing any result**, even though the folder name says continuation. The reason is [Heston, Korajczyk & Sadka (2010)](https://arxiv.org/abs/1005.3535): US stocks that beat the others in one half-hour lag them over the next hours. The same paper blames most of that on bid-ask bounce and doubts it can be traded after costs.

## Rule
1. At 10:00, rank index members by their return since the 9:30 open minus QQQ's. Subtracting QQQ does not change the ranking.
2. Buy the 10 weakest and short the 10 strongest at the 10:00 open, 5% of equity each: 50% long, 50% short.
3. No stop, no target. Close everything at the end of the day.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 1.5% | 0.24 | 23.5% | 0.69 bp |
| 2 bp | -8.2% | -1.15 | 56.9% | -3.31 bp |
| 5 bp | -21.1% | -3.25 | 86.2% | -9.31 bp |

There were 40,220 trades on 2,011 of 2,012 days, held 358 minutes on average. Breakeven is 0.35 bp per side.

## Why it fails
- **The effect is tiny.** The Sharpe before costs is 0.24 (t = 0.68), which could easily be chance.
- **It trades the whole account every day.** Buying and selling 100% of equity at 2 bp per side costs about 4 bp a day.
- **The choice of stocks helps a little, not enough.** At 2 bp the rule's Sharpe is -1.15. Random sides average -1.65 and random stocks -2.49.
- **It is not stable.** The average trade before costs was 1.37 bp in 2016-2019, -2.68 bp in 2020-2021 and 2.74 bp in 2022-2023. At 2 bp only 2016 made money (+5.8%).

## Variants
We looked at 7: this first specification, which we kept, the 4 neighbours below, the opposite direction (continuation) and a 60-minute ranking window. All 7 lose at 2 bp. Continuation also loses before costs, so switching the direction does not rescue it.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| names | 5 | -2.5% | -0.21 | 20,110 | -0.81 bp |
| names | 10 (chosen) | -8.2% | -1.15 | 40,220 | -3.31 bp |
| names | 20 | -8.5% | -1.62 | 80,440 | -3.46 bp |
| exit_minute | 60 | -9.8% | -2.81 | 40,220 | -4.05 bp |
| exit_minute | 150 | -10.8% | -2.03 | 40,220 | -4.48 bp |
| exit_minute | 390 (chosen) | -8.2% | -1.15 | 40,220 | -3.31 bp |

The 5 most extreme names on each side do best, which fits the idea that only extreme moves reverse, but they still lose at 2 bp. Shorter holds do worse.

## Limits
The book is neutral in dollars, not in market sensitivity or sector. We use traded prices, so part of the small gain before costs may be bid-ask bounce that nobody could collect. Short-sale limits are not modelled.
