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

It passed all five conditions set for 2000-2026. Return that QQQ does not explain: 3.6% a year (t 3.0, 0.005 after Holm). In place of US stocks, 8 of 10 foreign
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

## The same portfolio in 1972-2000: not stable

A later check (stress_early.py) held it to the "stable" bar below on the years before the book. 1972-1986 had not been looked at.

| After cash | 1972-2000 | 2000-2026 |
|---|---|---|
| Sharpe ratio | 0.41 (US stocks 0.48) | 0.73 (QQQ 0.39) |
| Five-year windows above zero | 86% | 100% |
| Worst drawdown | 16% | 16% |
| Worst ten-year Sharpe ratio | -0.17 | 0.46 |

The bar asks for 0.5 and 95%. So its steady return after cash belongs to the years since 2000. What held in both periods is the small drawdown.

## Verdict

The permanent portfolio has kept losses small for 54 years. Its return above T-bills is not dependable: it was near zero or below for a whole
decade before 2000. It is not a way to earn more than QQQ.

## Mixing it with QQQ: failed on unseen data

Half QQQ, half permanent portfolio looked better than QQQ in 2000-2026 (from 2010: Sharpe 0.90 against 0.83). PLAN3.md fixed a test on data that
had not been looked at. It met two of its five conditions, so it is not called reliable.

| Unseen data | Mix | Index alone | |
|---|---|---|---|
| Nasdaq, 1972-2000 | 0.53 | 0.48 | p 0.24, needed 0.05 |
| of which 1972-1986 | 0.38 | 0.21 | |
| of which 1987-2000 | 0.69 | 0.75 | behind |
| 14 new markets, 2000-2026 | better in 14 | | average gap 0.16, p 0.001 |
| 7 markets before 2000 | better in 0 | | average gap -0.05 |

The split is by period, not by market. Gold and long Treasuries helped after 2000 (and in 1972-1986), and did not in 1987-2000. All 14 wins share the same gold and bond
returns, so they are close to one observation. The mix always lowered the drawdown; a higher Sharpe ratio is not dependable.

## Twelve more published rules, one batch: none passed

PLAN4.md set two bars, "beats QQQ" and "stable", with every p-value corrected for all 24 rules tried. Scored after publication only.

- **Beats QQQ:** none. The closest gaps are industry momentum (+0.21), the 200-day average (+0.10) and big past winners (+0.06); all three were behind in their later half. The best
  corrected p-value is 1.0.
- **Stable:** none of the twelve. The 200-day average on the unlevered Nasdaq came closest: Sharpe 0.65 since 1993, 96% of five-year windows above zero, drawdown 37%
  against 81%. It misses one point by a hair (94.5% of windows at twice the cost, 95% needed), and its Sharpe ratio has been behind the Nasdaq's in the later half.
- Five rules show a Sharpe ratio of 0.77 to 0.97. That is mostly the Nasdaq's own good run: it had 0.81 to 0.92 over the same months.
- The tests could only have detected gaps of 0.16 to 0.69, so a small real edge may have been missed.

The foreign step was not run: no rule reached it.

## Where the search stands

Four rounds, 24 rules, every bar set beforehand. **No rule is shown to beat QQQ after risk, or to be stable in every period, on data it was not
chosen on.** The batch was declared the last one on this history: with more tries a pass by luck becomes likely. What can still add evidence is
time: days after 2026-10-23.

## More validation (PLAN5.md)

**A. Overfitting in the library.** Picking the best of the 46 curves on half of 2016-2026 and holding it on the other half: its Sharpe ratio fell by 0.42 at the median, and it did worse than QQQ in 21% of
12,870 splits. The probability of backtest overfitting is 23%. This is a floor: the settings were tuned on all of these years. The curve picked most often (56%),
family-regime-switch, is one that failed abroad.

**B. The 200-day rule on 24 foreign indexes: missed both bars.**

| Since 1993 or first usable year | 200-day rule | Index |
|---|---|---|
| Average Sharpe ratio | 0.37 | 0.34 |
| Higher in | 14 of 24 (16 needed) | |
| "Stable" in | 3 of 24 (16 needed) | |
| Average worst drawdown | 32% | 57% |

The drawdown was smaller in **24 of 24**. That is the one effect here that showed up everywhere: the rule cuts large losses. It does not raise the Sharpe ratio reliably (p 0.35).

**C. Forward test, running from the first session of 2027.** `forward.py` scores seven frozen rules after each daily update; the result is in the summary of the daily job. In simulation the chance of any
false pass in ten years is 0.5%. The price is time: a true Sharpe gap of 0.8 takes between 3 and more than 10 years to show, one of 0.3 usually more than ten.

## The 200-day rule on 100 years of history (PLAN6.md): five of six points, so the claim is not called proven

The claim: the rule avoids large losses through timing, not only by holding cash 27% of the time. Shuffled markets keep the real returns and volatility but have no long swings.

| | Rule | Index | |
|---|---|---|---|
| US market 1927-2026, worst drawdown | 41% | 84% | larger cut than in 99.8% of shuffled markets: met |
| 1927-1959 / 1960-1992 / 1993-2026 | 41 / 30 / 24% | 84 / 48 / 55% | met |
| 49 US industries, average | 60% | 87% | smaller in 48, and in 47 than with random timing: met |
| 24 foreign indexes, average | 37% | 61% | larger cut than in 94.0% of shuffles of the 22 with data since 1999, 99.8% needed: **missed** |
| Growth a year, US / abroad | 10.0 / 8.0% | 10.2 / 8.7% | within 2 points: met |
| 100, 150, 250 and 300 days | 36 to 53% | 84% | met |

- Out of the market as often but at random times, the US drawdown would have been about 76%. Timing did most of the work.
- **What it costs has gone up.** From 1993 it grew 8.7% a year against 10.9%, from 2010 9.3% against 14.1%. The Sharpe ratio was 0.55 against 0.52 and 0.67 against 0.75. The equal growth over the century comes from
  before 1960.
- It was behind the index in 54 of 100 years. It pays in a few: 1931, 1974, 2008. It trades about six times a year. Taxes are not counted.
- The paper used the Dow to 1986, so the US result before 1987 is not independent evidence.

## Day-trading rules on securities they have never seen (PLAN7.md): none works

`relvol`, `noise` and `pair` beat holding QQQ on QQQ itself, where they were chosen. Run unchanged on other funds and on large NYSE companies, 2017-01 to 2026-10, after costs:

| Rule | Stock funds: Sharpe, rule / holding | Better in | NYSE companies: rule / holding | Better in |
|---|---|---|---|---|
| `relvol` | 0.34 / 0.50 | 7 of 28 | 0.24 / 0.43 | 1 of 29 |
| `noise` | -0.17 / 0.48 | 2 of 22 | 0.08 / 0.43 | 0 of 29 |
| `pair` | 0.09 / 0.48 | 1 of 22 | 0.17 / 0.43 | 0 of 29 |

All four points failed for every rule in both groups, in both halves. Their lead on QQQ is best read as luck in choosing. Ten securities (XLY PG HD MRK MMM LLY ABT UPS AXP BRK.B) were
dropped by the data check before any rule was run on them. Costs matter on cheap shares, where one cent is several basis points: part of the loss is cost, not direction.

**Fault found after the run.** The minute data of seven funds (XLK XLI XLB XLV XLP XLU EWJ) jumps back and forth in some years (one-minute returns with a yearly lag-1 correlation below -0.2), which
makes any rule that follows a move lose too much. The table above includes them and overstates the loss. Without them the average gap in the funds is:

| Rule | Gap as run | Gap without the seven | Better in |
|---|---|---|---|
| `relvol` | -0.16 | -0.14 | 6 of 21 |
| `noise` | -0.65 | -0.24 | 2 of 15 |
| `pair` | -0.39 | -0.16 | 1 of 15 |

The verdict is the same. None of the seven is in the NYSE group, so its numbers stand.

## Ranking many stocks by four famous traits (PLAN8.md): not accepted

Cheap, strong, profitable and slow to expand, in equal parts, large companies. Sharpe ratios after cash, 1999-04 to 2026-10; QQQ has 0.46.

| Form | Sharpe | Gap | p | 1999-2012 | 2013-2026 |
|---|---|---|---|---|---|
| pick, US | 0.58 | +0.12 | 0.25 | +0.11 | -0.07 |
| pick, world | 0.50 | +0.04 | 0.41 | +0.24 | -0.34 |
| hedge, US | 0.51 | +0.04 | 0.45 | +0.26 | -0.39 |
| hedge, world | 0.63 | +0.17 | 0.27 | +0.46 | -0.33 |

Each one is ahead over the whole period and behind since 2013: the lead comes from the Nasdaq's 81% fall after 2000. Abroad, where the traits were not found, both forms were ahead of the local
market in all three regions (pick +0.04 to +0.08, p 0.004; hedge +0.10 to +0.23, p 0.09), short of the corrected bar of 0.0016.

## Every published stock signal, each used only after publication (PLAN9.md): not accepted

179 signals, 37 live in 1999 and 164 in 2025, equal money in each. Sharpe ratios after cash and measured trading costs, 1999-04 to 2025-12:

| Form | Before costs | After costs | QQQ | p | 1999-2012, form / QQQ | 2013-2025, form / QQQ |
|---|---|---|---|---|---|---|
| long: the best fifth | 0.51 | 0.48 | 0.46 | 0.46 | 0.26 / 0.13 | 0.75 / 1.06 |
| long-short: best against worst | 0.72 | 0.30 | 0.46 | 0.65 | 0.60 / 0.13 | -0.22 / 1.06 |

Costs take more than half of the long-short return, and nothing is left of it after 2013. The long form has been an ordinary stock fund (correlation with QQQ 0.85).

## QQQ plus a slow long-short stock book (PLAN10.md): the best candidate so far, not accepted

QQQ held in full, plus 100 long and 100 short in the 96 slow published signals, each used only after its paper. After costs, 1999-04 to 2025-12:

| | With the book | QQQ alone |
|---|---|---|
| Sharpe ratio, all years | **0.59** | 0.46 |
| 1999-2012 | 0.29 | 0.13 |
| 2013-2025 | 1.09 | 1.06 |
| 2016-2025 | 1.00 | 0.95 |
| Growth a year | 12.5% | 10.3% |
| Worst drawdown | 66% | 81% |

Points met: 2 and 3, so it is ahead of QQQ in every period at normal costs. Points missed:

- 1: p is 0.0016 and the bar was 0.0014 (36 tries). A near miss, and the idea came from the same US history, so this p-value flatters it.
- 4: at twice the costs 2013-2025 is 0.01 behind QQQ.
- 5 to 8: **abroad there is nothing.** Average Sharpe 0.409 against 0.404 for the local market (p 0.42), ahead in 13 of 22 countries (15 needed), +0.03 before 2013 and -0.03 after, -0.09 at twice the costs.
  Before costs the gap is +0.10. The abroad costs are an assumption and a high one, since turnover could not be measured there.

Most of the US gain is from 1999-2012 (2.8% a year of extra return overall, t 4.3; since 2013 0.8%, t 1.1). The book leans against the Nasdaq (beta -0.15), which paid off when it fell 81%. In practice it
takes a margin account, 200% long and 100% short, and hundreds of positions. Not counted: taxes, margin limits, shares that cannot be borrowed. Counted too high: trades of different signals are not netted.

Ten plans, 36 tries. The bar was met by none. Any further rule on the same US history starts with a higher bar and a greater chance of a lucky pass.

## Strong-night stocks, bought at the close and sold in the morning (PLAN11.md): does not work

After costs, 2016-02 to 2026-10. QQQ has a Sharpe ratio of 0.85 over these days.

| Form | Sharpe | Gap 2016-2020 | Gap 2021-2026 |
|---|---|---|---|
| switch: top fifth at night, QQQ by day | 0.47 | -0.31 | -0.42 |
| overlay: QQQ, plus long-short at night | 0.27 | -0.53 | -0.60 |

- In the Nasdaq-100 the strongest fifth earned 3.6 bp a night more than the average stock (t 3.3) and 2.6 bp more than QQQ. The switch costs about 5.6 bp a day, twice that.
- In about 360 S&P 500 stocks outside the Nasdaq-100 the effect is **zero**: -0.05 bp a night (t -0.07). One standard error is about 0.7 bp, so an effect large enough to pay for the trading is ruled out there.
- The paper's effect (1993-2013, all but the smallest stocks) is not visible in large companies since 2016. 158 of 768 past members have no minute data, mostly delisted companies.

Eleven plans, 38 tries, none accepted. The best candidate is still the slow long-short book of PLAN10.md.
