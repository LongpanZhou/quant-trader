# Last half hour follows the day: fixed on 2027-01-01, before this rule's first run with costs

**Why it was replaced.** The first version forecast the next week from overnight and first-hour returns. Its sources are about
single stocks or the last half hour of the same day, and its own test came out with the opposite sign. The first version is in
`research/archive/replaced/intraday-momentum/`.

**Rule.** Equation 12 of Baltussen, Da, Lammers & Martens (2021), [Hedging demand and market intraday momentum](https://doi.org/10.1016/j.jfineco.2021.04.029):
if the return from the previous close to 15:30 is positive, long for the last 30 minutes; otherwise short.

**What differs.** QQQ instead of index futures; out at the 15:59 open because the engine has no closing auction; early closes
skipped; costs are charged. The paper reports its results before costs and says they may not survive them for many investors.

**Does the paper reproduce?** QQQ, before costs, 15:30 to the close:

| | Slope x 100 | Long/short a year | Sharpe |
|---|---:|---:|---:|
| Paper, 16 equity index futures, 1974 to 2020-05 | 4.18 (t 7.29) | 6.86% | 1.73 |
| Here, 2016 to 2020-05 | 5.50 (t 1.62) | 5.84% | 0.90 |
| Here, after the paper, 2020-05 to 2026-10 | 0.10 (t 0.13) | -0.22% | -0.04 |

It reproduces inside the paper's period and is gone after it. At 1 bp a side, a round trip every day costs about 5% a year,
so the run with costs is expected to lose money.

**One version, one run.** No other value will be tried. The result is published whichever way it comes out.
