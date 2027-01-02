# Twelve more published rules, one batch: fixed before the run

Written 2027-01-01. Twelve rules were tested before this (PLAN.md to PLAN3.md). They count here: with 12 new ones, 24 in all, every p-value
is corrected for 24 tries. This is the last batch on this history.

Each rule is scored only from the month after its publication year (the paper's own month where the table gives one) to 2026-10, monthly, after cash.

| Rule | Paper | Scored from | Cost a year |
|---|---|---|---|
| Turn of the month: Nasdaq on the last trading day and the first three, else T-bills | Lakonishok & Smidt (1988), Review of Financial Studies 1(4) | 1989-01 | 5 bp a trade |
| Winter only: Nasdaq from November to April, else T-bills | Bouman & Jacobsen (2002), American Economic Review 92(5) | 2003-01 | 5 bp a trade |
| 200-day average: Nasdaq while it closes above, else T-bills, traded at the next close | Brock, Lakonishok & LeBaron (1992), Journal of Finance 47(5) | 1993-01 | 5 bp a trade |
| Volatility-managed Nasdaq: size = long-run average variance / last month's variance, at most 1.5 | Moreira & Muir (2017), Journal of Finance 72(4) | 2018-01 | 5 bp a trade |
| Big past winners (top 30%, 12-2 months) | Jegadeesh & Titman (1993), Journal of Finance 48(1) | 1994-01 | 0.6% |
| Big cheap stocks (top 30% book-to-market) | Fama & French (1992), Journal of Finance 47(2) | 1993-01 | 0.2% |
| Big profitable stocks (top 30% operating profit) | Novy-Marx (2013), Journal of Financial Economics 108(1) | 2014-01 | 0.2% |
| Calm stocks (lowest fifth by variance) | Ang, Hodrick, Xing & Zhang (2006), Journal of Finance 61(1) | 2007-01 | 0.6% |
| Industry momentum: top 10 of 49 industries by 6-month return, held a month, equal parts | Moskowitz & Grinblatt (1999), Journal of Finance 54(4) | 2000-01 | 1.0% |
| Nasdaq plus half a position in momentum (long winners, short losers) | Jegadeesh & Titman (1993) | 1994-01 | 1.0% |
| Nasdaq plus half a position in profitability (long-short) | Novy-Marx (2013) | 2014-01 | 0.4% |
| Nasdaq plus half a position in value and momentum, equal parts | Asness, Moskowitz & Pedersen (2013), Journal of Finance 68(3) | 2014-01 | 0.7% |

Nasdaq is the Composite plus 1% a year in dividends until QQQ starts (1999-04), then QQQ. Stock portfolios are Ken French's, value-weighted. They are
not funds one can buy as such; the yearly costs are round estimates of trading and shorting.

## Two bars

**Beats QQQ**: all of
1. Sharpe ratio above the Nasdaq's over the same months, one-sided p (12-month blocks) below 0.05 after Holm with 24 tries;
2. above it in both halves;
3. still above it at twice the cost.

**Stable** (what a holder can rely on, whether or not it beats QQQ): all of
1. Sharpe ratio above zero, p below 0.05 after Holm with 24 tries;
2. Sharpe ratio of at least 0.5 in the whole window and 0.3 in each half;
3. above zero in at least 95% of rolling five-year windows;
4. worst drawdown at most half of the Nasdaq's over the same months;
5. points 2 and 3 still hold at twice the cost.

The permanent portfolio is shown next to them against the same "stable" bar. It was already seen, so it cannot count as a new pass.

**Abroad**, only for rules that clear a bar: timing rules on the 24 foreign indexes already downloaded, stock rules on Ken French's Europe, Japan and
Asia Pacific portfolios. A pass needs the same sign (gap for the first bar, Sharpe ratio above the local market for the second) in two thirds of them.

Also printed: the smallest Sharpe gap each test could have detected, so that a miss is not mistaken for proof of no effect.
