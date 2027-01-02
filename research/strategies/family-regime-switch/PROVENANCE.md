# Provenance — Trend/VIX regime switch

**No external paper is linked.** This overlay was constructed manually inside
this project from two existing strategies. No external replication is implied.

| Rule / component | Source | Role | Evidence |
|---|---|---|---|
| Calm sleeve: buy TQQQ after a close in the bottom tenth of the QQQ intraday range, hold five sessions | `family-close-location` | internal component | Full 2016-2026: 66.23% CAGR with a 62.76% max drawdown. It is used only when the regime is calm. |
| Stress sleeve: 165-day QQQ trend, QQQ instead of TQQQ when the TQQQ/QQQ ratio is stretched, and a 4% intraday stop | `ratio-froth` | internal component | Full 2016-2026: 62.21% CAGR / 36.65% max drawdown / 1.43 Sharpe at 1 bp. Holdout 2024-2026: 65.40% / 26.50% / 1.40. |
| Calm/stress switch: QQQ above its 150-session moving average and VIX ≤25 | own 3×3 grid | own test | Development CAGR grid (1 bp): 100/20 55.32%, 100/25 70.41%, 100/30 66.93%; 150/20 58.65%, **150/25 73.47%**, 150/30 71.04%; 200/20 57.18%, 200/25 70.41%, 200/30 68.03%. The 150/25 cell is the grid maximum, so selection bias is disclosed. |
| Costs and execution: next-open fills, 2% band, 1 bp headline | shared research harness | internal infrastructure | 5 bp: 59.19% vs ratio-froth 56.62%. 10 bp: 53.87% vs 50.67%. |
| Recent performance | own measurement | own test | 2024: 108.01% vs ratio-froth 86.47%. 2025: 20.27% vs 78.20%. 2026 to October 23: 5.36% vs 23.75%. Year to October 23, 2026: 19.82% vs 39.81%. Six months to October 23, 2026: −1.70% vs 12.99%. 2024-2026 holdout: 38.70% vs 65.40%. |

The full-window edge is concentrated in 2016-2024. The overlay is a research
record, not a current live edge.
