# Inversion test — bad-performing strategies

**Date:** 2026-11-28  
**Question:** if a strategy is below TQQQ, does flipping its buy/sell signal turn it into a winner?

## Two inversion definitions

1. **Signal complement (long-only).** When the original holds any QQQ/TQQQ risk, the inverse holds BIL. When the original is all cash/BIL, the inverse holds **TQQQ**. This is the only version compatible with the long-only harness.
2. **Published-curve short.** Reverse the strategy’s daily return: `inverse_t = inverse_{t-1} × (1 − r_t)`. This is a paper short-P&L test; it ignores borrow, financing and shorting constraints.

Both were tested on the 30 strategies below the TQQQ full-window CAGR bar (37.54%).

## Opening-drive intraday

The published curve is reproduced with the TQQQ/BIL signal path. Inverting the signal means holding TQQQ when the opening-drive rule is flat, and BIL when it buys.

| Cost | Original CAGR | Original DD | Original Sharpe | Inverse CAGR | Inverse DD | Inverse Sharpe |
|---:|---:|---:|---:|---:|---:|---:|
| 1 bp | **40.97%** | 49.82% | **1.08** | −8.99% | 87.04% | 0.08 |
| 5 bp | **17.32%** | 51.94% | **0.61** | −24.25% | 95.61% | −0.27 |
| 10 bp | **−6.74%** | 75.46% | **0.02** | −39.79% | 99.60% | −0.71 |

The inverse is worse at every cost level on real minutes. It is published only as a test record because the original 1999 long-run curve was ruinous; it is not an improvement. The 1999 inverse is omitted because the original curve reaches zero.

## All 30 below-TQQQ strategies

### Signal complement (long-only)

Five inverses improved on their original; only one cleared TQQQ:

| Strategy | Original CAGR | Inverse CAGR | Inverse DD | Verdict |
|---|---:|---:|---:|---|
| `risk-parity-hrp` | 6.49% | **37.92%** | 69.87% | above TQQQ CAGR, not risk-adjusted |
| `letf-rebalance-flow` | 7.80% | 28.50% | 85.01% | below TQQQ |
| `intraday-mean-reversion` | 12.41% | 24.11% | 81.75% | below TQQQ |
| `family-sector-dispersion` | 16.76% | 19.85% | 73.14% | below TQQQ |
| `overnight-crash-filter` | 11.34% | 19.10% | 74.51% | below TQQQ |

The other 25 were worse. The anti-trend inversions were catastrophic:

- `nasdaq-3x-simple`: +35.29% → **−30.03%**
- `nasdaq-leveraged-trend`: +35.78% → **−34.47%**

`risk-parity-hrp` is the only inverse above the TQQQ CAGR bar, but its 69.9% max drawdown and 0.91 Sharpe make it a worse strategy than the original on a risk-adjusted basis.

### Published-curve short

Shorting the daily P&L of every one of the 30 below-TQQQ strategies produced a **negative CAGR**. The best short was still negative:

- `risk-parity-hrp`: −7.00%
- `dual-speed-regime`: −8.83%
- `overnight-crash-filter`: −12.09%
- all others: worse

There were **zero** curve-short inversions above TQQQ.

## 1999 long-run negatives

The 1999-start long-run data has six strategies with negative CAGR. Inverting their **signals** on the same long-run data gives:

| Strategy | 1999 start | Original CAGR | Inverse CAGR | Inverse max DD | Inverse Sharpe | Grade | Verdict |
|---|---:|---:|---:|---:|---:|---|---|
| `family-ml-microstructure` | 1999-03-10 | −2.07% | 7.92% | 62.23% | 0.43 | close | below TQQQ |
| `family-volume-skew` | 1999-03-10 | −5.45% | 1.70% | 98.77% | 0.29 | unreliable | below TQQQ |
| `family-financials-rotation` | 1999-03-10 | −9.11% | 13.11% | 83.24% | 0.51 | close | below TQQQ |
| `family-session-timing` | 2000-03-10 | −26.18% | 15.89% | 98.04% | 0.60 | unreliable | below TQQQ |
| `dual-speed-regime` | 1999-03-10 | −26.68% | 28.56% | 97.37% | 0.76 | unreliable | below TQQQ |
| `family-intraday-microstructure-day` | 1999-03-10 | −100.00% | **240.12%** | 87.04% | 2.85 | unreliable | **artifact** |

Only `family-intraday-microstructure-day` looks like a winner — and it is not credible:

- Before 2016 its minutes are **reconstructed from daily OHLC**, not real intraday data.
- Its long-run grade is **unreliable** (0.30 daily-return correlation with the published curve).
- The original long-run curve reaches **zero**, so the inverse is mathematically explosive.
- The same inverse on **real 2016-2026 minutes** returns **−8.99% CAGR / 87.04% max DD / 0.08 Sharpe**.

The other five inverses are all below the TQQQ bar; the best is `dual-speed-regime` at 28.56% with a 97.4% drawdown.

**No 1999 negative-return strategy becomes a credible winner when inverted.**

## Conclusion

The below-TQQQ strategies are not anti-predictive. They are mostly positive-return strategies with too little return, too much drawdown, or both. Flipping them:

- does not create a credible TQQQ beater,
- usually increases drawdown,
- and in the trend-following cases turns a positive strategy into a large loser.

**Recommendation:** the two remaining 1999 inverses are published as clearly labelled **inverse-test** records — `Inverse 60-minute trend` and `Inverse opening-drive` (2016-2026 inverse only; its 1999 inverse is omitted because the original curve reaches zero). `Session-timing TQQQ` was inverted again after the test and restored to the original. They are research tests, not recommendations. The other inversions are not published.

A true short-side test would need borrow/financing and is a separate research question.

## Raw results

- `research/archive/inverse/bad_inverse.json` — long-only complement, full window.
- `research/archive/inverse/bad_inverse_dev_guarded.json` — dev-only for `family-sector-rotation` and `family-breadth`.
- `research/archive/inverse/bad_both.json` — original and complement from the same code path.
- `research/archive/inverse/opening_drive_correct.json` — Opening-drive 1/5/10 bp.
- `research/archive/inverse/negative_1999.json` — the six 1999-start negatives (curve-level short check).
- `research/archive/inverse/negative_1999_signal.json` — the six 1999-start negatives (signal-level inversion).
