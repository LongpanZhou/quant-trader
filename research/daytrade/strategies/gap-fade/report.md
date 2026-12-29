# Gap fade

**Development data only, 2016-2023.** The rule earns nothing before costs and loses money after them.

## Hypothesis
A gap without unusual volume carries no news, so it should drift back toward the previous close. [Stübinger & Schneider (2019)](https://doi.org/10.3390/jrfm12020051) fade the 10 most extreme S&P 500 gaps for 120 minutes and report profits for 1998-2015. [Chan (2003)](https://ideas.repec.org/a/eee/jfinec/v70y2003i2p223-260.html) finds that moves without news reverse, over months. [Berkman, Koch, Tuttle & Zhang (2012)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1625495) find that high opening prices partly reverse during the day.

## Rule
1. At 9:35, keep index members that opened at least 0.5 daily standard deviations (previous 20 days) away from the previous close.
2. First-5-minute volume must be below its 14-day average, and the gap must still be open. Take the 10 largest gaps in standard deviations.
3. Enter at the 9:35 open against the gap: short a gap up, buy a gap down.
4. Target the previous close. Stop the same distance the other way. Otherwise exit at 11:30.
5. 1/10 of equity per trade, no leverage.

Unlike Stübinger & Schneider, we wait 5 minutes to see the volume, pick gaps by size where they use a statistical jump test, and do not hedge with the index.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | -0.1% | 0.02 | 29.5% | 0.08 bp |
| 2 bp | -5.5% | -0.82 | 39.4% | -3.92 bp |
| 5 bp | -13.1% | -2.05 | 67.9% | -9.92 bp |

There were 11,104 trades on 1,803 of 2,012 days, held 68 minutes on average. The average trade earns 0.08 bp before costs. Breakeven is 0.04 bp per side.

## Why it fails
- **Gaps are as likely to widen as to fill.** 3,021 trades reached the previous close and 3,067 hit the equally distant stop. The 5,016 closed at 11:30 averaged -3.12 bp net, which is mostly cost.
- **There is nothing left to pay costs with.** At 2 bp the Sharpe is -0.82. Random sides average -1.65 and random stocks -1.16, so the rule beats chance slightly, but it does not reach a profit.
- **It got worse.** The average trade before costs went from 1.32 bp in 2016-2019 to 1.89 bp in 2020-2021 and -3.41 bp in 2022-2023. At 2 bp, 2022 alone lost 20.6%.

## Variants
We looked at 8: this first specification, which we kept, the 4 neighbours below, no volume filter, a stricter volume filter (0.7x) and a stop three times wider. All 8 lose at 2 bp. Neither volume filter made fading profitable, so the "no news" part of the idea found no support here.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| min_gap_vol | 0.25 | -7.9% | -1.05 | 18,234 | -3.49 bp |
| min_gap_vol | 0.5 (chosen) | -5.5% | -0.82 | 11,104 | -3.92 bp |
| min_gap_vol | 1.0 | -0.4% | -0.07 | 2,099 | -1.05 bp |
| exit_minute | 60 | -5.3% | -1.03 | 11,104 | -3.85 bp |
| exit_minute | 120 (chosen) | -5.5% | -0.82 | 11,104 | -3.92 bp |
| exit_minute | 390 | -9.2% | -1.17 | 11,104 | -6.71 bp |

Gaps of at least 1 standard deviation lose the least, but still lose, on far fewer trades. We did not switch to that setting after seeing it.

## Limits
Entering at 9:35 misses any reversal in the first five minutes. The target assumes a fill as soon as the price touches the previous close, which is slightly generous. Previous closes are not adjusted for dividends, so ex-dividend days show a small false gap down.
