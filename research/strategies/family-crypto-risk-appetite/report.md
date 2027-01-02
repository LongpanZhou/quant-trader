# Crypto risk appetite — development report

> **Record replaced on 2027-01-01.** The first report used Bitcoin prices dated one day early, so the signal saw the
> next day's price: 53.66% CAGR on the development window and 46.50% over 2016-2026. Every number below was
> recomputed with the corrected dates. The rule and its parameters are unchanged.

**Verdict: dev pass, by a small margin.** The BTC 20/60-day risk-appetite switch earns **41.53%
CAGR / 61.21% max DD / 1.07 Sharpe** at 1 bp over 2016-2023. It beats the
published TQQQ CAGR bar (36.72%) at 1, 5 and 10 bp (41.53% / 40.17% / 38.49%) and
has all three subperiods positive. It is above 96 of 100 random shifts. 2022 is -57.7% and 2023 alone is
+275.6%.

The full window, 2016-01-04 to 2026-10-23, returns 39.89% a year with a 60.73% drawdown; 2024 onwards returns
38.02% a year, below TQQQ's 44.93%.

## Development metrics

| Cost | CAGR | Max DD | Sharpe | Sortino | Vol | Exposure | Fills | Turnover |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 bp | 41.53% | 61.21% | 1.07 | 1.53 | 40.2% | 100.0% | 193 | 844x |
| 5 bp | 40.17% | 62.01% | 1.04 | 1.50 | 40.2% | 100.0% | 193 | 804x |
| 10 bp | 38.49% | 62.98% | 1.01 | 1.45 | 40.2% | 100.0% | 193 | 756x |

There are **193 fills across 97 independent fill days**, a low-activity regime switch. Average weights are
**8.9% QQQ (warm-up only), 47.8% TQQQ, 43.2% BIL**. Costs of 10 bp instead of 1 bp take 3.05 pp.

## Subperiods and years

| Window | CAGR | Max DD | Sharpe |
|---|---:|---:|---:|
| 2016-2019 | 35.63% | 30.62% | 1.28 |
| 2020-2021 | 72.93% | 42.08% | 1.31 |
| 2022-2023 | 26.35% | 60.45% | 0.71 |

| Year | Return |
|---|---:|
| 2016 | +6.4% |
| 2017 | +82.3% |
| 2018 | +30.4% |
| 2019 | +33.4% |
| 2020 | +88.8% |
| 2021 | +58.1% |
| 2022 | -57.7% |
| 2023 | +275.6% |

Without 2023 the development CAGR is **23.06%** with a 0.72 Sharpe.

## Plateau (8 pre-registered cells)

| Windows | TQQQ z | BIL z | CAGR | Max DD | Sharpe | Fills | Turnover |
|---|---:|---:|---:|---:|---:|---:|---:|
| 20/60 | +0.00 | +0.00 | 41.53% | 61.2% | 1.07 | 193 | 844x |
| 20/60 | +0.00 | -0.25 | 40.33% | 62.6% | 1.04 | 357 | 1,739x |
| 20/60 | +0.25 | +0.00 | 44.39% | 48.5% | 1.21 | 407 | 1,864x |
| 20/60 | +0.25 | -0.25 | 43.40% | 52.8% | 1.18 | 439 | 2,180x |
| 20 only | +0.00 | +0.00 | 44.85% | 57.7% | 1.12 | 317 | 1,860x |
| 20 only | +0.25 | -0.25 | 45.29% | 52.0% | 1.20 | 505 | 2,832x |
| 60 only | +0.00 | +0.00 | 34.61% | 63.9% | 0.94 | 149 | 688x |
| 60 only | +0.25 | -0.25 | 31.30% | 64.8% | 0.91 | 275 | 985x |

The first row is the published rule; it ranks 5 of 8. The six 20/60 and 20-only cells span 40.33% to 45.29%, all
above the 1 bp bar. The two 60-only cells (34.61% and 31.30%) are below it, so the 20-day leg matters most.

## Placebo and static attribution

* **Circular-shift placebo (100 shifts):** median CAGR 17.0%, 95th percentile 40.7%; the real result is at the
  96th percentile by CAGR and the 92nd by Sharpe.
* **Static book at the average weights:** 24.52% CAGR / 53.6% DD / 0.82 Sharpe. The timing adds
  17.0 pp of CAGR.

## Correlation to the nine current winners

| Winner | Correlation |
|---|---:|
| ratio-froth | 0.546 |
| vol-scaled-crash-stop | 0.603 |
| relative-value-tqqq | 0.667 |
| fomc-opex-window | 0.540 |
| family-session-timing | 0.552 |
| family-short-reversal | 0.497 |
| family-rebalance-flow | 0.674 |
| family-intraday-microstructure-day | 0.407 |
| family-ml-microstructure | 0.605 |

Daily-return correlation with the other two families of the same batch is 0.59 (sector) and 0.51 (breadth).

A same-map **QQQ 20/60 momentum** control (binary TQQQ/BIL) earns 28.46% CAGR / 64.3% DD / 0.87 Sharpe and
correlates 0.556 with this strategy. The BTC signal adds 13.1 pp of CAGR over it.

## Kill criteria

| Criterion | Result | Pass? |
|---|---|---:|
| 1 bp CAGR > 36.72% | 41.53% | yes |
| 1 bp max DD < 82.29% | 61.21% | yes |
| 10 bp CAGR > 36.72% | 38.49% | yes |
| Placebo percentile >= 90% | 96% | yes |
| Max winner correlation <= 0.95 | 0.674 | yes |
| >= 100 fills / >= 30 events | 193 / 97 | yes |
| No negative subperiod | all positive | yes |
| Static blend not within 1 pp | 24.52% vs 41.53% | yes |
| Causality audit | 25/25 perturb, 25/25 mapping | yes |

The margin over the TQQQ bar is 4.8 pp at 1 bp and 1.8 pp at 10 bp. The causality audit did not catch
the early dates: it checks the code, and the error was in the price file.

## Caveats

* **2023 dependence.** 2023 is +275.6%; without it, CAGR is 23.06%.
* **2022 drawdown.** -57.7% in 2022, and a 61.2% worst drawdown.
* **Timestamp.** The one-session BTC lag is required because Yahoo BTC daily bars close after the US equity close.
* **2016 is a warm-up year.** The z-score needs about 180 sessions, so early 2016 is QQQ.
* **No crypto position.** BTC is a signal series only; the traded assets are QQQ, TQQQ and BIL.

## Reproduce

```bash
cd research/strategies/family-crypto-risk-appetite
python strategy.py        # rewrites result.json
```

`build_weights(ts, opens, closes)` returns `(n, 3)` minute weights and accepts
either the shared minute panel or a daily panel. The development guard rejects
panels extending past 2023-12-29 unless the caller supplies `end`.
