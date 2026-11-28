# Provenance — Trend/VIX regime switch

**No external paper is linked.** This overlay was constructed manually inside
this project from two existing strategies. No external replication is implied.

| Rule / component | Source | Role | Evidence |
|---|---|---|---|
| Calm sleeve: buy TQQQ after a close in the bottom tenth of the QQQ intraday range, hold five sessions | `family-close-location` | internal component | Full 2016-2026: 66.23% CAGR with a 62.76% max drawdown. It is used only when the regime is calm. |
| Stress sleeve: 165-day QQQ trend plus a volatility throttle | `ratio-froth` | internal component | Full 2016-2026: 62.21% CAGR / 36.65% max drawdown / 1.43 Sharpe at 1 bp. Holdout 2024-2026: 65.40% / 26.50% / 1.40. |
| Calm/stress switch: QQQ above its 150-session moving average and VIX ≤25 | own 3×3 grid | own test | Development CAGR grid (1 bp): 100/20 55.32%, 100/25 70.41%, 100/30 66.93%; 150/20 58.65%, **150/25 73.47%**, 150/30 71.04%; 200/20 57.18%, 200/25 70.41%, 200/30 68.03%. The 150/25 cell is the grid maximum, so selection bias is disclosed. |
| Costs and execution: next-open fills, 2% band, 1 bp headline | shared research harness | internal infrastructure | 5 bp: 59.19% vs ratio-froth 56.62%. 10 bp: 53.87% vs 50.67%. |
| Recent performance | own measurement | own test | 2024: 108.71% vs ratio-froth 89.73%. 2025: 20.49% vs 83.35%. 2026 YTD: 0.79% vs 29.83%. Trailing 1 year: 13.67% vs 37.35%. Trailing 6 months: −12.98% vs 23.42%. 2024-2026 holdout: 38.70% vs 65.40%. |

The full-window edge is concentrated in 2016-2024. The overlay is a research
record, not a current live edge.
