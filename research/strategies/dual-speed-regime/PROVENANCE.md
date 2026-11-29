## Inversion test (2026-11-28)

**Inverse test (2026-11-28).** The original 60-minute trend rule lost **26.7% a year** on the 1999-2026 long-run panel (100% drawdown). This page now publishes the inverted test: TQQQ when the original is flat, BIL when it is long. The 1999 inverse is **+28.6% CAGR / 97.4% DD / 0.76 Sharpe**; the real 2016-2026 inverse is **+2.7% / 81.2% DD / 0.34 Sharpe**. This is a research record, not a recommendation.

# Provenance — `dual-speed-regime`

**No single paper tests this exact intraday-only 60-minute EMA strategy.** The
papers below support the components; the combination and parameter tiers are
own tests.

| Claim / rule | Source | URL | Role | Confidence | What exactly supports it |
|---|---|---|---|---|---|
| 60-minute EMA crossover as the new idea | Own prior work: round-2 dual-speed-regime study | | inspired the signal | high | The earlier study established the 60-minute EMA as the new component; this rebuild changes the holding period to intraday-only. |
| Intraday return persistence is predictable | Gao, Han, Li & Zhou (2018), *Market Intraday Momentum*, Journal of Financial Economics 129(2), 394–414 | https://doi.org/10.1016/j.jfineco.2018.05.009 | supports the intraday-trend premise | medium | The first half-hour return predicts the last half-hour return; used as evidence that intraday trend persistence is real. |
| Overnight and intraday are different return streams | Lou, Polk & Skouras (2019), *A Tug of War: Overnight versus Intraday Expected Returns*, Journal of Financial Economics 134(1), 192–213 | https://doi.org/10.1016/j.jfineco.2019.03.011 | supports the flat-overnight design | high | Overnight and intraday components carry different premia; isolating the intraday block is economically meaningful. |
| Faster trend models cut the left tail but cost Sharpe/turnover | Man Group / Man AHL (2023), *The Need for Speed in Trend-Following Strategies*; Graham Capital (2018), *The Speed of Trend-Following* | | supports the speed/risk trade-off | medium | Faster signals reduce crash exposure but increase turnover and whipsaw; this motivates the selectivity tiers. |
| MA crossovers whipsaw; bands and smoothing help | StockCharts SystemTrader (2016), *How to become a Smooth Operator*; BestFolio (2026), *The best trend filter depends on the year you start* | | supports hysteresis and size tiers | medium | Trend-filter results are start-date dependent; the strategy uses a neutral band and tiered sizing rather than a single binary cross. |
| Stop-losses add value under momentum / regime shifts | Kaminski & Lo (2014), *When do stop-loss rules stop losses?* | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=968338 | supports the ATR stop | high | Stop rules can add value when returns exhibit momentum or negative conditional skew; used to justify the 2.5×ATR trailing stop. |
