# ORB: stocks in play

**Development data only, 2016-2023.** The rule has a small edge before costs and loses money at 2 bp per side. It needs costs below 1.19 bp per side to break even.

## Hypothesis
Unusual opening volume marks stocks with news, and their first move tends to continue all day. Source: [Zarattini, Barbon & Aziz (2024), "A Profitable Day Trading Strategy For The U.S. Equity Market"](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284).

## Rule
1. At 9:35, keep index members whose first-5-minute volume is at least 1x its 14-day average. Take the 20 highest.
2. Long only if the first 5 minutes closed up, short only if they closed down.
3. Enter at the next minute's open after a 1-minute close beyond the opening range.
4. Stop at 10% of the 14-day average true range (ATR) from the signal price. No target. Close at the end of the day.
5. Risk 1% of equity per day split over 20 slots, at most 1/20 of equity each, no leverage.

Two differences from the paper: we trade only Nasdaq-100 members, and we wait for a closed bar beyond the range where the paper uses a resting stop order.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 3.7% | 1.02 | 5.6% | 2.33 bp |
| 2 bp | -2.6% | -0.70 | 27.3% | -1.67 bp |
| 5 bp | -11.3% | -3.26 | 62.0% | -7.67 bp |

There were 24,891 trades on 1,993 of 2,012 days, held 74 minutes on average. The average trade earns 2.33 bp before costs.

## Why it fails
- **There is some signal.** Before costs the Sharpe is 1.02 (t = 2.88). At 2 bp, flipping a coin for the side gives a mean Sharpe of -1.48 over 10 draws and random stocks give -1.39, both worse than the rule's -0.70.
- **It is too small for the cost.** A round trip costs about 4 bp and the average trade earns 2.33 bp.
- **The tight stop makes it a lottery.** 20,921 trades were stopped at -33.21 bp net on average; the 3,970 held to the close averaged +164.49 bp. Only 15% of trades win.
- **The profit is recent and may be luck.** At 2 bp, 2022 returned +8.7% and 2023 +0.1%; every year from 2016 to 2021 lost money. Without the best 10 days the total return falls from -18.7% to -30.7%.

## Variants
We looked at 7: the published settings, which we kept, and the 6 neighbours below. All of them lose at 2 bp, so the failure does not depend on the settings.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| minutes | 5 (chosen) | -2.6% | -0.70 | 24,891 | -1.67 bp |
| minutes | 15 | -3.2% | -0.85 | 25,069 | -2.05 bp |
| minutes | 30 | -4.5% | -1.41 | 24,428 | -3.01 bp |
| top | 10 | -1.4% | -0.25 | 14,286 | -0.74 bp |
| top | 20 (chosen) | -2.6% | -0.70 | 24,891 | -1.67 bp |
| top | 30 | -2.0% | -0.68 | 30,926 | -1.56 bp |
| stop_atr | 0.05 | -3.2% | -1.30 | 24,247 | -2.15 bp |
| stop_atr | 0.1 (chosen) | -2.6% | -0.70 | 24,891 | -1.67 bp |
| stop_atr | 0.2 | -2.8% | -0.58 | 25,004 | -1.97 bp |

## Limits
Stops fill exactly at the stop price unless a bar opens beyond it. With a stop this tight and most entries in the first half-hour, real slippage would probably be worse. The paper covers a much wider set of stocks, so this result says nothing about smaller ones.
