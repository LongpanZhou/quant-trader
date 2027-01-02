# Buy the strong-night stocks at the close, sell them in the morning: fixed before the run

Written 2027-01-02. Goal set by the user: trade various stocks with a higher Sharpe ratio than holding QQQ, after costs, not by luck.

**Paper.** Lou, Polk & Skouras (2019), A tug of war: overnight versus intraday expected returns, Journal of Financial Economics 134(1). US stocks 1993-2013: those with the highest overnight return in one
month go on to earn more overnight in the next month, and less during the day. All data used here starts in 2016, after their sample. In this project the idea was only tried on QQQ itself, never across stocks.

**Measure, as in the paper.** Overnight = from the close to the average price, weighted by volume, of 9:30 to 10:00. Dividends of the stocks are not counted, which understates them; QQQ includes its own.

**Rule.** At each month end rank the stocks by their overnight return compounded over that month (at least 15 nights). For the next month, equal money in the top fifth (and, for the second form, the bottom fifth).

- **switch**: at night all the money is in the top fifth; from the morning to the close it is in QQQ. No borrowing and no shorting. About 20 stocks.
- **overlay**: QQQ is held all the time; at night 100 long in the top fifth and 100 short in the bottom fifth for every 100 of the account.

**Stocks.** Nasdaq-100 members on the ranking day, from the project's own minute panel, tradable that day. It covers 73% of members in 2016 and 99% in 2026; most missing names were bought or delisted later.

**Costs.** 2 bp a dollar for each stock trade, 0.5 bp for QQQ, the SEC fee (0.278 bp) on every sale, and 0.5% a year for shorts. Roughly 5 bp a day for the switch and 9 bp for the overlay.

**Accepted only if all five hold** (20-day blocks, 10,000 draws; 36 tries before and these two, so p must be below 0.05/38 = 0.0013; Sharpe ratios after the T-bill return):

1. 2016-02 to 2026-10: above QQQ, p below the bar;
2. above QQQ in both 2016-2020 and 2021-2026;
3. points 1 (sign) and 2 with 3 bp a dollar instead of 2;
4. the same effect in stocks that are not in the Nasdaq-100: S&P 500 members on the ranking day (public list of past members; delisted companies have no minute data), top fifth minus the average stock, per night, before
   costs: above zero with p below the bar;
5. and there it is larger than the switch's 5 bp a day in both periods, because otherwise it cannot be earned.

A day of a stock counts only if the minute close agrees with Yahoo's to within 1% on that day and the day before, so that splits and bad prints cannot create a night return.
