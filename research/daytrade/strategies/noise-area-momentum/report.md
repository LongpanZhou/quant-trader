# Noise-area momentum (QQQ)

**Development data only, 2016-2023.** The rule makes a little money at 2 bp per side and loses at 5 bp. The evidence is too weak to call it an edge after costs. Source of all results: `result_dev.json`.

## Hypothesis
A move from the open that is larger than usual for that time of day shows a real imbalance between buyers and sellers, and tends to continue. Smaller moves are noise. Source: [Zarattini, Aziz & Barbon (2024), "Beat the Market"](https://ssrn.com/abstract=4824172), who tested SPY.

## Rule
1. Noise at each minute is the mean absolute move from the open to that minute over the previous 14 sessions.
2. Upper band = max(open, previous close) x (1 + noise). Lower band = min(open, previous close) x (1 - noise).
3. Check every half hour from 10:00 to 15:30. Go long QQQ above both the upper band and VWAP, short below both the lower band and VWAP.
4. At the same checks, leave a long below max(upper band, VWAP) and a short above min(lower band, VWAP). Re-entry is allowed.
5. Fill at the next minute's open with 100% of equity. Flat at the close.

We changed two things from the paper: QQQ replaces SPY, and position size is fixed, without its volatility targeting of up to 4x.

## Results
| Cost per side | CAGR | Sharpe | Max drawdown | Average net per trade |
|---|---|---|---|---|
| 0 bp | 12.9% | 1.47 | 11.8% | 5.79 bp |
| 2 bp | 3.6% | 0.45 | 15.4% | 1.79 bp |
| 5 bp | -9.0% | -1.04 | 54.4% | -4.21 bp |

There were 1,721 trades on 1,182 of 2,012 days, held 116 minutes on average. The average trade earns 5.79 bp before costs, so it breaks even at 2.89 bp per side.

The panel was rebuilt after an audit. The results at each cost did not change for this strategy. The placebo now uses 20 draws, and the deflated Sharpe now counts every variant in the programme.

## Why it works, as far as it does
- **The direction carries information before costs.** The rule earns 5.79 bp gross per trade. Random sides at the same times average -0.04 bp over 20 draws, with a standard deviation of 1.39 bp, so the gap is well outside the spread.
- **It is a trend-day payoff.** The 591 trades held to the close average +48.35 bp net; the 1,130 stopped by the band or VWAP average -22.56 bp. Only 36% of trades win at 2 bp.
- **Longs and shorts both contribute** (2.18 and 1.34 bp net), and the correlation with QQQ is -0.04.

## Why we do not trust it
- **Costs take most of it.** CAGR drops from 12.9% at 0 bp to 3.6% at 2 bp.
- **A few days make the profit.** Without the best 10 days the total return is -2.8% instead of +32.1%. 2018 alone returned 25.9%; 2016, 2017 and 2019 lost money.
- **It is not statistically significant after costs.** The bootstrap p-value is 0.06. The deflated Sharpe probability is 0.12 against a bar of 0.95, allowing for all 74 variants tried in the programme.

## Variants
We looked at 8: the published rule, its 6 neighbours below, and the paper's simpler exit at the opposite band.

| Parameter | Value | CAGR | Sharpe | Trades |
|---|---|---|---|---|
| lookback | 7 | 4.4% | 0.54 | 1,804 |
| lookback | 14 (chosen) | 3.6% | 0.45 | 1,721 |
| lookback | 28 | 3.7% | 0.47 | 1,645 |
| band | 0.75 | 2.7% | 0.32 | 2,125 |
| band | 1.0 (chosen) | 3.6% | 0.45 | 1,721 |
| band | 1.5 | 1.9% | 0.32 | 1,101 |
| every | 15 | -0.9% | -0.05 | 2,473 |
| every | 30 (chosen) | 3.6% | 0.45 | 1,721 |
| every | 60 | 5.1% | 0.68 | 1,249 |

Every lookback and band width tested stays positive at 2 bp. Turnover matters more: 15-minute checks lose money and hourly checks do better. Before the data fix, the opposite-band exit also beat the chosen rule at 2 bp but lost at 5 bp; it was not rerun. We kept the published settings instead of switching to the best result seen here.

## Limits
One instrument and one 8-year sample. QQQ's real spread is usually below 2 bp, so the headline cost may be harsh for this ETF, but a full-equity order at a fixed clock time can slip. Checks happen only every 30 minutes, so a sharp reversal between checks is taken in full. The simulator fills an order in a minute without a trade at the previous close, which would be unrealistic in a halt; the audit, run before the data fix, found no such fill in this strategy.
