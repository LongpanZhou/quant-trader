# Gap fade

**Development data only, 2016-2023.** The rule earns nothing before costs (-0.19 bp per trade) and loses money after them.

Every figure comes from `result_dev.json` unless a sentence says otherwise. The price and volume panel was rebuilt on 2026-12-28: volume is now split-adjusted, minutes before a stock's first trade are blank, split changes inside a session and bad prints are repaired, and WBD and WDC are back in. All results here use the rebuilt panel.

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
| 0 bp | -0.5% | -0.04 | 32.8% | -0.19 bp |
| 2 bp | -5.9% | -0.87 | 42.2% | -4.19 bp |
| 5 bp | -13.4% | -2.11 | 68.8% | -10.19 bp |

There were 11,119 trades on 1,809 of 2,012 days, held 68 minutes on average. Breakeven is -0.10 bp per side, so no positive cost level breaks even.

## Why it fails
- **Gaps are as likely to widen as to fill.** 3,027 trades reached the previous close and 3,071 hit the equally distant stop. The 5,021 closed at 11:30 averaged -3.37 bp net, which is mostly cost.
- **It does not beat chance.** Before costs the rule sits between the two random versions, within two spreads of each:

| Average gross per trade | Mean | Spread between draws (1 sd) |
|---|---|---|
| The rule | -0.19 bp | |
| Random side, 20 draws | 0.08 bp | 1.33 bp |
| Random stock, 20 draws | -1.00 bp | 0.64 bp |

- **It got worse.** The average trade before costs went from 1.35 bp in 2016-2019 to 1.06 bp in 2020-2021 and -3.62 bp in 2022-2023. At 2 bp only 2018 and 2020 made money, and 2022 alone lost 21.9%.

The bootstrap p-value at 2 bp is 0.99, and the deflated Sharpe probability is 0.00 after counting all 74 variants of the programme (0.95 is the bar).

## Variants
We looked at 8: this first specification, which we kept, the 4 neighbours below, no volume filter, a stricter volume filter (0.7x) and a stop three times wider. The table's variants all lose at 2 bp. The last three were run before the data fix and also lost at 2 bp. Changing the volume filter did not make fading profitable, so the "no news" part of the idea found no support here.

| Parameter | Value | CAGR at 2 bp | Sharpe | Trades | Average net per trade |
|---|---|---|---|---|---|
| min_gap_vol | 0.25 | -7.7% | -1.03 | 18,243 | -3.40 bp |
| min_gap_vol | 0.5 (chosen) | -5.9% | -0.87 | 11,119 | -4.19 bp |
| min_gap_vol | 1.0 | -0.4% | -0.08 | 2,105 | -1.21 bp |
| exit_minute | 60 | -5.8% | -1.12 | 11,119 | -4.21 bp |
| exit_minute | 120 (chosen) | -5.9% | -0.87 | 11,119 | -4.19 bp |
| exit_minute | 390 | -9.2% | -1.18 | 11,119 | -6.71 bp |

Gaps of at least 1 standard deviation lose the least, but still lose, on far fewer trades. We did not switch to that setting after seeing it.

## Limits
- **Missing stocks.** We could trade 73% of index member-days in 2016, 75.5% to 83.1% a year in 2017-2021, and 93% to 94% in 2022-2023 (`data_quality.json`). The gaps are mostly companies later acquired or delisted, so the sample has survivorship bias. We could not measure its size or direction.
- **Entry at 9:35** misses any reversal in the first five minutes.
- **Target fills** are assumed as soon as the price touches the previous close, which is slightly generous.
- **Dividends.** Most previous closes are not adjusted for dividends, so ex-dividend days show a small false gap down.
- **Not modelled.** Trading halts and short-sale restrictions.
