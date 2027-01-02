# More validation: fixed before the run

Written 2027-01-02. No new strategy is added. Three checks on what is already here.

## A. How overfit is the library? (overfit.py)

Probability of backtest overfitting (Bailey, Borwein, Lopez de Prado & Zhu, The Probability of Backtest Overfitting, Journal of Computational Finance 2017).
The 46 published curves, 2016-01 to 2026-10, are cut into 16 equal blocks. For each of the 12,870 ways to take eight of them, the best Sharpe ratio on those eight is
looked up on the other eight. Reported: how often the winner lands in the lower half, and how often it does worse than QQQ there. The settings were tuned on
all the blocks, so the true figure is worse than the one printed.

## B. The nearest miss on markets it has not seen (trend_abroad.py)

The 200-day rule (index while it closes above its 200-day average, else cash, traded at the next close, unlevered, 5 bp) missed the "stable" bar by a hair. It is now run on
24 foreign indexes, each from 1993 or its first usable year. Its 3x version was already seen on ten of them and did slightly worse than the index. Brock, Lakonishok &
LeBaron used US data to 1986, so older US history is not a fair test and is not used.

- **Beats holding:** higher Sharpe ratio after cash in at least 16 of 24, average gap above zero with p below 0.05/25 (24 rules tried before, and this).
- **Stable:** in at least 16 of 24, a Sharpe ratio of at least 0.3, above zero in 90% of five-year windows, and a worst drawdown at most half the index's. The levels are lower than in PLAN4
  because single foreign markets had lower Sharpe ratios than the Nasdaq.

## C. A test on days that do not exist yet (forward.py)

Seven rules are frozen today: the six under observation and the 200-day rule on QQQ. Scoring starts with the first session of 2027.

- Measure: each day's return after cash divided by the rule's volatility before 2027, minus the same for QQQ. Its average is the daily Sharpe gap.
- It may be looked at every day. A usual p-value would then give a false pass sooner or later, so a running test that allows constant looking is used (Robbins' normal mixture).
  **Pass** when its evidence reaches 140 (20 for a 5% error rate, times seven rules). **Drop** when the evidence that the rule is worse than QQQ reaches 20.
- Before use it is checked by simulation on reshuffled past returns with the gap set to zero: at most 5% of the seven-rule families may contain a false pass within ten years.
  The same simulation gives the time a real gap of 0.3, 0.5 or 0.8 needs to show.
- A frozen rule whose code changes starts again from zero.

**Changed on 2027-01-02, before any session of 2027 was scored:** the first calibration gave no false passes but hardly ever found even a gap of 0.8 within ten years, because one
sensitivity setting was used for all rules. Each rule now gets its own, from the variance of its gap before 2027, so that the test is sharpest after about five years. Thresholds are unchanged.
