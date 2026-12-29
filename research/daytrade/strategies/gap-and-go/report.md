# Gap and go

**Development data only, 2016-2023.** The rule loses money even with no costs. Big, busy gaps in Nasdaq-100 stocks did not keep going after 9:35.

Every figure comes from `result_dev.json` unless a sentence says otherwise. The price and volume panel was rebuilt on 2026-12-28: volume is now split-adjusted, minutes before a stock's first trade are blank, split changes inside a session and bad prints are repaired, and WBD and WDC are back in. All results here use the rebuilt panel.

## Hypothesis
A large gap on unusual volume is a reaction to news. If investors absorb news slowly and the first minutes confirm the gap, the move should continue. [Chan (2003)](https://ideas.repec.org/a/eee/jfinec/v70y2003i2p223-260.html) finds drift after news, mostly bad news, and reversal without it, over months. [Zarattini, Barbon & Aziz (2024)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284) use opening volume to find stocks with news. The exact rule is ours; neither paper tests it.

## Rule
1. At 9:35, keep index members that opened at least 1 daily standard deviation (previous 20 days) away from the previous close.
2. Of those, keep the ones whose first-5-minute volume is at least 2x its 14-day average and whose 9:35 price is beyond the open in the gap's direction.
3. Only then take the 10 with the highest relative volume, and trade in the gap's direction.
4. Enter at the 9:35 open. Stop at the far end of the first 5 minutes' range. No target. Close at the end of the day.
5. 1/10 of equity per trade, no leverage.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | -2.7% | -0.67 | 21.3% | -9.72 bp |
| 2 bp | -3.7% | -0.94 | 26.9% | -13.72 bp |
| 5 bp | -5.3% | -1.35 | 35.3% | -19.72 bp |

There were 2,153 trades on 1,103 of 2,012 days, held 207 minutes on average. The average trade loses 9.72 bp before costs, so no cost level makes it profitable.

## Why it fails
- **The signal shows no skill.** Before costs, the rule does worse than chance:

| Average gross per trade | Mean | Spread between draws (1 sd) |
|---|---|---|
| The rule | -9.72 bp | |
| Random side, 20 draws | -4.00 bp | 3.90 bp |
| Random stock, 20 draws | 1.53 bp | 3.87 bp |

Against random sides the gap is within two spreads, so the direction adds nothing we can measure. Against random stocks the rule is worse by about three spreads. If anything, confirmed busy gaps were bad stocks to follow.
- **Winners do not pay for the stops.** 1,146 trades were stopped at -144.56 bp net on average; the 1,007 held to the close made +135.18 bp.
- **Both sides lose.** Shorting confirmed gaps down averages -18.15 bp net, and buying gaps up -9.22 bp.
- **It loses in every year** from 2016 to 2023 at 2 bp, worst in 2020 (-7.3%) and 2018 (-6.5%).

A likely reading is that news in these large, closely watched stocks is already in the price by 9:35. We did not test that directly.

The bootstrap p-value at 2 bp is 0.99, and the deflated Sharpe probability is 0.00 after counting all 74 variants of the programme (0.95 is the bar).

## Variants
We looked at 7: this first specification, which we kept, the 4 neighbours below, and confirmation windows of 15 and 30 minutes. The table's variants all lose before costs too. The two longer windows were run before the data fix, and also lost with and without costs.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| min_gap_vol | 0.5 | -5.3% | -1.11 | 3,463 | -12.27 bp |
| min_gap_vol | 1.0 (chosen) | -3.7% | -0.94 | 2,153 | -13.72 bp |
| min_gap_vol | 2.0 | -1.5% | -0.50 | 985 | -12.08 bp |
| min_rel_volume | 1.5 | -2.0% | -0.40 | 2,820 | -5.31 bp |
| min_rel_volume | 2.0 (chosen) | -3.7% | -0.94 | 2,153 | -13.72 bp |
| min_rel_volume | 3.0 | -1.8% | -0.52 | 1,313 | -10.65 bp |

## Limits
- **Missing stocks.** We could trade 73% of index member-days in 2016, 75.5% to 83.1% a year in 2017-2021, and 93% to 94% in 2022-2023 (`data_quality.json`). The gaps are mostly companies later acquired or delisted, so the sample has survivorship bias. We could not measure its size or direction.
- **No case for the opposite trade.** The loss before costs is not significant at the usual 5% level (t = -1.89), and the reversed trade would need its own stop and its own test.
- **No news data.** We infer news from volume.
- **Not modelled.** Trading halts and short-sale restrictions, which matter most on days with large gaps.
