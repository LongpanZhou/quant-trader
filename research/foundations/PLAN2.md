# Published rules, tested only after publication: fixed before the run

Written 2027-01-01, after every library rule missed the foreign-market bar (foreign.json).

The US curves in the library are flattered because their settings were picked on the same years. A rule that was printed with all
its settings cannot be: everything after its publication is new data. So this test takes four such rules, as printed, and scores only
the years after.

What was known beforehand: no result was computed here, but it is common knowledge that gold and bonds did well after 2000, that both bonds
and stocks fell in 2022, and that the Nasdaq peaked in 2000. The choice of rules is not blind.

| Rule | Source | Scored from |
|---|---|---|
| Permanent portfolio: a quarter each in US stocks, long Treasuries, gold and T-bills, reset once a year | Browne (1999), Fail-Safe Investing | 2000-09 (first daily gold price) |
| GTAA: a fifth each in US stocks, foreign stocks, 10-year Treasuries, commodities, property; each one in cash while its month-end price is below its 10-month average | Faber (2007), Journal of Wealth Management 9(4) | 2007-06 |
| Risk parity: global stocks, Treasuries, corporate bonds, commodities, weighted by the inverse of 36-month volatility up to the month before, reset monthly | Asness, Frazzini & Pedersen (2012), Financial Analysts Journal 68(1) | 2012-02 |
| Time-series momentum: long or short each market by the sign of its 12-month return after cash, each sized to 40% volatility, equal parts, reset monthly | Moskowitz, Ooi & Pedersen (2012), Journal of Financial Economics 104(2) | 2012-06 |

Data: Yahoo total returns. VFINX, VGTSX, VFITX, VUSTX, VWESX, VGSIX, DBC, gold futures price less 0.40% a year until GLD starts, then GLD.
Time-series momentum uses nine funds (SPY, QQQ, EFA, EEM, IEF, TLT, GLD, DBC, UUP) in place of the paper's 58 futures. Trades
happen at the close of the day after the signal, 5 bp a side. Money borrowed costs the T-bill rate plus 0.80% a year; so does a short.
Scores end 2026-12-30.

**A rule is called reliable only if all five hold:**

1. Its return after cash is not explained by QQQ: the intercept on QQQ is positive, one-sided Newey-West p (20 daily lags) below 0.05 after Holm
   over the four rules.
2. Its Sharpe ratio is above QQQ's over the whole scored window.
3. The intercept is positive in both halves of the window.
4. Levered to QQQ's volatility, after borrowing costs, it returned at least as much as QQQ.
5. With each of the ten foreign stock indexes (currency-hedged) in place of US stocks, its Sharpe ratio is above that index's in at least
   7 of 10. Not possible for time-series momentum, which then needs 1 to 4 and is called "not checked abroad".

Reported whatever they show: each half's Sharpe ratio against QQQ, the worst drawdown, 20 bp costs, and the permanent portfolio at twice its
size built from real funds (a quarter each SSO, UBT, UGL, BIL) since 2010. Nothing is changed after the run.
