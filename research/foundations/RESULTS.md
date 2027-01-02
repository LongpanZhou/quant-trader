# What holds up, 2027-01-01

The bars were written and committed before each run (PLAN.md, PLAN2.md). Sharpe ratios are after cash.

## The library: nothing passed

Five library rules and two textbook ones were run unchanged in ten foreign markets. None passed.

- Failed: ratio-froth, family-regime-switch, family-short-reversal, nasdaq-leveraged-trend, and the textbook 200-day trend and
  40% volatility target on a 3x fund.
- Undecided: vol-scaled-crash-stop. Better in 6 of 10 markets, average Sharpe 0.45 against 0.35. Its stop is what helps, and the gain
  disappears with stops filled 0.2% worse at 10 bp a side.

## Published rules, scored only after publication: one of four passed

The **permanent portfolio** (Browne 1999): a quarter each in US stocks, long Treasuries, gold and T-bills, reset once a year.
GTAA, risk parity and time-series momentum failed.

| 2000-09 to 2026 | Permanent portfolio | QQQ |
|---|---|---|
| Sharpe ratio | 0.67 | 0.36 |
| Growth a year | 6.5% | 8.1% |
| Worst drawdown | 16% | 80% |

It passed all five conditions. Return that QQQ does not explain: 3.6% a year (t 3.0, 0.005 after Holm). In place of US stocks, 8 of 10 foreign
indexes did better inside it than alone.

## What weakens that

Checked after seeing the result (stress_permanent.py):

- **It has not beaten QQQ lately.** From any start year from 2008 on, QQQ has the higher Sharpe ratio (2010: 0.83 against 0.73). The win over the
  whole window needs the 2000-2002 crash.
- The Sharpe gap over QQQ is 0.31 with a 95% range of -0.07 to 0.65.
- The unexplained return shrinks with the start date: t 2.3 from 2003, 1.6 from 2010, 1.0 from 2016.
- Before the book, 1987 to 2000, it lost clearly: 0.38 against 0.89 for the Nasdaq 100.
- Levered to QQQ's volatility (3.7 times) it grew 14.7% a year but fell 63%. Twice its size in real funds since 2010: 9.9% a year against
  18.6% for QQQ, Sharpe 0.63 against 0.85.
- Long Treasuries have added nothing since late 2013; stocks and gold carried it.

What does not break it: the reset month, monthly resets, 20 bp costs.

## Verdict

The permanent portfolio is a dependable way to hold money with a small drawdown: 65 of 65 ten-year windows had a positive Sharpe ratio (lowest 0.46;
QQQ's lowest was below zero). It is not a way to earn more than QQQ. Mixed half and half with QQQ since 2010, Sharpe was 0.90 against 0.83 for
QQQ alone, with a 26% drawdown instead of 35% and 12.7% a year instead of 18.1%; that mix was looked at after the fact.

No rule tested here is shown to beat QQQ in both return and risk.
