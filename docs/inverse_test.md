# Inversion test — bad-performing strategies

**Date:** 2026-11-28  
**Question:** if a strategy is below TQQQ, does flipping its buy/sell signal turn it into a winner?

## Two inversion definitions

1. **Signal complement (long-only).** When the original holds any QQQ/TQQQ risk, the inverse holds BIL. When the original is all cash/BIL, the inverse holds TQQQ. This is the only version compatible with the long-only harness.
2. **Published-curve short.** Reverse the strategy’s daily return: `inverse_t = inverse_{t-1} × (1 − r_t)`. This is a paper short-P&L test; it ignores borrow, financing and shorting constraints.

Both were tested on the 30 strategies below the TQQQ full-window CAGR bar (37.54%).

## Opening-drive intraday

The published curve is reproduced with the TQQQ/BIL signal path. Inverting the signal means holding TQQQ when the opening-drive rule is flat, and BIL when it buys.

| Cost | Original CAGR | Original DD | Original Sharpe | Inverse CAGR | Inverse DD | Inverse Sharpe |
|---:|---:|---:|---:|---:|---:|---:|
| 1 bp | **40.97%** | 49.82% | **1.08** | −1.16% | 41.98% | 0.02 |
| 5 bp | **17.32%** | 51.94% | **0.61** | −17.74% | 88.02% | −1.04 |
| 10 bp | **−6.74%** | 75.46% | **0.02** | −34.61% | 98.99% | −2.34 |

The inverse is worse at every cost level. The original is a 1 bp-only strategy, but it is still the better side of the signal. **Do not replace it with the inverse.**

## All 30 below-TQQQ strategies

### Signal complement (long-only)

Only three inverses improved on their original, and none cleared TQQQ:

| Strategy | Original CAGR | Inverse CAGR | Inverse vs TQQQ |
|---|---:|---:|---:|
| `risk-parity-hrp` | 6.49% | **16.75%** | below |
| `intraday-mean-reversion` | 12.41% | **14.79%** | below |
| `letf-rebalance-flow` | 7.80% | **14.69%** | below |

The other 27 were worse. The anti-trend inversions were catastrophic:

- `nasdaq-3x-simple`: +35.29% → **−39.67%**
- `nasdaq-leveraged-trend`: +35.78% → **−44.18%**

### Published-curve short

Shorting the daily P&L of every one of the 30 below-TQQQ strategies produced a **negative CAGR**. The best short was still negative:

- `risk-parity-hrp`: −7.00%
- `dual-speed-regime`: −8.83%
- `overnight-crash-filter`: −12.09%
- all others: worse

There were **zero** inversions above TQQQ.

## Conclusion

The below-TQQQ strategies are not anti-predictive. They are mostly positive-return strategies with too little return, too much drawdown, or both. Flipping them:

- does not create a TQQQ beater,
- usually increases drawdown,
- and in the trend-following cases turns a positive strategy into a large loser.

**Recommendation:** keep the original strategies with their caveats; do not publish inverted versions. Opening-drive should stay, labelled as a 1 bp-only, cost-fragile strategy. A true short-side test would need borrow/financing and is a separate research question.

## Raw results

- `research/archive/inverse/bad_inverse.json` — long-only complement, full window.
- `research/archive/inverse/bad_inverse_dev_guarded.json` — dev-only for `family-sector-rotation` and `family-breadth`.
- `research/archive/inverse/bad_both.json` — original and complement from the same code path.
- `research/archive/inverse/opening_drive_correct.json` — Opening-drive 1/5/10 bp.
