# Expiry morning reversal

**Development data only, 2016-2023. This rule does not beat holding QQQ.** It made 1.5% a year after costs; QQQ made 18.0%. The effect is published and has the right sign here, but it rests on a few good mornings.

Numbers come from `result_dev.json` unless marked *(side check)*: those come from exploration scripts that are not in this folder.

## Hypothesis
Many index options settle on the opening prices of the third Friday of the month. [Baltussen, Terstegge & Whelan (2024)](https://www.aeaweb.org/conference/2025/program/paper/N7rsBN2N) find that index prices rise the night before and give it back by about noon, and suggest option dealers' hedging as the cause. They report the same pattern for the Nasdaq-100. Their main sample is 2003-2021, so only 2022-2023 comes after it.

## Rule
1. Trade only on the third Friday of the month. Skip it if the exchange is closed.
2. Short QQQ at 9:31 with 100% of equity, no leverage, no stop.
3. Buy back at 12:00.

The date is known years ahead. We cannot earn the overnight rise, because every strategy here is flat at night.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 2.0% | 0.84 | 2.4% | 16.9 bp |
| 2 bp | 1.5% | 0.65 | 2.8% | 12.9 bp |
| 5 bp | 0.8% | 0.35 | 4.5% | 6.9 bp |
| QQQ, held | 18.0% | 0.84 | 35.6% | |

There were 94 trades in eight years. Breakeven cost is 8.45 bp per side. At 4x leverage the 2 bp result is 5.8% a year with an 11.1% drawdown and the same Sharpe *(side check)*, still far below QQQ.

| Period, 2 bp | CAGR | Sharpe | Trades | Average gross per trade |
|---|---|---|---|---|
| 2016-2019 | 0.0% | 0.02 | 47 | 4.3 bp |
| 2020-2021 | 3.6% | 1.62 | 24 | 33.7 bp |
| 2022-2023 | 2.4% | 0.75 | 23 | 25.2 bp |

## Is it real?
**For:**
- The mechanism and the times were published; we did not search for them.
- 2022-2023, after the paper's main sample, was positive, though it is only 23 trades.
- All other Fridays together earned 2.0 bp gross on the same trade, against 16.9 bp here *(side check)*. Second Fridays alone earned 10.1 bp, so the contrast is not clean.

**Against:**
- **A few days carry it.** Without its 10 best days the rule loses 1.7% in total.
- **It is not significant after counting trials.** The deflated Sharpe probability is 0.23 with the 100 variants registered when this ran; the bar is 0.95. Counting the 48 other variants from this study, which no folder records, lowers it further.
- **Timing matters.** Entering at 9:45 instead of 9:31 cuts the net trade from 12.9 to 6.6 bp.
- **It is weaker on SPY**, at 6.9 bp gross *(side check)*, although the paper's main evidence is on the S&P 500.
- **2016-2019 made nothing**, which is half the sample.

## Variants
We looked at 14, two more than the brief allows. Average net per trade at 2 bp:

| Parameter | Value | CAGR | Sharpe | Net per trade |
|---|---|---|---|---|
| entry_minute | 1 (chosen) | 1.5% | 0.65 | 12.9 bp |
| entry_minute | 5 | 1.3% | 0.59 | 11.3 bp |
| entry_minute | 15 | 0.8% | 0.38 | 6.6 bp |
| exit_minute | 120 | 1.1% | 0.49 | 9.2 bp |
| exit_minute | 150 (chosen) | 1.5% | 0.65 | 12.9 bp |
| exit_minute | 180 | 2.1% | 0.75 | 18.3 bp |

The other nine *(side checks)* were: entry at 9:30 and at 9:32, exit at 11:00, holding to the close, SPY, TQQQ, only quarterly expiries, only the other months, and buying on the Thursday before. We kept the paper's noon exit and the first entry the simulator normally allows, although a 12:30 exit and a 9:30 entry did better.

## Limits
- 94 trades are few, and one large morning moves the average.
- Spreads are wide in the first minutes, so 2 bp may be too kind at 9:31.
- When the exchange is closed on the third Friday, we skip the month rather than move the trade to Thursday.
- Options that expire daily have grown quickly, which could change the effect.
