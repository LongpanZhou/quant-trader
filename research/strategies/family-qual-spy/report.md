# Quality factor leadership — report

> **Record replaced on 2027-01-01.** The first record gave 35.03% a year over 2016-2026. Its signals stopped on 2026-09-21 and the last value was
> carried to 2026-10-23. With complete data: 33.67% a year, 54.26% drawdown, 0.88 Sharpe;
> 6.72% a year from 2024.

**Dev:** 44.79% CAGR / 54.26% DD / 1.08 Sharpe.  
**Full:** 33.67% CAGR / 54.26% DD / 0.88 Sharpe; 229 full fills.  
**2024-2026 holdout:** 6.72% CAGR / 46.52% DD / 0.37 Sharpe.

## Rules

When the quality factor leads the broad market (QUAL/SPY 60-session change in its top half), buy TQQQ; otherwise BIL. The direction was chosen on the 2016-2023 development data (the opposite direction lost money there), so treat its results as in-sample.

## Why it is distinct

The primary object is the quality factor, not growth/value or low-vol. It is a distinct factor gate with low overlap to style-rotation. Maximum signal Jaccard against the nine existing winners is below 0.56 and maximum raw correlation is below 0.63.

## Caveats

- The full result is below the TQQQ CAGR bar; this is an active research family, not a winner.
- The 2024-2026 holdout is reported above exactly as run; it is not used to tune the parameters.
- External daily series are committed under `data/external/`.
