# QQQ plus a slow long-short stock book: fixed before the run

Written 2027-01-02. Goal set by the user: trade various stocks with a higher Sharpe ratio than holding QQQ, after costs, not by luck.

**Where the idea comes from, stated openly.** In PLAN9.md the long-short book of all published signals failed on its own, but its correlation with QQQ was -0.60. Looked at after that run, QQQ plus one unit
of the book had a Sharpe ratio of 0.55 against 0.46 (1999-2025) and 1.09 against 1.06 (2013-2025), and at twice the costs it lost its lead after 2013. So the US history has suggested the idea and cannot confirm it
alone. The confirmation has to come from 22 other countries, whose files have not been downloaded (only Germany's column names were looked at).

**The rule.** Hold 100% in the market fund. On top, for every 100 of the account, buy 100 of good stocks and short 100 of bad ones, equal money in each signal. No sizing, no timing. Two conditions decide which signals:

- published: a signal joins on 1 January of the year after its paper;
- slow: Novy-Marx & Velikov (2016), Review of Financial Studies 29(1), call a strategy low-turnover if each side turns over less than once a year, and find that trading costs take most of the profit of fast ones.

It needs a margin account that allows 200% long and 100% short. Interest earned on the short proceeds is taken as zero beyond the borrowing fee below.

**US, against QQQ.** Signals: Chen & Zimmermann, value-weighted fifths, as in PLAN9.md. Slow = on average at most 1/12 new names a month over the two sides, from `turnover.json`, measured without returns.
Costs as in PLAN9.md: 25 bp a dollar traded before 2003, 10 bp after, measured turnover, 0.5% a year for the shorts. 1999-04 to 2025-12.

**Abroad, against each country's own market.** Jensen, Kelly & Pedersen (2023), Journal of Finance 78(5), release of August 2026, capped value weights, thirds, dollars, including delisted companies. Countries: the 22
developed markets other than the US (Australia, Austria, Belgium, Canada, Denmark, Finland, France, Germany, Hong Kong, Ireland, Israel, Italy, Japan, Netherlands, New Zealand, Norway, Portugal, Singapore, Spain, Sweden,
Switzerland, United Kingdom). Slow = built from yearly accounts: groups investment, value, profitability and intangibles in the authors' list, without daily-window, past-return, seasonal and quarterly signals,
and without those that have no paper. Turnover cannot be measured, so the highest allowed is charged (1/12 of each side a month) at 40 bp a dollar before 2003 and 20 bp after, plus 1% a year for the shorts:
1.8% a year after 2003. A month counts for a country if at least 10 signals are live. 1999-04 to 2025-12.

**Accepted only if all eight hold.** Sharpe ratios after the T-bill return; 10,000 draws of 12-month blocks; 34 tries before and these two, so the bar for p is 0.05/36 = 0.0014.

1. US: above QQQ, p below the bar;
2. US: above QQQ in 1999-2012 and in 2013-2025;
3. US: above QQQ from 2016 on;
4. US: points 2 and 3 at twice the costs;
5. abroad: the average gap over the 22 countries is above zero, p below the bar;
6. abroad: above the local market in at least two thirds of the countries (15);
7. abroad: the average gap is above zero in both 1999-2012 and 2013-2025;
8. abroad: the average gap is above zero at twice the costs.

Not fully new: single traits in Europe, Japan and Asia Pacific were seen in PLAN8.md, and it is known from the literature that these signals work abroad before costs.
Format check, on US files only: the signs of the downloaded factors are compared with Ken French's.
