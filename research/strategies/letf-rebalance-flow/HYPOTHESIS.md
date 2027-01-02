# Leveraged-fund rebalancing: fixed on 2027-01-01, before this rule's first run with costs

**Why it was replaced.** The first version bought TQQQ for three sessions after QQQ fell behind SPY. Its main source finds
pressure in the last 30 minutes that is gone by the next morning. The first version is in
`research/archive/replaced/letf-rebalance-flow/`.

**Rule.** Equation 6 and the HmL-Omega strategy (Table 6) of Barbon, Beckmeyer, Buraschi & Moerke, [Liquidity Provision to Leveraged ETFs and Equity Options Rebalancing Flows](https://wp.lancs.ac.uk/fofi2022/files/2022/08/FoFI-2022-027-Mathis-Moerke.pdf):
long the top tenth of the funds' required trading from 15:30 to the close, short the bottom tenth. The funds' daily assets are
ProShares' own published history.

**What differs, and it matters.** The paper ranks about 1,000 stocks against each other each day, with every US leveraged index fund and
each index's weights. Those data are sold, not free. This ranks QQQ's day against its own last 252 sessions, for the five
ProShares Nasdaq-100 funds. It is an application of the paper, not a copy of it.

**Does the paper reproduce?** Before costs, 15:30 to the close:

| | Long/short a year | Sharpe |
|---|---:|---:|
| Paper, single stocks, 2012 to 2019 | 5.78% | 2.51 (0.05 after costs) |
| Here, QQQ, 2016 to 2019 | 1.12% (t 0.88) | 0.45 |
| Here, 2020 to 2026-10 | 1.63% (t 0.94) | 0.36 |
| Here, 2024 to 2026-10 | -1.01% (t -0.74) | -0.45 |

Same sign as the paper to 2023, never significant, negative since 2024. Ivanov & Lenkey (2018) find the effect economically
small because fund flows offset it.

**One version, one run.** No other value will be tried. The result is published whichever way it comes out.
