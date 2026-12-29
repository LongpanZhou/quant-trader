# Last half-hour momentum (QQQ)

**Development data only, 2016-2023.** This fails. We find no sign of the published effect in this sample, even before costs. Source of all results: `result_dev.json`.

## Hypothesis
Investors who rebalance late, and traders who act late on the morning's news, push the last half hour in the same direction as the move from yesterday's close to 10:00. Source: [Gao, Han, Li & Zhou (2018), "Market intraday momentum"](https://ideas.repec.org/a/eee/jfinec/v129y2018i2p394-414.html), who used an S&P 500 ETF from 1993 to 2013. Our sample starts after theirs ends.

## Rule
1. At 10:00, measure QQQ's return since yesterday's close.
2. Thirty minutes before the close (15:30, or 12:30 on half days), buy QQQ if that return was positive, short it if negative.
3. Use 100% of equity with no stop, and close at the end of the session.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 0.1% | 0.05 | 22.9% | 0.12 bp |
| 2 bp | -9.5% | -1.63 | 55.1% | -3.88 bp |
| 5 bp | -22.1% | -4.15 | 86.5% | -9.88 bp |

There were 2,007 trades, at most one a day. The average trade earns 0.12 bp before costs, and the breakeven cost is 0.06 bp per side.

The panel was rebuilt after an audit. The results at each cost did not change for this strategy. The placebo now uses 20 draws, and the deflated Sharpe (0.00) now counts all 74 variants in the programme.

## Why it fails
- **There is no signal to pay the costs with.** At 0 bp the Sharpe is 0.05 (t-statistic 0.14) and 50.5% of trades win.
- **The direction shows no edge.** The rule earns 0.12 bp gross per trade. Random sides average -0.08 bp over 20 draws with a standard deviation of 1.02, so the rule is within the spread.
- **The daily round trip is expensive.** It costs about 4 bp a day at the headline rate, which gives a CAGR of -9.5%.
- **2020 is the only positive year** (+4.4%). The paper reports a stronger effect in volatile markets, but one year proves little. Gross profit per trade was 0.64 bp in 2016-2019, 1.43 bp in 2020-2021 and -2.25 bp in 2022-2023.

## Variants
We looked at 9: the published rule, its 6 neighbours below, trading only when the 15:00-15:30 move agrees (also from the paper), and a stock version that buys the 10 strongest and shorts the 10 weakest index members.

| Parameter | Value | CAGR | Sharpe | Trades |
|---|---|---|---|---|
| first | 15 | -9.6% | -1.65 | 2,007 |
| first | 30 (chosen) | -9.5% | -1.63 | 2,007 |
| first | 60 | -8.8% | -1.52 | 2,008 |
| last | 15 | -9.2% | -1.94 | 2,007 |
| last | 30 (chosen) | -9.5% | -1.63 | 2,007 |
| last | 60 | -7.6% | -1.01 | 2,007 |
| min_move | 0.0 (chosen) | -9.5% | -1.63 | 2,007 |
| min_move | 0.005 | -4.8% | -0.95 | 899 |
| min_move | 0.01 | -1.7% | -0.37 | 414 |

All of these lose at 2 bp. A larger minimum move loses less mainly because it trades less: the loss per trade stays between 3.18 and 4.29 bp. The last two variants were run before the data fix and not rerun. The agreement filter raised the gross profit per trade, but not enough to cover 2 bp per side. The stock version lost money even at 0 bp.

## Limits
Entry is at the 15:30 open and exit at the last minute bar's close, not the closing auction. Macro-announcement days, where the paper reports a stronger effect, were not tested separately. The simulator fills an order in a minute without a trade at the previous close; the audit, run before the data fix, found no such fill in this strategy.
