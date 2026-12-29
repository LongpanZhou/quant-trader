# Relative reversal

**Development data only (2016-2023). Result: no edge even before costs, and a heavy loss after them.**

## Hypothesis
Stocks pushed furthest from the group by one-sided order flow give part of it back, which pays whoever took the other side. Nagel (2012) reads daily reversal profits as pay for supplying liquidity. Heston, Korajczyk & Sadka (2010) attribute intraday reversal to bid-ask bounce and to imbalances that fade in under an hour.

## Rule
- At 10:30, rank all tradable index members by return since the 9:30 open.
- At the next minute's open, buy the 10 weakest and short the 10 strongest, 5% of equity each. Long and short money are equal.
- No stop or target. Exit everything after 120 minutes.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | -0.44% | -0.07 | 16.4% | -0.13 bp |
| 2 bp | -9.98% | -2.16 | 58.3% | -4.13 bp |
| 5 bp | -22.62% | -5.29 | 87.2% | -10.13 bp |

There were 40,220 trades. Breakeven cost is -0.06 bp per side, so no positive cost level breaks even. Holding QQQ returned 17.97% a year over the same period.

## What was tried
Seven variants, all negative at 2 bp. The starting rule was kept.
- Ranking window 30 minutes: Sharpe -2.03. Window 120 minutes: Sharpe -2.84.
- Hold 60 minutes: Sharpe -1.94, with a small gross profit of 0.86 bp per trade. Hold 240 minutes: Sharpe -1.95.
- 5 stocks per side: Sharpe -1.66. Window 30 with hold 30: Sharpe -2.81. These two, and the 0.86 bp gross figure, come from our tuning runs and are not in result.json.

## Why it fails
- **Laggards and leaders do not converge.** The average trade makes -0.13 bp before costs, which is indistinguishable from zero (t-statistic -0.19).
- **Turnover is fixed and large.** The book trades twice its equity every day, about 4 bp a day at the headline cost.
- **Random sides do almost as badly.** The same trades with random direction average a Sharpe of -2.52, against -2.16 for the rule.
- **Any early effect did not last.** Average gross profit was 0.94 bp per trade in 2016-2019, -1.76 bp in 2020-2021 and -0.64 bp in 2022-2023. Every year lost money after costs.
- **A likely reason, not tested here:** these are among the most liquid stocks in the world, so temporary imbalances may be gone within minutes, while larger morning moves often carry news.

## Limits
- The book is neutral in dollars, not in beta or sector. Moves shared by one industry can dominate a side.
- News and earnings days are not removed, because the panel has no news data.
- About 18% of member-days in 2016-2023 cannot be traded: 15% have no usable prices (mostly companies later acquired or delisted) and 3% fail the liquidity test.
- Locates and short-sale restrictions are not modelled. They would only make the result worse.
