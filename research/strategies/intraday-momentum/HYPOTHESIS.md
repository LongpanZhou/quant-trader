# Last half hour follows the day: written before the first run, 2027-01-01

**Why it was replaced.** The first version forecast the next week from overnight and first-hour returns. Its sources
are about single stocks or the last half hour of the same day, and its own test came out with the opposite sign. The first version is in
`research/archive/replaced/intraday-momentum/`.

**Rule.** Baltussen, Da, Lammers & Martens (2021), [Hedging demand and market intraday momentum](https://doi.org/10.1016/j.jfineco.2021.04.029):
the return from the previous close to 15:30 predicts the last 30 minutes. They report it as stronger than the first half hour
used by Gao, Han, Li & Zhou (2018).

**Own choices.** Long only, with TQQQ; out at the 15:59 open because the engine has no closing auction; early closes skipped.

**Already known.** The day-trading study in `research/daytrade/` ran related last-half-hour rules on the same years and
they lost money. This is therefore not a fresh look at this data, and a weak result is expected.

**Test, 2016-2023.** QQQ's mean return from 15:30 to 15:59 is higher after an up day than after a down day, t of 2 or more.

**One version, one run.** No other value will be tried. The result is published whichever way it comes out.
