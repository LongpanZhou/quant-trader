# Every published stock signal, each used only after it was published: fixed before the run

Written 2027-01-02. Goal set by the user: trade various stocks with a higher Sharpe ratio than holding QQQ.

PLAN8.md picked four famous traits, which is itself a choice made with hindsight. This test makes no choice. Data: Chen & Zimmermann (2022), Critical Finance Review 11(2), release 2026.10:
the 179 signals that sort stocks into fifths, value-weighted, CRSP stocks including those that later disappeared, to 2025-12.

**The rule.** A signal joins on 1 January of the year after its paper's publication year and stays for good. Every live signal gets the same money. Two forms:

- **long**: the best fifth of each signal. No shorting, no borrowing.
- **long-short**: the best fifth against the worst fifth, equal dollars, no market exposure by design.

**Costs.** Turnover is measured, not assumed: the share of names that are new in the best and in the worst fifth each month, from the signals themselves, without looking at returns.
Each dollar traded costs 25 bp before 2003 and 10 bp after; shorts cost 0.5% a year to borrow. Trades of different signals are not netted, which overstates the cost;
value-weighted portfolios still hold some small stocks, which understates it.

**Accepted only if all four hold**, against QQQ, Sharpe ratios after the T-bill return:

1. 1999-04 to 2025-12: higher, p below 0.05/34 (32 tries before, and these two; 10,000 draws of 12-month blocks);
2. higher in both 1999-2012 and 2013-2025;
3. higher from 2016 on;
4. points 2 and 3 hold at twice the costs.

The test can only detect a large gap, about 0.8, so a smaller real edge would be reported as not proven. One thing it cannot remove: the list of papers was put together afterwards, though
each signal starts only after its own publication. Results from the release's own summary files have not been opened.

Added before the run, after the turnover step showed what is missing: Price, Size and STreversal are not in the signals file. Price and Size get the median turnover, which is more than such slow signals
have; STreversal gets 80% new names a month, what a fresh random sort would give.
