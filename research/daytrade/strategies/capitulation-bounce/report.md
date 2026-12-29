# Capitulation bounce

**Development data only (2016-2023). Result: loses a little, before and after costs, on few events.**

## Hypothesis
Forced sellers push a falling stock below fair value. When their volume climaxes and the price stops falling, part of the drop comes back. Zawadowski, Andor & Kertesz (2004) found intraday reversals after extreme moves in liquid NYSE and Nasdaq stocks. Nagel (2012) finds that reversal pays more when markets are stressed.

## Rule
- Sell-off: the price is at least 2 ATR (14-day) below its high of the last 60 minutes, and volume over those minutes is at least 3x its 14-day average for that time of day.
- Entry: within 60 minutes, the first 1-minute close above the high of the previous 5 minutes. Buy at the next open, 10% of equity, one trade per stock per day.
- Stop at the low of the last two hours, or since the open if that is shorter. Time exit after 120 minutes.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | -0.23% | -0.13 | 7.0% | -2.63 bp |
| 2 bp | -0.56% | -0.33 | 8.9% | -6.63 bp |
| 5 bp | -1.06% | -0.63 | 11.7% | -12.63 bp |

Returns are small partly because the strategy is rarely invested. Breakeven cost is -1.31 bp per side, so no positive cost level breaks even. Holding QQQ returned 17.97% a year over the same period.

## Event count and March 2020
There were 662 trades on 437 of 2,012 days. **Only 1 trade falls in March 2020**, and it lost about 0.08% of equity, so nothing rests on the crash. Thresholds relative to the last 14 days probably explain this: ATR and normal volume had already jumped, so few moves still counted as extreme. February 2020 had 16 trades, which together made about 1.1% of equity. (The monthly figures come from a separate count, not result.json.) What this rule catches is mostly single-stock sell-offs in the first two hours, not market panics.

## What was tried
Six variants, all negative at 2 bp. The 2 ATR threshold was set from event counts, before looking at any profit.
- Drop 1.5 ATR: Sharpe -0.30 on 1,428 trades. Drop 3 ATR: Sharpe -0.45 on 160 trades.
- Hold 60 minutes: Sharpe -0.44. Hold 240 minutes: Sharpe -0.48.
- No volume filter: Sharpe -0.05 on 899 trades, average gross 3.11 bp. This comes from our tuning runs and is not in result.json.

## Why it fails
- **Bigger drops did not bounce more.** Net profit per trade falls from -4.08 bp at 1.5 ATR to -6.63 bp at 2 ATR and -17.86 bp at 3 ATR, the opposite of the hypothesis.
- **Extreme volume did not help.** The rule did better without the volume test. Heavy volume may mark real news more often than exhausted sellers, but the difference is small for this sample.
- **It is no better than chance.** Buying a random stock at the same moments averages a Sharpe of -0.28, against -0.33 for the rule.
- **The lows often break.** 217 of 662 trades were stopped out, at an average of -123 bp. The other exits made about 50 bp each.

## Limits
- The sample is small and noisy: 2022-2023 was positive (Sharpe 0.63, 99 trades) and 2020-2021 clearly negative (Sharpe -1.43, 122 trades). The data cannot rule out a modest effect in either direction.
- Real spreads widen sharply in a sell-off, so a flat 2 bp is probably too kind here.
- Trading halts are not modelled. About 18% of member-days in 2016-2023 cannot be traded: 15% have no usable prices (mostly companies later acquired or delisted) and 3% fail the liquidity test.
