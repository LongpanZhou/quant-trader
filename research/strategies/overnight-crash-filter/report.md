# Slow overnight average: report

> **Rule replaced on 2027-01-01.** The first version did not do what its papers describe. This one follows its main paper,
> shorts included. It was fixed in a commit before its first run and run once. The first version is in `research/archive/replaced/overnight-crash-filter/`.

**Result: it fails.** 2016-2026: 0.13% CAGR / 31.92% DD / 0.07 Sharpe; 1384 fills. 2016-2023: 2.07% CAGR / 31.92% DD / 0.22 Sharpe. From 2024: -5.23% CAGR / 25.61% DD / -0.39 Sharpe. QQQ over 2016-2026: 19.64% CAGR.

## Rules

1. Each month, compound SPY's overnight returns (close to next open, dividends included).
2. Average them with a weight of 1/121 on the newest month, which halves a month's weight after about seven years.
3. On the first session of a quarter, compare the average with its own history: z is how many standard deviations it is above its mean so far.
4. Hold minus z times the account in QQQ from the next open: long if z is negative, short if positive. Limits: 3 times long (with TQQQ), 2 times short.
5. Keep the money not in QQQ or TQQQ in T-bills.

## Does the paper reproduce?

Its own period (1997Q3 to 2019Q4), SPY opens and Ken French's market return, before costs:
| | Paper | Here |
|---|---:|---:|
| Next quarter's market return per standard deviation of the average | -3.2% (t -5.53) | -2.9% (t -4.90) |
| Same, intraday part | -2.2% (t -5.67) | -1.9% (t -3.51) |
| Alpha a quarter of the rule, past data only (Table V, Panel B) | 1.6% (t 2.68) | 1.0% (t 1.50) |

The main finding reproduces; the rule's alpha has the right sign but is weaker. It was also 1.6% (t 1.53) in the 27 quarters after the paper.
Alpha is not return: the rule is short on average, so it can have alpha and still lose money while the market rises.

## Costs

| A year, 2016-2026 | No cost | 1 bp per side (published) | 5 bp per side |
|---|---:|---:|---:|
| CAGR | 0.17% | 0.13% | -0.01% |

- Slippage is charged on the short sale and again on the cover.
- A short held overnight pays 0.5% a year on 102% of its value, by calendar day over 360. QQQ usually costs about 0.25%.
- Prices include dividends, so a short pays them. Short-sale proceeds earn no interest.

CAGRs in this table use every minute mark; those above use daily closes and can differ by a few hundredths.

## Caveats

The main finding reproduces on SPY for the paper's own years, but the rule was short most of the time from 2016 while QQQ rose 19.6% a year. The paper measures return beyond market risk, not total return. 5 bp per side barely changes the result; the borrow fee is charged at 0.5% a year.
