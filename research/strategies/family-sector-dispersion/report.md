# Sector dispersion — report

> **Record replaced on 2027-01-01.** The first record gave 16.76% a year over 2016-2026. Its signals stopped on 2026-09-21 and the last value was
> carried to 2026-10-23. With complete data: 17.42% a year, 67.85% drawdown, 0.64 Sharpe;
> 3.93% a year from 2024.

**Dev:** 23.23% CAGR / 67.86% DD / 0.73 Sharpe.  
**Full:** 17.42% CAGR / 67.85% DD / 0.64 Sharpe; 273 full fills.  
**2024-2026 holdout:** 3.93% CAGR / 34.18% DD / 0.28 Sharpe.

## Rules

When sector dispersion is low, the market is moving on broad macro factors; buy TQQQ. When dispersion is high, hold BIL.

## Why it is distinct

The primary object is cross-sectional dispersion, not relative sector leadership. It is not a sector-rotation gate. Maximum signal Jaccard against the nine existing winners is 0.55 and maximum raw correlation is 0.64.

## Caveats

- Full CAGR is below the TQQQ bar; this is an active research family, not a winner.
- The 2024-2026 holdout is reported exactly as run; it is not used to tune parameters.
- External daily series are committed under `data/external/`.
