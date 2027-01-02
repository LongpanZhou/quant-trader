# Leveraged-fund rebalancing: written before the first run, 2027-01-01

**Why it was replaced.** The first version bought TQQQ for three sessions after QQQ fell behind SPY. Its main source finds
pressure in the last 30 minutes that is gone by the next morning. The first version is in
`research/archive/replaced/letf-rebalance-flow/`.

**Rule.** Barbon, Beckmeyer, Buraschi & Moerke, [Liquidity Provision to Leveraged ETFs and Equity Options Rebalancing Flows](https://wp.lancs.ac.uk/fofi2022/files/2022/08/FoFI-2022-027-Mathis-Moerke.pdf):
Table 6 (long the top tenth of rebalancing demand from 15:30 to the close) and Table 4 (the effect reverses by 10:00 the next day).

**Own choices.** QQQ's day is ranked against its last 252 sessions (at least 60) instead of stocks against each other; fund
assets are taken as constant within that window; long only, with TQQQ; out at the 15:59 open; early closes skipped.

**Evidence against it.** The paper finds the effect shrinking over time and a Sharpe ratio of 0.05 after costs for this leg.
Ivanov & Lenkey (2018) find it economically small because fund flows offset it.

**Already known.** `intraday-seasonality` had found on 2016-2023 that buying a day down more than 1% at 15:30 and selling at the next
open earned about 1% a year. This is not a fresh look at this data.

**Test, 2016-2023.** QQQ's return in each leg, less the mean of the same time slot on all other days: pooled mean above zero, t of 2 or more.

**One version, one run.** No other value will be tried. The result is published whichever way it comes out.
