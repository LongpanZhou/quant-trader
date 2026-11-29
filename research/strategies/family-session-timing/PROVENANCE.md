# Provenance - Session-timing TQQQ

Originally published on the 2016-2026 real-minute panel: 46.26% CAGR / 41.42% max DD / 1.16 Sharpe.

The 2026-11-28 inverse-test record was retired after the TQQQ data rebuild. TQQQ before
2010-02-11 is now a synthetic 3x daily-reset series built from the Nasdaq-100 index (NDX
total return, 2x financing at T-bill + 0.80%, 0.94% fee), not a QQQ x3 proxy. On the
corrected 1999-2026 panel the original rule returns -21.58% CAGR / 100.00% DD / -0.48 Sharpe;
the overnight/opening-drive premium did not survive the long-run stress test.

Source code: `strategy.py`. Published curve: `research/strategies/curves/family-session-timing.json`.
