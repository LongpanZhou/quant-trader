# First half-hour reversal

**Development data only, 2016-2023.** Buying the morning's losers and shorting its winners earns 0.54 bp per trade before costs. That is not distinguishable from zero and far too little to pay for trading.

Every figure comes from `result_dev.json` unless a sentence says otherwise. The price and volume panel was rebuilt on 2026-12-28: volume is now split-adjusted, minutes before a stock's first trade are blank, split changes inside a session and bad prints are repaired, and WBD and WDC are back in. All results here use the rebuilt panel.

## Hypothesis
Early moves relative to the index are partly temporary price pressure, so the first half-hour's winners should lag its losers later in the day. We chose reversal **before seeing any result**. The reason is [Heston, Korajczyk & Sadka (2010)](https://arxiv.org/abs/1005.3535): US stocks that beat the others in one half-hour lag them over the next hours. The support is weak for a hold this long. The same paper blames everything past the first half-hour on bid-ask bounce and doubts the effect can be traded after costs.

## Rule
1. At 10:00, rank index members by their return since the 9:30 open minus QQQ's. Subtracting QQQ does not change the ranking.
2. Buy the 10 weakest and short the 10 strongest at the 10:00 open, 5% of equity each: 50% long, 50% short.
3. No stop, no target. Close everything at the end of the day.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 1.1% | 0.19 | 23.5% | 0.54 bp |
| 2 bp | -8.6% | -1.20 | 57.9% | -3.46 bp |
| 5 bp | -21.4% | -3.29 | 86.6% | -9.46 bp |

There were 40,220 trades on 2,011 of 2,012 days, held 358 minutes on average. Breakeven is 0.27 bp per side.

## Why it fails
- **The effect is tiny.** The Sharpe before costs is 0.19 (t = 0.53), which could easily be chance.
- **It does not clearly beat random trades.** Before costs the rule is above both random versions, but by less than two spreads, so we claim no edge from the ranking:

| Average gross per trade | Mean | Spread between draws (1 sd) |
|---|---|---|
| The rule | 0.54 bp | |
| Random side, 20 draws | -0.11 bp | 0.81 bp |
| Random stock, 20 draws | -0.31 bp | 0.50 bp |

- **It trades the whole account every day.** Buying and selling 100% of equity at 2 bp per side costs about 4 bp a day.
- **It is not stable.** The average trade before costs was 1.34 bp in 2016-2019, -2.71 bp in 2020-2021 and 2.19 bp in 2022-2023. At 2 bp only 2016 made money (5.4%).

The bootstrap p-value at 2 bp is 1.00, and the deflated Sharpe probability is 0.00 after counting all 74 variants of the programme (0.95 is the bar).

## Variants
We looked at 7: this first specification, which we kept, the 4 neighbours below, the opposite direction (continuation) and a 60-minute ranking window. The table's variants all lose at 2 bp. The last two were run before the data fix and also lost at 2 bp. Continuation is the mirror image of this rule, so it loses before costs as well.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| names | 5 | -3.1% | -0.26 | 20,110 | -1.04 bp |
| names | 10 (chosen) | -8.6% | -1.20 | 40,220 | -3.46 bp |
| names | 20 | -8.6% | -1.65 | 80,440 | -3.53 bp |
| exit_minute | 60 | -10.0% | -2.88 | 40,220 | -4.17 bp |
| exit_minute | 150 | -11.1% | -2.08 | 40,220 | -4.61 bp |
| exit_minute | 390 (chosen) | -8.6% | -1.20 | 40,220 | -3.46 bp |

The 5 most extreme names on each side lose the least, but they still lose at 2 bp. Shorter holds do worse.

## Limits
- **Missing stocks.** We could trade 73% of index member-days in 2016, 75.5% to 83.1% a year in 2017-2021, and 93% to 94% in 2022-2023 (`data_quality.json`). The gaps are mostly companies later acquired or delisted, so the sample has survivorship bias. We could not measure its size or direction.
- **Repeated bets.** Both share classes of one company can sit on the same side (LBTYA/LBTYK, FOX/FOXA, GOOG/GOOGL). In the audit, before the data fix, that happened on 273, 162 and 155 days. Those two slots are one bet.
- **Exposure.** The book is neutral in dollars, not in market sensitivity or sector.
- **Bid-ask bounce.** We use traded prices, so part of the small gain before costs may be bounce that nobody could collect.
- **Not modelled.** Trading halts and short-sale restrictions.
