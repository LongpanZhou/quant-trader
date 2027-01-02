# Leveraged-fund rebalancing: report

> **Rule replaced on 2027-01-01.** The first version did not do what its papers describe. This one follows its main paper,
> shorts included. It was fixed in a commit before its first run and run once. The first version is in `research/archive/replaced/letf-rebalance-flow/`.

**Result: it fails.** 2016-2026: -0.16% CAGR / 12.63% DD / -0.03 Sharpe; 1197 fills. 2016-2023: 0.62% CAGR / 10.68% DD / 0.19 Sharpe. From 2024: -2.18% CAGR / 6.40% DD / -0.99 Sharpe. QQQ over 2016-2026: 19.64% CAGR.

## Rules

1. At 15:30, work out the funds' required trade: leverage x (leverage - 1) x assets x QQQ's return since yesterday's close, added over QLD, TQQQ, PSQ, QID and SQQQ.
2. Divide it by QQQ's average dollar volume in the last half hour over the past 21 sessions.
3. Compare the result with the past 252 sessions (at least 60).
4. Top tenth: buy QQQ with the whole account. Bottom tenth: short the same amount. Otherwise stay in cash.
5. Close the position at the 15:59 open. Skip days with an early close.

## Does the paper reproduce?

Before costs, 15:30 to the close:
| | Long/short a year | Sharpe |
|---|---:|---:|
| Paper, single stocks, 2012 to 2019 | 5.78% | 2.51 (0.05 after costs) |
| Here, QQQ, 2016 to 2019 | 1.12% (t 0.88) | 0.45 |
| Here, 2020 to 2026-10 | 1.63% (t 0.94) | 0.36 |
| Here, 2024 to 2026-10 | -1.01% (t -0.74) | -0.45 |

Same sign as the paper to 2023, never significant, negative since 2024. Ivanov & Lenkey (2018) find the effect economically
small because fund flows offset it.

## Costs

| A year, 2016-2026 | No cost | 1 bp per side (published) | 5 bp per side |
|---|---:|---:|---:|
| CAGR | 0.93% | -0.16% | -4.40% |

- Slippage is charged on the short sale and again on the cover.
- A short held overnight pays 0.5% a year on 102% of its value, by calendar day over 360. QQQ usually costs about 0.25%.
- Prices include dividends, so a short pays them. Short-sale proceeds earn no interest.

CAGRs in this table use every minute mark; those above use daily closes and can differ by a few hundredths.

## Caveats

This is an application of the paper, not a copy. Even before costs the effect on QQQ is not statistically significant, and it has been negative since 2024. The paper's own version of this trade has a Sharpe ratio of 0.05 after costs.
