# ORB: stocks in play

**Development data only, 2016-2023.** The rule makes a small profit before costs and loses money at 2 bp per side. It needs costs below 1.13 bp per side to break even, and most of the profit before costs does not clearly come from its direction.

Every figure comes from `result_dev.json` unless a sentence says otherwise. The price and volume panel was rebuilt on 2026-12-28: volume is now split-adjusted, minutes before a stock's first trade are blank, split changes inside a session and bad prints are repaired, and WBD and WDC are back in. All results here use the rebuilt panel.

## Hypothesis
Unusual opening volume marks stocks with news, and their first move tends to continue all day. Source: [Zarattini, Barbon & Aziz (2024), "A Profitable Day Trading Strategy For The U.S. Equity Market"](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284).

## Rule
1. At 9:35, keep index members whose first-5-minute volume is at least 1x its 14-day average. Take the 20 highest.
2. Long only if the first 5 minutes closed up, short only if they closed down.
3. Enter at the next minute's open after a 1-minute close beyond the opening range.
4. Stop at 10% of the 14-day average true range (ATR) from the signal price. No target. Close at the end of the day.
5. 1/20 of equity per trade, less only when the stop is more than 1% away. No leverage.

In practice this is an equal-weight strategy, because the stop is almost never more than 1% away. Differences from the paper:
- We trade only Nasdaq-100 members. The paper also requires a price above $5, average volume above 1 million shares and an ATR above $0.50.
- The paper risks 1% of equity on each position, with leverage up to 4x.
- The paper enters with a resting stop order at the edge of the range and measures its stop from the fill. We wait for a closed bar and measure the stop from the signal price.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 3.5% | 0.99 | 5.4% | 2.21 bp |
| 2 bp | -2.7% | -0.76 | 26.8% | -1.79 bp |
| 5 bp | -11.5% | -3.37 | 62.7% | -7.79 bp |

There were 25,031 trades on 1,994 of 2,012 days, held 73 minutes on average.

## Why it fails
- **The profit before costs is too small.** The average trade earns 2.21 bp and a round trip costs about 4 bp. Before costs the Sharpe is 0.99 (t = 2.79).
- **We cannot credit the direction or the stock choice.** Trades with a random side, or in random stocks, also earn money before costs:

| Average gross per trade | Mean | Spread between draws (1 sd) |
|---|---|---|
| The rule | 2.21 bp | |
| Random side, 20 draws | 1.32 bp | 0.51 bp |
| Random stock, 20 draws | 1.53 bp | 0.52 bp |

The rule is above both averages, but by less than two spreads, so we claim no edge from it. An audit run before the data fix points the same way: over half of the daily profit before costs came whichever side was taken. That part is what a very tight stop with exact fills earns on volatile stocks.
- **The tight stop makes it a lottery.** 21,063 trades were stopped at -33.16 bp net on average; the 3,968 held to the close averaged +164.74 bp. Only 15% of trades win.
- **One year made money.** At 2 bp, 2022 returned 8.0%; every other year lost, including 2023 (-1.2%). Without the best 10 days the total return falls from -19.9% to -31.7%.

The bootstrap p-value at 2 bp is 0.99, and the deflated Sharpe probability is 0.00 after counting all 74 variants of the programme (0.95 is the bar).

## Variants
We looked at 7: the published settings, which we kept, and the 6 neighbours below. All of them lose at 2 bp, so the failure does not depend on the settings.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| minutes | 5 (chosen) | -2.7% | -0.76 | 25,031 | -1.79 bp |
| minutes | 15 | -3.4% | -0.90 | 25,188 | -2.17 bp |
| minutes | 30 | -4.4% | -1.36 | 24,535 | -2.90 bp |
| top | 10 | -1.5% | -0.26 | 14,285 | -0.79 bp |
| top | 20 (chosen) | -2.7% | -0.76 | 25,031 | -1.79 bp |
| top | 30 | -2.4% | -0.83 | 31,126 | -1.87 bp |
| stop_atr | 0.05 | -3.2% | -1.26 | 24,395 | -2.10 bp |
| stop_atr | 0.1 (chosen) | -2.7% | -0.76 | 25,031 | -1.79 bp |
| stop_atr | 0.2 | -2.8% | -0.60 | 25,146 | -1.95 bp |

## Limits
- **Missing stocks.** We could trade 73% of index member-days in 2016, 75.5% to 83.1% a year in 2017-2021, and 93% to 94% in 2022-2023 (`data_quality.json`). The gaps are mostly companies later acquired or delisted, so the sample has survivorship bias. We could not measure its size or direction.
- **Slippage at the stop.** Stops fill exactly at the stop price unless a bar opens beyond it. In the audit, before the data fix, 1 bp of slippage at the stop cut the average gross trade from 2.33 to 1.49 bp, and 2 bp cut it to 0.65 bp.
- **Scope.** The paper covers a much wider set of stocks, so this result says nothing about smaller ones. Trading halts and short-sale restrictions are not modelled.
