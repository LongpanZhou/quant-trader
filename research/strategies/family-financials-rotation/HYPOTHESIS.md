> **Inverse test (2026-11-28).** The original financials/tech rotation lost **9.1% a year** on the 1999-2026 long-run panel (100% drawdown). This page publishes the inverse: BIL when financials lead technology, TQQQ otherwise. The 1999 inverse is **+13.1% CAGR / 83.2% DD / 0.51 Sharpe**; the 2016-2026 inverse is **+4.6% / 83.2% DD / 0.35 Sharpe**. Research record, not a recommendation.

# Financials rotation

**Slug:** `family-financials-rotation`  
**Family:** financials-rotation  
**Window:** 2016-01-04 .. 2023-12-29 development; full holdout 2024-2026.

## Claim

Hold TQQQ when financials (XLF) lead technology (XLK) over 60 sessions; otherwise BIL.

## Rules

Signal at the close; fill next QQQ/TQQQ open; long-only TQQQ/BIL, 2% band, 1 bp headline. No trend/vol/calendar/opening-range/ML gate.

## Falsifiers

- Dev CAGR <=5% or fewer than 100 full fills.
- No positive plateau.
- Jaccard overlap >0.70 with an existing winner.
