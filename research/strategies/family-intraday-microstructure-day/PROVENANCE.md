# Provenance - Opening-drive intraday

Originally published on the 2016-2026 real-minute panel: 40.97% CAGR / 47.42% max DD / 1.05 Sharpe.

The 2026-11-28 inverse-test record was retired after the TQQQ data rebuild. TQQQ before
2010-02-11 is now a synthetic 3x daily-reset series built from the Nasdaq-100 index (NDX
total return, 2x financing at T-bill + 0.80%, 0.94% fee), not a QQQ x3 proxy. On the
corrected 1999-2026 panel the original rule returns -100.00% CAGR / 100.00% DD; that path
is a reconstructed-minute and synthetic-TQQQ stress test, not a tradable long-run result.

Source code: `strategy.py`. Published curve: `research/strategies/curves/family-intraday-microstructure-day.json`.
