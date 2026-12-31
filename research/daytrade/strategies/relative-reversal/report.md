# Relative reversal

**Development data only (2016-2023). Result: no edge even before costs, and a heavy loss after them.** Numbers come from `result_dev.json` unless marked otherwise.

## Hypothesis
Stocks pushed furthest from the group by one-sided order flow give part of it back, which pays whoever took the other side. Nagel (2012) reads daily reversal profits as pay for supplying liquidity. Heston, Korajczyk & Sadka (2010) mainly document return continuation at the same time on later days; they attribute short-term reversal to bid-ask bounce and to imbalances that fade in under an hour.

## Rule
- At 10:30, rank all tradable index members by return since the 9:30 open.
- At the next minute's open, buy the 10 weakest and short the 10 strongest, 5% of equity each. Long and short money are equal.
- No stop or target. Exit everything after 120 minutes.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | -0.30% | -0.04 | 16.3% | -0.07 bp |
| 2 bp | -9.86% | -2.13 | 57.8% | -4.07 bp |
| 5 bp | -22.51% | -5.27 | 87.1% | -10.07 bp |

There were 40,220 trades. Breakeven cost is -0.04 bp per side, so no positive cost level breaks even. Holding QQQ returned 17.97% a year over the same period. The deflated Sharpe probability, which allows for all 74 variants of the programme, is 0.00.

These figures replace an earlier version. The price panel was rebuilt with split-adjusted volume, blank minutes before a stock's first trade, repaired split errors and bad prints, and two recovered stocks (WBD and WDC). The conclusion did not change.

## What was tried
Seven variants. The starting rule was kept.
- Ranking window 30 minutes: Sharpe -2.08. Window 120 minutes: Sharpe -2.83.
- Hold 60 minutes: Sharpe -1.92. Hold 240 minutes: Sharpe -1.92.
- Before the data fix, and not rerun: 5 stocks per side, Sharpe -1.66; window 30 with hold 30, Sharpe -2.81.

## Why it fails
- **Laggards and leaders do not converge.** The average trade makes -0.07 bp before costs, which is indistinguishable from zero (t-statistic -0.11).
- **It is no better than chance.** Before costs, random sides average -0.01 bp per trade (spread between draws 0.52 bp) and random stocks 0.19 bp (spread 0.34 bp). The rule's -0.07 bp is within both spreads.
- **Turnover is fixed and large.** The book trades twice its equity every day, about 4 bp a day at the headline cost.
- **Any early effect did not last.** Average gross profit was 1.09 bp per trade in 2016-2019, -1.88 bp in 2020-2021 and -0.59 bp in 2022-2023. Every year lost money after costs.
- **A likely reason, not tested here:** these are among the most liquid stocks in the world, so temporary imbalances may be gone within minutes, while larger morning moves often carry news.

## Limits
- The book is neutral in dollars, not in beta or sector. Moves shared by one industry can dominate a side.
- Two share classes of one company, such as GOOG and GOOGL, can sit on the same side. Those slots are one bet, not two.
- News and earnings days are not removed, because the panel has no news data.
- 17.7% of member-days in 2016-2023 cannot be traded: 14.3% have no usable prices (mostly companies later acquired or delisted) and 3.4% have prices but fail the trading-activity test. These shares come from the panel and membership list.
- Locates and short-sale restrictions are not modelled. They would only make the result worse.
