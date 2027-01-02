# First versions of three strategies, replaced because their basis did not hold

Replaced on 2027-01-01 by rules that follow the papers (`research/strategies/<slug>/`). A rule was replaced only if both were true: the cited research does not make the claim
the rule is built on, and the rule fails the test its own authors wrote down before running it, recomputed on
the development years 2016-01-04 to 2023-12-29. Returns play no part. The code, reports and last curve of each first version are here.

| Strategy | What the rule needs | What its sources say | Its own test, recomputed |
|---|---|---|---|
| `overnight-crash-filter` | The sign of yesterday's session predicts the next night and day | The "day destroys the night" paper uses averages with a half-life of about 7 years, not one day | TQQQ's night after up days 13.7 bp, after down days 10.6 bp (t 0.28, needed 1.5). QQQ's day after a negative gap 1.7 bp, after a positive one 3.0 bp (t -0.27). Its report says: if both fail, the idea is retired |
| `intraday-momentum` | A strong first hour and strong nights this week predict next week | Lou, Polk and Skouras study single stocks; Gao et al. predict the last half hour of the same day | QQQ's next five sessions: 14.3 bp in the 3x state, 40.7 bp in the 1x state. A strong first hour gives 6.5 bp, a weak one 71.8 bp (t -2.23), the opposite of the rule |
| `letf-rebalance-flow` | When QQQ lags SPY on a day, the gap reverses over three sessions | Barbon et al. and Shum et al. study pressure in the last part of the day; neither tests a three-day QQQ-SPY reversal | Slope of the next three sessions on the signal: t -1.41 (needed 2). 14% of random entries do as well; holding one or two sessions gives no edge |

`time-of-day` also fails its own test (t 1.30, needed 1.5; 28.3% a year against 34.1% for holding every night),
but published work on overnight reversal of closing pressure supports its idea, so it stays until the library is
screened as a whole.
