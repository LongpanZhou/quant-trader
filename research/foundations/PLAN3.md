# Half Nasdaq, half permanent portfolio: fixed before the run

Written 2027-01-01. The mix was noticed in data from 2000 to 2026 (Sharpe 0.47 against 0.36 for QQQ; from 2010, 0.90 against 0.83), so those
years prove nothing about it. The reason to expect it elsewhere: assets with their own source of return that do not move with stocks raise the
Sharpe ratio of a stock holding. It is scored here only where it has not been looked at.

**Rule:** half in the growth index, half in the permanent portfolio (a quarter each in stocks, long Treasuries, gold, T-bills), reset every
December. Abroad the local index fills both stock parts. The weights are round numbers and no other weight is scored for the verdict.

**Unseen data**

- US 1972-01 to 2000-08, monthly: Nasdaq Composite plus an assumed dividend (2.5% a year to 1986, 1% after), the CRSP market (Ken French), 20-year
  Treasuries repriced from daily yields to May 1986 and VUSTX after, gold. The gold series is a monthly average, which understates its swings, so its
  monthly moves are widened by 22%. Americans could not legally hold gold before 1975.
- Fourteen markets not used so far, 2000-09 to 2026: Canada, France, Switzerland, Netherlands, Spain, Italy, Belgium, Brazil, Mexico, Singapore,
  Malaysia, Indonesia, Austria, Israel. Price indexes get 3% a year in dividends (Brazil and Israel already include them). Treasuries and gold are
  the same there as in the US, so these markets test the stock side only.
- Seven markets before 2000-09, from when index and cash rate exist: Canada, UK, Japan, Hong Kong, Germany, France, Singapore.

Already seen: in 1987-2000 the permanent portfolio alone had a Sharpe of 0.38 against 0.89 for the Nasdaq 100. That makes the US test harder, not easier.

**The mix is called reliable only if all five hold** (Sharpe after cash, 5 bp on trades):

1. US 1972-2000: above the Nasdaq, one-sided p below 0.05 (10,000 draws of 12-month blocks).
2. Above it in both 1972-1986 and 1987-2000.
3. Above the local index in at least 10 of the 14 new markets, average gap with p below 0.05 (blocks drawn for all markets together).
4. Above it in at least 5 of the 7 markets before 2000.
5. Levered to the Nasdaq's volatility in 1972-2000, borrowing at T-bills plus 0.80%, it grew at least as fast.

Nothing is changed after the run.
