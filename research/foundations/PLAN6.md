# Does the 200-day rule really avoid large losses? Fixed before the run

Written 2027-01-02. History only. The rule: hold the index while it closes above its 200-day average, else T-bills, traded at the next close, no leverage.

Already seen: a smaller worst drawdown in 24 of 24 foreign indexes, and no dependable gain in Sharpe ratio. Not seen: whether that is skill. A rule that
sits in cash a third of the time loses less whatever its timing. So it is run on **shuffled markets** too: the real days put back together in random blocks of 20, which keeps
the returns, the volatility and its clusters but removes long swings. Skill means the rule cuts the worst drawdown by more in the real market than it does in shuffled ones.
"Cut" is the rule's worst drawdown minus the index's, in points of log wealth.

A first idea, moving the same in-and-out pattern by a random number of days ("placebo"), was dropped as a test before any real data was run: on purely random markets
it called luck skill 15% of the time instead of 5%. Its middle value is still a fair picture of "same time in the market, random timing" and is used in point 3 only.

Data not used so far: the US market daily from 1926-07 and 49 US industries daily (Ken French). The paper (Brock, Lakonishok & LeBaron 1992) used the Dow from 1897
to 1986, so the US market before 1987 is not independent of it; the industries and the years after are more so. Trades cost 10 bp.

**The claim holds only if all six do:**

1. US market 1927-2026: a larger cut than in 99.8% of 5,000 shuffled markets (0.05 over 25 tries).
2. US market: smaller than the index's in each of 1927-1959, 1960-1992 and 1993-2026.
3. Industries: smaller than the index's in at least 45 of 49, and smaller than the middle placebo's in at least 40.
4. Abroad: average cut over the 22 indexes with data from 1999-08 on larger than in 99.8% of 5,000 shuffles (the same days drawn for all markets, so shared crises stay shared).
5. Price of it: growth a year at most 2 points below the index on the US market, and on average abroad.
6. Not a lucky number: 1, 2 and 5 on the US market also hold at 100, 150, 250 and 300 days, with 95% of shuffled markets enough in 1.

Also printed: Sharpe ratios, time in the market, trades a year, and the years with the largest gain and cost.
