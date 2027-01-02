# Trading many stocks instead of timing one: fixed before the run

Written 2027-01-02. Goal set by the user: a strategy that trades various stocks and has a higher Sharpe ratio than holding QQQ.

Why stocks: a rule on one index makes one bet at a time, so luck and skill cannot be told apart. Holding hundreds of stocks by rank makes hundreds.

**The rule** uses the four traits with the longest published record, in equal parts, and only companies above the median size (NYSE median in the US, the largest 90% of value
abroad), since small stocks cannot be traded cheaply:

- cheap: top 30% book-to-market (Fama & French 1992), reset every June
- strong: top 30% return over months 12 to 2 (Jegadeesh & Titman 1993), reset monthly
- profitable: top 30% operating profitability (Novy-Marx 2013), every June
- slow to expand: lowest 30% asset growth (Titman, Wei & Xie 2004; Fama & French 2015), every June

Two forms:

- **pick**: a quarter of the money in each group. No shorting, no borrowing. Costs 0.2% a year for each June group and 0.6% for the strong one.
- **hedge**: half in the market, half in "good minus bad" (each group against its opposite 30%), the second part sized monthly to the market's volatility over the past 36 months, at most 3 times.
  Costs a year on each unit: 0.9% for each June trait and 2.5% for the strong one, including 0.5% for borrowing the shorts.

Each is run in the US and as **world**, the plain average of the US, Europe, Japan and Asia Pacific. Data: Ken French's portfolios from CRSP and Bloomberg, in dollars, with delisted
companies, to 2026-10. They are research portfolios, value-weighted; the costs are estimates.

What is known already: the traits are famous, and US data to about 2013 was used to find them. Single ones were scored after publication in PLAN4.md; none beat QQQ there. That history
counts as 28 tries; with these four, 32.

**A form is accepted only if all five hold**, Sharpe ratios after the T-bill return:

1. from 1999-04, when QQQ starts, to 2026-10 it is above QQQ, p below 0.05/32 (10,000 draws of 12-month blocks);
2. it is above QQQ in both 1999-2012 and 2013-2026;
3. it is above QQQ from 2016 on, when all four traits had been published;
4. point 2 holds at twice the costs;
5. the same rule in Europe, Japan and Asia Pacific, where it was not found, beats the local market in all three, average gap with p below 0.05/32.

If 1 to 5 do not all hold, the ones that fail are reported and it is not called proven.
