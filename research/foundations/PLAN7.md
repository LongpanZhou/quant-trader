# Three day-trading rules on funds and stocks they have never seen: fixed before the run

Written 2027-01-02. The goal set by the user: a buy-and-sell rule whose Sharpe ratio after costs beats holding, shown on history, and not by luck.

`relvol`, `noise` and `pair` beat holding QQQ, but were chosen on QQQ. Minute data before 2016 is not in the public source, so the test uses other
securities, 2017-01 to 2026-10, with every setting unchanged. Each rule holds the security overnight and moves between 0, 1 and 2 times during the session:

- `relvol`: from 9:45, if the first 15 minutes traded more than their 14-day average, 2 if they rose and 0 if they fell; otherwise 1.
- `noise`: 2 or 0 while the price is outside its usual range for the time of day (14 days) and on the right side of the day's average price, checked every half hour.
- `pair`: half of each.

Seen before: `noise` on SPY, IWM, DIA, SMH, XLE, GLD, TLT, EEM, where it lost money as a stand-alone rule in 2016-2023. Nothing else here has been run.

**Group A, stock funds.** SPY IWM DIA SMH XLE EEM (relvol only) and MDY IJR EFA EWJ EWZ FXI XLK XLF XLV XLI XLY XLP XLU XLB XBI KRE XRT VNQ VTI VGT SOXX IBB ITB.
**Group B, large companies listed on the NYSE**: JPM XOM JNJ GE WFC PG VZ PFE CVX KO HD MRK DIS BAC V MA IBM ORCL UNH CVS BA MMM MCD NKE C GS CAT WMT LLY ABT MS F GM SLB COP UPS AXP BRK.B.
(T and LOW are left out: their files are short.) A security whose minutes do not match Yahoo's daily returns on at least 97% of days is dropped, before any rule is run on it.

Costs for each side: one cent a share or 1 bp, whichever is more, plus SEC and FINRA fees on sales. Orders decided on a minute's close fill at the next minute's open.
Measure: Sharpe ratio after the T-bill return, rule minus holding the same security, averaged over the group. p-values from 5,000 draws of 20-day blocks, the same days for all securities.

**A rule works only if, in group A:**

1. the average gap is above zero with one-sided p below 0.05/28 (25 rules tried before, and these three);
2. the gap is positive in at least two thirds of the funds;
3. it is positive in both 2017-2021 and 2022-2026;
4. it is still positive at twice the costs.

It is called general if the same four hold in group B. Also printed: how much is left after removing what the rule earned on QQQ on the same days, because
funds move together and a lucky stretch on QQQ would show up in all of them; and the smallest gap the test could have found.

The code is first checked on QQQ, where it must give the known Sharpe ratios to within 0.05.
