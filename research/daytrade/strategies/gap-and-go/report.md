# Gap and go

**Development data only, 2016-2023.** The rule loses money even with no costs. Big, busy gaps in Nasdaq-100 stocks did not keep going after 9:35.

## Hypothesis
A large gap on unusual volume is a reaction to news. If investors absorb news slowly and the first minutes confirm the gap, the move should continue. [Chan (2003)](https://ideas.repec.org/a/eee/jfinec/v70y2003i2p223-260.html) finds drift after news and reversal without it, over months. [Zarattini, Barbon & Aziz (2024)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284) use opening volume to find stocks with news. The exact rule is ours; neither paper tests it.

## Rule
1. At 9:35, keep index members that opened at least 1 daily standard deviation (previous 20 days) away from the previous close.
2. First-5-minute volume must be at least 2x its 14-day average. Take the 10 highest.
3. Trade in the gap's direction, and only if the 9:35 price is beyond the open in that direction.
4. Enter at the 9:35 open. Stop at the far end of the first 5 minutes' range. No target. Close at the end of the day.
5. 1/10 of equity per trade, no leverage.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | -2.4% | -0.61 | 20.6% | -8.93 bp |
| 2 bp | -3.5% | -0.88 | 25.7% | -12.93 bp |
| 5 bp | -5.0% | -1.29 | 33.9% | -18.93 bp |

There were 2,134 trades on 1,101 of 2,012 days, held 208 minutes on average. The average trade loses 8.93 bp before costs, so no cost level makes it profitable.

## Why it fails
- **The direction adds nothing.** At 2 bp, a random side at the same times has a mean Sharpe of -0.59 over 10 draws. The rule has -0.88.
- **Winners do not pay for the stops.** 1,129 trades were stopped at -144.50 bp net on average; the 1,005 held to the close made +134.87 bp.
- **Shorts are worse than longs.** Shorting confirmed gaps down averages -19.05 bp net, against -6.71 bp for longs.
- **It loses in every year** from 2016 to 2023 at 2 bp, worst in 2018 (-7.2%) and 2020 (-7.1%).

A likely reading is that news in these large, closely watched stocks is already in the price by 9:35. We did not test that directly.

## Variants
We looked at 7: this first specification, which we kept, the 4 neighbours below, and confirmation windows of 15 and 30 minutes. All 7 lose money, with and without costs.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| min_gap_vol | 0.5 | -5.2% | -1.10 | 3,423 | -12.26 bp |
| min_gap_vol | 1.0 (chosen) | -3.5% | -0.88 | 2,134 | -12.93 bp |
| min_gap_vol | 2.0 | -1.7% | -0.58 | 974 | -14.08 bp |
| min_rel_volume | 1.5 | -2.0% | -0.41 | 2,780 | -5.41 bp |
| min_rel_volume | 2.0 (chosen) | -3.5% | -0.88 | 2,134 | -12.93 bp |
| min_rel_volume | 3.0 | -2.0% | -0.61 | 1,309 | -12.29 bp |

## Limits
The losses are not a reason to trade the opposite way: the loss before costs is not statistically significant (t = -1.73), and the reversed trade would need its own stop and its own test. We infer news from volume and have no news data. Trading halts and short-sale restrictions, which are common on these days, are not modelled.
