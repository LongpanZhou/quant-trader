# Noise-area momentum in TQQQ, volatility-sized

**Development data only, 2016-2023.** At 2 bp per side the rule beats holding QQQ on return, Sharpe and drawdown. At 5 bp it does not. Main results: `result_dev.json`. Numbers marked (*) come from separate stress runs with the same engine and are not in that file.

## Hypothesis
A QQQ move from the open that is unusually large for the time of day tends to continue. Round 1 found this edge at 5.79 bp per trade before costs, too small for QQQ at 2 bp per side. TQQQ moves three times as much per dollar traded, so the same edge pays a third of the cost. Sources: [Zarattini, Aziz & Barbon (2024)](https://ssrn.com/abstract=4824172) for the rule and volatility sizing; [Quantitativo (2025)](https://www.quantitativo.com/p/intraday-momentum-for-es-and-nq) for the 90-day lookback with a 3% target; [Zarattini & Aziz (2023)](https://concretumgroup.com/wp-content/uploads/2026/02/Can-Day-Trading-Really-Be-Profitable.pdf) for using TQQQ.

## Rule
1. Noise at each minute is QQQ's mean absolute move from the open to that minute over the previous 90 sessions.
2. Upper band = max(open, previous close) x (1 + noise). Lower band = min(open, previous close) x (1 - noise).
3. Every half hour from 10:00 to 15:30, buy TQQQ if QQQ is above the upper band and VWAP; short TQQQ if QQQ is below the lower band and VWAP.
4. At the same checks, leave a long when QQQ is below max(upper band, VWAP), a short when it is above min(lower band, VWAP). Re-entry is allowed.
5. QQQ exposure = 3% / the standard deviation of the last 14 daily QQQ returns, at most 4x equity. The TQQQ position is a third of that (at most 1.33x equity). Fill at the next open, flat at the close.

## Results

| | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| Rule, 0 bp | 36.2% | 1.72 | 16.6% |
| Rule, 2 bp | 27.1% | 1.35 | 24.2% |
| Rule, 5 bp | 14.6% | 0.81 | 34.5% |
| Hold QQQ | 18.0% | 0.84 | 35.6% |
| Rule at a fixed 1x QQQ exposure, 2 bp (*) | 11.0% | 1.24 | 17.5% |
| Rule at a fixed 1x QQQ exposure, 5 bp (*) | 6.8% | 0.79 | 17.8% |

At 1x the rule has a better Sharpe than QQQ but a lower return. **The higher return needs leverage:** average QQQ exposure is 2.7x while in a trade, and 24% of trades are at the 4x cap (*).

| Period, 2 bp | Rule CAGR | Rule Sharpe | QQQ CAGR (*) | QQQ Sharpe (*) |
|---|---|---|---|---|
| 2016-2019 | 17.4% | 0.95 | 18.1% | 1.07 |
| 2020-2021 | 31.7% | 1.46 | 36.1% | 1.22 |
| 2022-2023 | 43.9% | 2.05 | 1.3% | 0.18 |

**The win over QQQ comes from 2022-2023.** The rule did not beat QQQ's return in either earlier period. It lost money in 2016 (-11.9%) and 2019 (-3.0%), and made 107.6% in 2018.

## Why it works, as far as it does
- The direction carries information: 20.80 bp gross per TQQQ trade, against -1.18 bp for random sides (20 draws, standard deviation 4.64).
- It is a trend-day payoff. The 558 trades held to the close average +163.55 bp net; the 983 stopped by the band or VWAP average -66.50 bp. Only 39% of trades win.
- Longs (20.44 bp net) and shorts (12.85 bp) both contribute. Correlation with QQQ is -0.08.

## Attempts to break it
- **Cost is the weak point.** The signal is not better than in round 1; the instrument is cheaper per unit of exposure. The same trades in QQQ itself at 2 bp give 11.6% and Sharpe 0.67 (*). In TQQQ the return falls to 18.6% at 4 bp (*) and below QQQ at 5 bp. With a $25 share price, a one-cent spread alone costs 2 bp per side, before any slippage.
- **One bar later:** 26.7%, Sharpe 1.35. **Five bars later:** 23.3%, Sharpe 1.22 (*). It does not depend on a perfect fill time.
- **Without the best 10 days** the total return is 222% instead of 579%, or 15.8% a year (*), below QQQ with all its days. Without 2018: 18.5% a year, Sharpe 1.02 (*).
- **Significance.** Bootstrap p-value against zero is 0.0002. The deflated Sharpe probability was 0.93 with 86 trials, just under the 0.95 bar, and falls as round 2 adds trials. Against QQQ the evidence is weaker: a paired block bootstrap gives a 14% chance that the Sharpe is no better (*).

## Variants
We looked at 12. All trade TQQQ on the QQQ signal except the last. 2 bp per side.

| Variant | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| Lookback 14, fixed 1x | 9.1% | 1.05 | 13.2% |
| Lookback 14, 2% target (the paper's settings) | 15.1% | 1.04 | 27.5% |
| Same, band 1.5 | 9.7% | 0.82 | 17.8% |
| Same, hourly checks | 13.0% | 0.97 | 28.3% |
| Lookback 90, fixed 1x | 11.0% | 1.24 | 17.5% |
| Lookback 90, 2% target | 17.9% | 1.26 | 21.4% |
| **Lookback 90, 3% target (chosen)** | 27.1% | 1.35 | 24.2% |
| Chosen, lookback 60 | 24.3% | 1.22 | 28.9% |
| Chosen, lookback 120 | 26.1% | 1.34 | 19.9% |
| Chosen, band 0.75 | 26.9% | 1.23 | 28.9% |
| Chosen, band 1.5 | 15.2% | 0.99 | 16.0% |
| Chosen, traded in QQQ | 11.6% | 0.67 | 37.0% |

Three of the four neighbours beat QQQ on all three measures; band 1.5 misses on return. **The paper's own settings also miss on return.** The 3% target was run after the 2% target missed QQQ's return by a hair. It is a published setting and mostly adds risk rather than skill, but it was a choice made after seeing a result.

## Limits
- **The lookback was chosen in hindsight by others.** The paper's table and the Quantitativo post pick 90 days on samples that cover our development years and, in part, 2024. The 2024 holdout is therefore not fully clean for this parameter.
- The rule was picked from a published success and refined on data that round 1 had already used.
- Shorting TQQQ and holding 1.33x equity in it needs intraday margin that many brokers restrict for 3x funds.
- Checks are half an hour apart, so a reversal between them is taken in full at up to 4x exposure.
- QQQ returns exclude dividends, which slightly flatters the rule.
