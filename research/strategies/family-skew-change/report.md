# SKEW tail-risk impulse — report

> **Record replaced on 2027-01-01.** The first record gave 32.20% a year over 2016-2026. Its signals stopped on 2026-09-21 and the last value was
> carried to 2026-10-23; its SKEW closes were also a session late on about 300 days. It now uses Cboe's own closes. With complete data: 29.33% a year, 54.66% drawdown, 0.85 Sharpe;
> -3.90% a year from 2024.

**Dev:** 43.61% CAGR / 54.66% DD / 1.09 Sharpe.  
**Full:** 29.33% CAGR / 54.66% DD / 0.85 Sharpe; 607 full fills.  
**2024-2026 holdout:** -3.90% CAGR / 40.28% DD / 0.07 Sharpe.

## Rules

When the 20-session change in CBOE SKEW is in its top half, tail-risk hedging demand is rising; buy TQQQ contrarian. Otherwise hold BIL.

## Why it is distinct

The gate is tail-risk pricing, not realised volatility. It can buy into fear peaks that a volatility filter would avoid. Maximum signal Jaccard against the nine existing winners is below 0.56 and maximum raw correlation is below 0.63.

## Caveats

- The full result is below the TQQQ CAGR bar; this is an active research family, not a winner.
- The 2024-2026 holdout is reported above exactly as run; it is not used to tune the parameters.
- External daily series are committed under `data/external/`.
