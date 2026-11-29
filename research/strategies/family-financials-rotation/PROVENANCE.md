# Provenance - Financials rotation

Originally published on the 2016-2026 real-minute panel: 33.60% CAGR / 53.93% max DD / 0.90 Sharpe.

The 2026-11-28 inverse-test record was retired after the TQQQ data rebuild. TQQQ before
2010-02-11 is now a synthetic 3x daily-reset series built from the Nasdaq-100 index (NDX
total return, 2x financing at T-bill + 0.80%, 0.94% fee), not a QQQ x3 proxy. On the
corrected 1999-2026 panel the original rule returns -9.30% CAGR / 99.96% DD / 0.14 Sharpe;
the XLF/XLK leadership rule did not survive the long-run stress test.

Source code: `strategy.py`. Published curve: `research/strategies/curves/family-financials-rotation.json`.
