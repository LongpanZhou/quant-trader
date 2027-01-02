# Breakeven inflation — report

> **Record replaced on 2027-01-01.** The first record gave 19.67% a year over 2016-2026. Its signals stopped on 2026-09-21 and the last value was
> carried to 2026-10-23. With complete data: 18.41% a year, 74.96% drawdown, 0.62 Sharpe;
> -11.48% a year from 2024.

**Dev:** 31.23% CAGR / 60.28% DD / 0.87 Sharpe.  
**Full:** 18.41% CAGR / 74.96% DD / 0.62 Sharpe; 561 full fills.  
**2024-2026 holdout:** -11.48% CAGR / 65.60% DD / -0.09 Sharpe.

## Rules

When inflation compensation is rising (TIP/IEF 10-session change in its top half), easier real rates support TQQQ; otherwise BIL.

## Why it is distinct

The primary object is TIP/IEF inflation compensation, not oil, energy or credit. It replaces the oil-shock family, which had 0.80 raw correlation. Maximum signal Jaccard against the nine existing winners is 0.48 and maximum raw correlation is 0.60.

## Caveats

- Full CAGR is below the TQQQ bar; this is an active research family, not a winner.
- The 2024-2026 holdout is reported exactly as run; it is not used to tune parameters.
- External daily series are committed under `data/external/`.
