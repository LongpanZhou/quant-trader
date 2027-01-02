# Parent-session literature

Papers recovered from the parent research session and its child sessions, mapped to the
strategy they support. These are **not** claims that the paper tests the exact strategy:
each row states the component it supports and the limit of that support.

Roles:

- **inspired** — the paper supplied the mechanism or rule idea.
- **supports** — the paper supports a component or premise, not the exact rule.
- **caveat** — the paper is counter-evidence or a robustness warning.
- **validity** — the paper supports the validation protocol, not the signal.

Coverage: 24 strategies, 31 distinct papers.

## `family-energy-rotation`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Zarattini & Antonacci (2024), A Century of Profitable Industry Trends](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4857230) | supports | Industry trends can be harvested with trend filters and volatility targeting. | Supports energy/tech leadership as a return object; the XLE/XLK gate is an own test. |

## `family-financials-rotation`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Zarattini & Antonacci (2024), A Century of Profitable Industry Trends](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4857230) | supports | Industry trends can be harvested with trend filters and volatility targeting. | Supports financials/tech leadership as a return object; the XLF/XLK 60-day gate is an own test. |

## `family-homebuilder-rotation`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Zarattini & Antonacci (2024), A Century of Profitable Industry Trends](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4857230) | supports | Industry trends can be harvested with trend filters and volatility targeting. | Supports homebuilder leadership as a return object; the XHB/SPY gate is an own test. |

## `family-intraday-microstructure-day`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Zarattini & Aziz (2023), Can Day Trading Really Be Profitable?](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4416622) | inspired | Opening-range breakouts can be profitable after costs. | Supports the 09:35 entry idea, not the exact gap + first-five-minute rule or the 8% trailing stop. |
| [Zarattini, Aziz & Barbon (2024), Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4824172) | supports | Intraday momentum persists within the session. | Supports the 10:00 entry branch; the exact 0.5% threshold is an own test. |
| [Gao, Han, Li & Zhou (2018), Market Intraday Momentum](https://doi.org/10.1016/j.jfineco.2018.05.009) | supports | The first half-hour return predicts the last half-hour return. | Independent evidence for the opening-drive premise. |

## `family-ml-microstructure`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Bailey, Borwein, López de Prado & Zhu (2014), The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) | validity | Backtest overfitting is likely when many configurations are tried. | Motivates the pre-registered grid, placebo and holdout; it does not support the ridge signal itself. |
| [Arnott, Harvey & Markowitz (2019), A Backtesting Protocol in the Era of Machine Learning](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3275654) | validity | Machine-learning backtests need a protocol to avoid false discoveries. | Used for the walk-forward and holdout discipline, not as evidence that the model works. |
| [Hoerl & Kennard (1970), Ridge Regression: Biased Estimation for Nonorthogonal Problems](https://doi.org/10.1080/00401706.1970.10488634) | method | Formula: b = (X'X + lambda I)^-1 X'y, with lambda = 30 | The paper covers the estimator, not its use on returns. |

## `family-rebalance-flow`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Ivanov & Lenkey (2018), Do leveraged ETFs really amplify late-day returns and volatility?](https://doi.org/10.1016/j.finmar.2018.09.001) | caveat | Money flowing in and out of leveraged ETFs offsets much of their rebalancing; the late-day effect is measurable but too small to matter economically. | The paper finds no economically meaningful effect, so it argues against this rule. |
| [Barbon, Beckmeyer, Buraschi & Moerke (2022), Liquidity Provision to Leveraged ETFs and Equity Options Rebalancing Flows: Evidence from End-of-Day Stock Prices](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3925725) | inspired | LETF and option rebalancing create measurable end-of-day flow. | Documents the flow channel; not the exact QQQ up-day + strong-close rule. |
| [Shum, Hejazi, Haryanto & Rodier (2016), Intraday Share Price Volatility and Leveraged ETF Rebalancing](https://doi.org/10.1093/rof/rfv061) | supports | LETF rebalancing concentrates near the close and raises end-of-day volatility. | Motivates the last-30-minute condition. |

## `family-regime-switch`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Brunnermeier & Sannikov (2014), A Macroeconomic Model with a Financial Sector](https://www.aeaweb.org/articles?id=10.1257%2Faer.104.2.379) | caveat | The volatility paradox: low measured risk can build leverage and make the system fragile. | The paper warns that calm periods can be fragile. This rule takes its most aggressive position when the market is calm. |
| [Avellaneda & Zhang (2010), Path-Dependence of Leveraged ETF Returns](https://epubs.siam.org/doi/10.1137/090760805) | supports | LETF returns are path-dependent and variance-sensitive. | Explains why both sleeves are LETF strategies and why the stress sleeve matters. |
| [Cheng & Madhavan (2009), The Dynamics of Leveraged and Inverse Exchange-Traded Funds](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1393995) | supports | Daily re-leveraging makes LETF risk state-dependent. | Mechanics only; the overlay itself is an internal construction. |
| [Moreira & Muir (2017), Volatility-Managed Portfolios](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2659431) | supports | Volatility-managed exposure reduces risk in high-vol states. | The rule only switches at VIX 25; it is not the continuous volatility scaling tested in the paper. |

## `family-retail-rotation`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Zarattini & Antonacci (2024), A Century of Profitable Industry Trends](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4857230) | supports | Industry trends can be harvested with trend filters and volatility targeting. | Supports consumer leadership as a return object; the XRT/SPY gate is an own test. |

## `family-sector-rotation`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Zarattini & Antonacci (2024), A Century of Profitable Industry Trends](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4857230) | supports | Industry trends can be harvested with trend filters and volatility targeting. | Supports sector leadership as a return object; it does not test the exact XLK/XLU 20/60-day gate. |

## `family-session-timing`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Gao, Han, Li & Zhou (2018), Market Intraday Momentum](https://doi.org/10.1016/j.jfineco.2018.05.009) | inspired | The first half-hour return predicts the last half-hour return. | Supports intraday trend persistence; the strategy uses the 09:30-10:00 block, not the paper's last-30-minute rule. |
| [Lou, Polk & Skouras (2019), A Tug of War: Overnight versus Intraday Expected Returns](https://doi.org/10.1016/j.jfineco.2019.03.011) | inspired | Overnight and intraday returns are different return streams. | Supports holding the overnight and opening block separately from the midday. |
| [Baltussen, Da, Lammers & Martens (2021), Hedging Demand and Market Intraday Momentum](https://doi.org/10.1016/j.jfineco.2021.04.029) | supports | Hedging demand creates intraday momentum. | Motivates the conditional late-day leg; the exact 14:30 rule is an own test. |
| [Cooper, Cliff & Gulen (2008), Return Differences between Trading and Non-Trading Hours: Like Night and Day](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1004081) | supports | Most of the equity premium is earned outside the regular session. | Explains why the strategy holds through the overnight rather than midday. |

## `family-short-reversal`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Nagel (2012), Evaporating Liquidity](https://www.nber.org/papers/w17653) | inspired | Short-term reversal is compensation for liquidity provision and spikes in turmoil. | Supports buying after a sharp decline, but not the exact 2-session/1.5% thresholds or the 2022 failure. |

## `family-volume-skew`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Lee & Swaminathan (2000), Price Momentum and Trading Volume](https://doi.org/10.1111/0022-1082.00280) | supports | Trading volume interacts with price momentum. | Supports volume as a state variable; it does not test the exact up/down-volume 40th-percentile gate. |

## `fast-trend-vol`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Faber (2007), A Quantitative Approach to Tactical Asset Allocation](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461) | inspired | Own the asset above its long moving average, T-bills below. | The 20/50 EMA gate is a faster version of the same trend-filter idea. |
| [Gayed & Bilello (2016), Leverage for the Long Run](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2741701) | inspired | Hold leveraged equity in an uptrend and move to T-bills below it. | Supports the design lineage from a trend-followed leveraged index to TQQQ. |
| [Moreira & Muir (2017), Volatility-Managed Portfolios](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2659431) | supports | Scale exposure by trailing realised variance instead of holding fixed leverage. | The 85% vol target is a capped version of volatility-managed exposure. |
| [Cederburg, O'Doherty, Wang & Yan (2020), On the performance of volatility-managed portfolios](https://doi.org/10.1016/j.jfineco.2020.04.015) | caveat | Volatility management does not systematically beat unmanaged portfolios out of sample. | 72 of 103 real-time combinations underperform; the sleeve needs the 5/10 bp and holdout checks. |
| [Kaminski & Lo (2014), When Do Stop-Loss Rules Stop Losses?](https://doi.org/10.1016/j.finmar.2013.07.001) | supports | Stop rules can add value under momentum or negative conditional skew. | The stop is conditional crash protection, not a free return enhancement. |
| [Massaad et al. (2024), Refining and Robust Backtesting of A Century of Profitable Industry Trends](https://arxiv.org/abs/2412.14361) | caveat | Published trend results weaken under robust backtesting and walk-forward tests. | Motivates the plateau, 5/10 bp and out-of-sample checks rather than relying on one path. |

## `fomc-opex-window`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Garcia-Ares & Muravyev (2025), Option returns: a tale of the expiration rollover day](https://www.fma.org/assets/docs/Derivatives2025/GarciaAres.pdf) | supports | Option-expiry rollover creates concentrated order flow on the third Friday and following Monday. | Motivates the OpEx window; the FOMC window and the volatility throttle are own tests. |

## `nasdaq-3x-simple`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Gayed & Bilello (2016), Leverage for the Long Run](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2741701) | supports | Hold leveraged equity above the long average and T-bills below it. | The simple 3x rule is the no-vol-target member of the same trend-followed leverage family. |
| [Faber (2007), A Quantitative Approach to Tactical Asset Allocation](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461) | supports | The moving-average filter is the canonical trend gate. | The 200-day average is a long trend filter in the Faber tradition. |

## `nasdaq-leveraged-trend`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Gayed & Bilello (2016), Leverage for the Long Run](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2741701) | supports | A long trend average plus leveraged equity is the published ancestor of this bot rule. | The bot port uses a 165-day QQQ average and a 40% vol target; Gayed & Bilello support the trend-followed leverage shape, not this exact port. |
| [Faber (2007), A Quantitative Approach to Tactical Asset Allocation](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461) | supports | The moving-average filter is the canonical trend gate. | The 165-day average is a long trend filter in the Faber tradition. |
| [Moreira & Muir (2017), Volatility-Managed Portfolios](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2659431) | supports | Scale exposure by trailing volatility. | The port's vol target is a volatility-managed exposure rule. |

## `ratio-froth`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Faber (2007), A Quantitative Approach to Tactical Asset Allocation](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461) | inspired | The 165-day trend gate: hold TQQQ above the long average, BIL below it. | Faber's 10-month SMA rule is the canonical moving-average trend filter. It supports the gate, not the exact 165-day length or the 4% stop. |
| [Gayed & Bilello (2016), Leverage for the Long Run](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2741701) | inspired | Trend-followed leverage: leveraged equities above the long average, T-bills below. | The closest published ancestor of the TQQQ trend rule: the same shape, tested on a long sample with a leverage caveat. |
| [Avellaneda & Zhang (2010), Path-Dependence of Leveraged ETF Returns](https://epubs.siam.org/doi/10.1137/090760805) | supports | LETF returns are path-dependent; the drag rises with realised variance. | Explains why the TQQQ/QQQ ratio and drawdown matter; does not test this exact froth overlay. |
| [Cheng & Madhavan (2009), The Dynamics of Leveraged and Inverse Exchange-Traded Funds](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1393995) | supports | Daily re-leveraging and end-of-day rebalancing make LETF returns path-dependent. | Documents the daily-reset mechanics behind TQQQ's path dependence. |

## `relative-value-tqqq`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Avellaneda & Zhang (2010), Path-Dependence of Leveraged ETF Returns](https://epubs.siam.org/doi/10.1137/090760805) | inspired | The TQQQ/QQQ ratio is a path-dependent leverage-cycle object. | The ratio momentum signal is a momentum version of the ratio identity; the paper does not test this exact rule. |
| [Cheng & Madhavan (2009), The Dynamics of Leveraged and Inverse Exchange-Traded Funds](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1393995) | supports | Daily-reset leverage and rebalancing drive the ratio. | Explains why the ratio, not the price trend alone, carries leverage information. |
| [Moreira & Muir (2017), Volatility-Managed Portfolios](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2659431) | supports | Scale exposure by trailing volatility. | The strategy uses QQQ realised volatility to decide whether 3x is being paid for. |

## `vol-term-structure`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Moreira & Muir (2017), Volatility-Managed Portfolios](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2659431) | inspired | Scale exposure by trailing realised variance. | The RV20/RV60 term-structure split is a variant of volatility-managed exposure. |
| [Cederburg, O'Doherty, Wang & Yan (2020), On the performance of volatility-managed portfolios](https://doi.org/10.1016/j.jfineco.2020.04.015) | caveat | Volatility management is not a free lunch out of sample. | The edge must survive costs and the holdout; the paper is the caution, not the proof. |
| [Cheng & Madhavan (2009), The Dynamics of Leveraged and Inverse Exchange-Traded Funds](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1393995) | supports | LETF returns are path-dependent because of daily re-leveraging. | Explains why a 3x fund needs a volatility/term-structure sleeve. |
| [Avellaneda & Zhang (2010), Path-Dependence of Leveraged ETF Returns](https://epubs.siam.org/doi/10.1137/090760805) | supports | The LETF drag is a function of realised variance. | The term-structure sleeve is motivated by the same variance drag. |

## `family-hurst-persistence`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Lo & MacKinlay (1988), Stock Market Prices Do Not Follow Random Walks: Evidence from a Simple Specification Test](https://doi.org/10.1093/rfs/1.1.41) | method | Formula: VR(5) = variance of 5-day returns / (5 x variance of 1-day returns); H = 0.5 + ln VR(5) / (2 ln 5) | The variance ratio is theirs. Turning it into H assumes returns scale like a fractional random walk. |
| [Hurst (1951), Long-Term Storage Capacity of Reservoirs](https://doi.org/10.1061/TACEAT.0006518) | method | The exponent H and its reading: above 0.5 trends persist, below 0.5 they reverse | Hurst used a rescaled-range estimate on river levels, not a variance ratio on prices. |

## `family-change-point`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Page (1954), Continuous Inspection Schemes](https://doi.org/10.1093/biomet/41.1-2.100) | method | Formula: S+ = max(0, S+ + x - k) and S- = max(0, S- - x - k); act when one passes 3 | The CUSUM test is theirs. Its use on up and down days, and the threshold of 3, are own choices. |

## `risk-parity-hrp`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Maillard, Roncalli & Teïletche (2010), The Properties of Equally Weighted Risk Contribution Portfolios](https://doi.org/10.3905/jpm.2010.36.4.060) | method | Formula: with two assets, equal risk contributions give weights proportional to 1 / volatility, whatever their correlation | The limits of 10% and 50% for TQQQ are own choices. |

## `ml-classifier`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Lloyd (1982), Least Squares Quantization in PCM](https://doi.org/10.1109/TIT.1982.1056489) | method | The k-means steps: assign each day to the nearest centre, move each centre to the mean of its days, repeat | The paper covers the algorithm, not market states. |

## `ml-crash-overlay-winner`

| Paper | Role | What it supports | Evidence / limit |
|---|---|---|---|
| [Cox (1958), The Regression Analysis of Binary Sequences](https://doi.org/10.1111/j.2517-6161.1958.tb00292.x) | method | Formula: P = 1 / (1 + e^-(a + b'x)), fitted with an L2 penalty | The paper covers the model, not crashes. The penalty of 10 is an own choice. |
