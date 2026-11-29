# Inversion test - default 2016-10-07 to 2026-11-27 window

**Question:** on the site's default comparison window, does flipping a losing strategy into its
long-only signal complement create a credible TQQQ beater?

**Answer:** one does - the inverse of `risk-parity-hrp` - and only one. The other 26 below-TQQQ
inverses are below the TQQQ bar, and most are much worse than the original. The old 1999 and
2016-2026 inverse tables are retired; this is the current test.

## Method

- **Window:** 2016-10-07 to 2026-11-27, the first date every strategy has actual data. The last
  month uses the live long-run data; all minutes from 2016 are real.
- **Signal complement (long-only):** when the original holds any QQQ/TQQQ risk, the inverse holds
  BIL. When the original is all cash/BIL, the inverse holds TQQQ. For a three-column book,
  `risk = w_QQQ + w_TQQQ`, then `w_TQQQ = 1 - risk`, `w_BIL = risk`, `w_QQQ = 0`.
- **Execution:** the same next-open fills, 2% rebalance band and 1 bp cost as the library.
- **No shorting:** this is a long-only complement, not a short. Borrow, financing and shorting
  constraints are not modelled.
- **Opening-drive:** its 1999 long run is wiped out before 2016, so it uses its published
  2016-2026 curve and is not inverted.

## Benchmarks on the default window

| | CAGR | Max DD | Sharpe |
|---|---:|---:|---:|
| TQQQ buy & hold | **33.92%** | 81.66% | 0.78 |
| QQQ buy & hold | 19.09% | 35.12% | 0.88 |

## Results

| Measure | Count |
|---|---:|
| Strategies tested | 46 |
| Below TQQQ | 27 |
| Below QQQ | 11 |
| Inverses that improve on their original | 4 |
| Inverses above TQQQ | **1** |
| Inverses above QQQ | 2 |

### The one candidate

| Strategy | Original CAGR / DD / Sharpe | Inverse CAGR / DD / Sharpe |
|---|---:|---:|
| `risk-parity-hrp` (volatility-state risk parity) | 5.85% / 17.89% / 0.60 | **37.78% / 69.12% / 0.89** |

On this window the inverse beats TQQQ on all three: +37.78% vs +33.92% CAGR, 69.12% vs 81.66%
max drawdown, 0.89 vs 0.78 Sharpe. It is the only credible inverse candidate.

### Other inverses that improve

All of these improve on their original but remain below the TQQQ bar:

| Strategy | Original CAGR | Inverse CAGR | Inverse DD | Inverse Sharpe |
|---|---:|---:|---:|---:|
| `intraday-mean-reversion` | 13.90% | 19.30% | 79.33% | 0.60 |
| `letf-rebalance-flow` | 13.68% | 18.71% | 84.55% | 0.59 |
| `overnight-crash-filter` | 13.01% | 15.85% | 73.67% | 0.55 |

### Outperformers: inverting them destroys the edge

Nineteen strategies beat TQQQ. Their inverses are not candidates; flipping a winner removes the
edge. Examples:

| Strategy | Original CAGR | Inverse CAGR |
|---|---:|---:|
| `ratio-froth` | 65.14% | -12.79% |
| `family-regime-switch` | 64.18% | -15.02% |
| `vol-scaled-crash-stop` | 53.57% | -9.48% |
| `family-session-timing` | 49.03% | -18.45% |
| `fomc-opex-window` | 48.52% | -6.16% |

## What was retired

- The 1999-2026 inverse table and its six negative strategies.
- The old 2016-01-04 to 2026-10-23 inverse table.
- The old opening-drive 1/5/10 bp inverse table.

Those results are historical. The four original strategies remain published in the library; their
old inverse records are research artifacts, not current recommendations.

## Raw results

- `web/public/data/inverse/results.json` - the current default-window test.
- `data/longrun/inverse/hybrid/<slug>.json` - signal-complement curves (1999 start).
- `research/longrun/inverse_default.py` - builds the default-window results.
- `research/longrun/inverse_check.py` - runs the signal complement.
