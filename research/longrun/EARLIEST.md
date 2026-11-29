# Earliest data and run dates

`data_from` is the first date on which every series the strategy reads exists.
`run_from` is the date the unchanged strategy code can start: data_from plus its
rolling-signal warm-up. A later run_from is a warm-up or a data limit, not missing data.

| strategy | data_from | run_from | warm-up sessions | series that start late |
|---|---|---|---:|---|
| dual-speed-regime | 1999-03-10 | 1999-03-10 | 0 | - |
| event-risk-overlay | 1999-03-10 | 1999-03-10 | 0 | - |
| family-change-point | 1999-03-10 | 1999-03-10 | 0 | - |
| family-close-location | 1999-03-10 | 1999-03-10 | 0 | - |
| family-energy-rotation | 1999-03-10 | 1999-03-10 | 0 | - |
| family-financials-rotation | 1999-03-10 | 1999-03-10 | 0 | - |
| family-hurst-persistence | 1999-03-10 | 1999-03-10 | 0 | - |
| family-intraday-microstructure-day | 1999-03-10 | 1999-03-10 | 0 | - |
| family-ml-microstructure | 1999-03-10 | 1999-03-10 | 0 | - |
| family-regime-switch | 1999-03-10 | 1999-03-10 | 0 | - |
| family-sector-rotation | 1999-03-10 | 1999-03-10 | 0 | - |
| family-short-reversal | 1999-03-10 | 1999-03-10 | 0 | - |
| family-skew-change | 1999-03-10 | 1999-03-10 | 0 | - |
| family-volume-skew | 1999-03-10 | 1999-03-10 | 0 | - |
| family-yen-carry | 1999-03-10 | 1999-03-10 | 0 | - |
| fast-trend-vol | 1999-03-10 | 1999-03-10 | 0 | - |
| fomc-opex-window | 1999-03-10 | 1999-03-10 | 0 | - |
| intraday-mean-reversion | 1999-03-10 | 1999-03-10 | 0 | - |
| intraday-momentum | 1999-03-10 | 1999-03-10 | 0 | - |
| intraday-seasonality | 1999-03-10 | 1999-03-10 | 0 | - |
| letf-rebalance-flow | 1999-03-10 | 1999-03-10 | 0 | - |
| ml-classifier | 1999-03-10 | 1999-03-10 | 0 | - |
| ml-crash-overlay-winner | 1999-03-10 | 1999-03-10 | 0 | - |
| nasdaq-3x-simple | 1999-03-10 | 1999-03-10 | 0 | - |
| nasdaq-leveraged-trend | 1999-03-10 | 1999-03-10 | 0 | - |
| overnight-crash-filter | 1999-03-10 | 1999-03-10 | 0 | - |
| ratio-froth | 1999-03-10 | 1999-03-10 | 0 | - |
| ratio-pairs | 1999-03-10 | 1999-03-10 | 0 | - |
| relative-value-tqqq | 1999-03-10 | 1999-03-10 | 0 | - |
| risk-parity-hrp | 1999-03-10 | 1999-03-10 | 0 | - |
| time-of-day | 1999-03-10 | 1999-03-10 | 0 | - |
| vol-scaled-crash-stop | 1999-03-10 | 1999-03-10 | 0 | - |
| vol-term-structure | 1999-03-10 | 1999-03-10 | 0 | - |
| family-rebalance-flow | 1999-03-10 | 2000-03-10 | 254 | - |
| family-session-timing | 1999-03-10 | 2000-03-10 | 254 | - |
| family-efa-spy | 2001-08-27 | 2002-08-27 | 248 | EFA.parquet 2001-08-27 |
| family-rates-volatility | 2002-11-12 | 2003-11-12 | 252 | MOVE.parquet 2002-11-12 |
| family-breadth | 2003-05-01 | 2004-04-30 | 252 | RSP.parquet 2003-05-01 |
| family-breakeven | 2003-12-05 | 2004-12-06 | 251 | IEF.parquet 2002-07-30, TIP.parquet 2003-12-05 |
| family-homebuilder-rotation | 2006-02-06 | 2007-02-06 | 251 | XHB.parquet 2006-02-06 |
| family-gold-miner-stress | 2006-05-22 | 2007-05-22 | 251 | GDX.parquet 2006-05-22, GLD.parquet 2004-11-18 |
| family-retail-rotation | 2006-06-22 | 2007-06-22 | 251 | XRT.parquet 2006-06-22 |
| family-hyg-spy | 2007-04-11 | 2008-04-10 | 252 | HYG.parquet 2007-04-11 |
| family-mtum-spy | 2013-04-18 | 2014-04-21 | 253 | MTUM.parquet 2013-04-18 |
| family-qual-spy | 2013-07-18 | 2014-07-18 | 252 | QUAL.parquet 2013-07-18 |
| family-crypto-risk-appetite | 2014-09-16 | 2015-09-16 | 252 | BTC-USD.parquet 2014-09-16 |
| family-sector-dispersion | 2015-10-08 | 2016-10-07 | 252 | XLRE.parquet 2015-10-08 |
