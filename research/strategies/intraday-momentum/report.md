# Last half hour follows the day: report

> **Rule replaced on 2027-01-01.** The first version did not do what its papers describe. This one follows its main paper,
> shorts included. It was fixed in a commit before its first run and run once. The first version is in `research/archive/replaced/intraday-momentum/`.

**Result: it fails.** 2016-2026: -3.03% CAGR / 31.63% DD / -0.58 Sharpe; 5436 fills. 2016-2023: -0.65% CAGR / 11.52% DD / -0.09 Sharpe. From 2024: -9.32% CAGR / 24.71% DD / -2.33 Sharpe. QQQ over 2016-2026: 19.64% CAGR.

## Rules

1. At 15:30, measure QQQ's return since the previous session's close.
2. If it is positive, buy QQQ with the whole account; otherwise short the same amount.
3. Close the position at the 15:59 open. Hold cash the rest of the time.
4. Skip days with an early close.

## Does the paper reproduce?

QQQ, before costs, 15:30 to the close:
| | Slope x 100 | Long/short a year | Sharpe |
|---|---:|---:|---:|
| Paper, 16 equity index futures, 1974 to 2020-05 | 4.18 (t 7.29) | 6.86% | 1.73 |
| Here, 2016 to 2020-05 | 5.50 (t 1.62) | 5.84% | 0.90 |
| Here, after the paper, 2020-05 to 2026-10 | 0.10 (t 0.13) | -0.22% | -0.04 |

It reproduces inside the paper's period and is gone after it. At 1 bp a side, a round trip every day costs about 5% a year,
so the run with costs is expected to lose money.

## Costs

| A year, 2016-2026 | No cost | 1 bp per side (published) | 5 bp per side |
|---|---:|---:|---:|
| CAGR | 1.94% | -3.03% | -20.59% |

- Slippage is charged on the short sale and again on the cover.
- A short held overnight pays 0.5% a year on 102% of its value, by calendar day over 360. QQQ usually costs about 0.25%.
- Prices include dividends, so a short pays them. Short-sale proceeds earn no interest.

CAGRs in this table use every minute mark; those above use daily closes and can differ by a few hundredths.

## Caveats

Before costs it made 5.8% a year to May 2020 and lost 0.2% a year after. It trades twice a day, so each basis point per side costs about 5 points a year: at 5 bp it loses 20.6% a year. It closes every day, so no borrow fee applies.
