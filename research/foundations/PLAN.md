# Foreign-market test: rules fixed before any strategy was run on foreign data

Written 2027-01-01. Seen so far: US results, and data checks of the foreign prices. Not seen: any strategy on them.

## Question

The library's settings were picked on US data from 2016 to 2026. Do the same rules, unchanged, beat holding the
index after cash in markets where nothing was tuned?

## Markets

Ten markets. A market starts where its opening price is real (the overnight move is not near zero) and its bars have a
true high and low. Scoring starts after 260 sessions of warm-up and ends on 2026-12-30.

| Market | Series | Data from | Dividend added a year |
|---|---|---|---|
| China | Shanghai Composite | 1999 | 2.0% |
| China growth | 159915.SZ | 2012 | in the price |
| Japan | Nikkei 225 | 2000 | 1.6% |
| Korea | KOSPI | 1997 | 1.7% |
| Taiwan | TAIEX | 1998 | 3.5% |
| Hong Kong | Hang Seng | 1992 | 3.2% |
| Germany | DAX | 2004 | in the index |
| UK | ISF.L | 2009 | in the price |
| India | Nifty 50 | 2011 | 1.3% |
| Australia | STW.AX | 2009 | in the price |

The dividend yields are round long-run estimates. Cash: local three-month rate (call rate for Japan and India, US bill for Hong
Kong, 1.5% for Taiwan). Yahoo's funds for Japan, India and Taiwan are not used: their split and dividend history is broken.

## Simulation

`daily_sim.py`: signal at the close, fill at the next open, a daily-reset 3x fund with the same fee and financing spread as
the 1999-2010 TQQQ, 5 bp a side, stops filled 5 bp below the stop price. On US data it gives the published Sharpe ratios
to within 0.08 (0.14 for family-regime-switch, which uses 20-day volatility in place of the VIX abroad).

The 3x funds are mostly hypothetical and China bans same-day sales of stock funds. This tests whether an effect exists, not whether
it can be traded there.

## Measure

For each rule and market, the Sharpe ratio after cash minus that of holding the index unlevered. The pooled score is the
plain average over the ten markets. Its p-value (one-sided) comes from 5,000 bootstrap draws of 63-day calendar blocks, drawn for
all markets together so that shared crises stay shared.

## Decision

Five library rules: ratio-froth, family-regime-switch, family-short-reversal, nasdaq-leveraged-trend,
vol-scaled-crash-stop, and the textbook pair "trend" (200-day) and "volatility target" (40%), which brings the family to seven tests.
p-values are Holm-adjusted over those seven.

- **Passes**: pooled score above zero, adjusted p below 0.05, better than the index in at least 7 of 10 markets, and still
  above zero at 10 bp a side with stops filled 20 bp worse.
- **Fails**: pooled score at or below zero, or better in 4 markets or fewer.
- **Undecided**: anything else.

Parts, tested the same way against the rule without them (Holm over three): the 4% stop on the trend rule, the froth switch on the
trend rule, the ATR stop on the volatility-sized rule.

Each market is run once with these settings. No setting is changed afterwards. Not tested: fomc-opex-window and
family-crypto-risk-appetite (US calendar, Bitcoin), family-rebalance-flow (needs the last 30 minutes), fast-trend-vol and relative-value-tqqq
(no excess over the textbook rules in the US).
