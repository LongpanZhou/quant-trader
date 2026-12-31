# Capitulation bounce

**Development data only (2016-2023). Result: loses money before and after costs, on few events.** Numbers come from `result_dev.json` unless marked otherwise.

## Hypothesis
Forced sellers push a falling stock below fair value. When their volume climaxes and the price stops falling, part of the drop comes back. Zawadowski, Andor & Kertesz (2004) found intraday reversals after extreme moves in liquid NYSE and Nasdaq stocks. Nagel (2012) finds that reversal pays more when markets are stressed.

## Rule
- Sell-off: the price is at least 2 ATR (14-day) below its high of the last 60 minutes, and volume over those minutes is at least 3x its 14-day average for that time of day.
- Entry: within 60 minutes, the first 1-minute close above the high of the previous 5 minutes. Buy at the next open, 10% of equity, one trade per stock per day. No entry in the last 30 minutes of the session.
- Stop at the low of the last two hours, or since the open if that is shorter. Time exit after 120 minutes.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | -0.62% | -0.36 | 10.2% | -7.14 bp |
| 2 bp | -0.95% | -0.56 | 12.1% | -11.13 bp |
| 5 bp | -1.45% | -0.85 | 14.9% | -17.13 bp |

Returns are small partly because the strategy is rarely invested. Breakeven cost is -3.57 bp per side, so no positive cost level breaks even. Holding QQQ returned 17.97% a year over the same period. The deflated Sharpe probability, which allows for all 74 variants of the programme, is 0.00.

## What changed since the first version
- **Code fix.** The rule always said to buy the first turn after the sell-off. The first version of the code ignored a turn while the sell-off condition still held, so it often bought later. An independent audit found this, and the code now follows the rule. **The fix made the result worse:** on the same data, before the data fix, Sharpe at 2 bp went from -0.33 to -0.59. We kept the written rule and count the first version as a seventh variant.
- **Data fix.** The price panel was then rebuilt with split-adjusted volume, blank minutes before a stock's first trade, repaired split errors and bad prints, and two recovered stocks (WBD and WDC).

The conclusion did not change.

## Event count and March 2020
There were 676 trades on 445 of 2,012 days. **Only 1 trade falls in March 2020**, and it lost about 0.08% of equity, so nothing rests on the crash. Thresholds relative to the last 14 days probably explain this: ATR and normal volume had already jumped, so few moves still counted as extreme. February 2020 had 17 trades, which together made about 0.75% of equity. About 82% of entries come in the first two hours. (The monthly figures and the 82% come from a recount on the corrected panel, not from `result_dev.json`.)

## What was tried
Seven variants, including the first version of the code. The 2 ATR threshold was set from event counts, before looking at any profit.
- Drop 1.5 ATR: Sharpe -0.35 on 1,462 trades. Drop 3 ATR: Sharpe -0.56 on 162 trades.
- Hold 60 minutes: Sharpe -0.55. Hold 240 minutes: Sharpe -0.65.
- No volume filter: Sharpe -0.27, from the audit's run of the corrected code before the data fix.

## Why it fails
- **Bigger drops did not bounce more.** Net profit per trade falls from -4.95 bp at 1.5 ATR to -11.13 bp at 2 ATR and -23.19 bp at 3 ATR, the opposite of the hypothesis.
- **It shows no edge over chance.** Before costs the rule makes -7.14 bp per trade. Buying a random stock at the same moments averages -1.00 bp (spread between draws 3.03 bp), so the rule did worse, by about two spreads. Random sides average -8.12 bp (spread 6.61 bp), so the rule is within that spread.
- **Extreme volume did not help.** Before the data fix, the rule lost less without the volume test. The difference is small for this sample.
- **The lows often break.** 272 of 676 trades were stopped out, at an average of -120 bp. Timed exits averaged 64 bp and exits at the close 47 bp.

## Limits
- The sample is small and noisy. At zero cost the t-statistic is -1.01, so the loss before costs could be chance too. 2022-2023 was positive (Sharpe 1.04, 99 trades) and 2020-2021 clearly negative (Sharpe -1.93, 125 trades).
- Real spreads widen sharply in a sell-off, so a flat 2 bp is probably too kind here.
- Trading halts are not modelled.
- 17.7% of member-days in 2016-2023 cannot be traded: 14.3% have no usable prices (mostly companies later acquired or delisted) and 3.4% have prices but fail the trading-activity test. These shares come from the panel and membership list.
