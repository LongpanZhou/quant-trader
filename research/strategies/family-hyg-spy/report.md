# Credit-equity risk appetite — report

> **Record replaced on 2027-01-01.** The first record gave 19.37% a year over 2016-2026. Its signals stopped on 2026-09-21 and the last value was
> carried to 2026-10-23. With complete data: 18.03% a year, 78.01% drawdown, 0.63 Sharpe;
> 10.67% a year from 2024.

**Dev:** 21.79% CAGR / 78.00% DD / 0.69 Sharpe.  
**Full:** 18.03% CAGR / 78.01% DD / 0.63 Sharpe; 383 full fills.  
**2024-2026 holdout:** 10.67% CAGR / 43.01% DD / 0.47 Sharpe.

## Rules

When high-yield credit lags equities (HYG/SPY 20-session change in its bottom half), buy TQQQ; otherwise BIL. The direction was chosen on the 2016-2023 development data (the opposite direction lost money there), so treat its results as in-sample.

## Why it is distinct

This is credit versus equity, not the removed HYG/IEF credit-spread variant. It measures risk appetite, not duration-adjusted spreads. Maximum signal Jaccard against the nine existing winners is below 0.56 and maximum raw correlation is below 0.63.

## Caveats

- The full result is below the TQQQ CAGR bar; this is an active research family, not a winner.
- The 2024-2026 holdout is reported above exactly as run; it is not used to tune the parameters.
- External daily series are committed under `data/external/`.
