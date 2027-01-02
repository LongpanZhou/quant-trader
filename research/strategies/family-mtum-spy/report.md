# Momentum factor leadership — report

> **Record replaced on 2027-01-01.** The first record gave 34.06% a year over 2016-2026. Its signals stopped on 2026-09-21 and the last value was
> carried to 2026-10-23. With complete data: 32.80% a year, 58.15% drawdown, 0.88 Sharpe;
> 24.69% a year from 2024.

**Dev:** 38.24% CAGR / 57.97% DD / 0.92 Sharpe.  
**Full:** 32.80% CAGR / 58.15% DD / 0.88 Sharpe; 179 full fills.  
**2024-2026 holdout:** 24.69% CAGR / 37.39% DD / 0.79 Sharpe.

## Rules

When the momentum factor lags the broad market (MTUM/SPY 60-session change in its bottom half), buy TQQQ; otherwise BIL. The direction was chosen on the 2016-2023 development data (the opposite direction lost money there), so treat its results as in-sample.

## Why it is distinct

The primary object is the momentum factor, not growth/value or quality. Correlation with style-rotation is 0.39 and Jaccard 0.36. Maximum signal Jaccard against the nine existing winners is 0.57 and maximum raw correlation is 0.67.

## Caveats

- Full CAGR is below the TQQQ bar; this is an active research family, not a winner.
- The 2024-2026 holdout is reported exactly as run; it is not used to tune parameters.
- External daily series are committed under `data/external/`.
