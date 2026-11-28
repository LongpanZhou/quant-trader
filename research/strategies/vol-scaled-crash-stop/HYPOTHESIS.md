# Volatility-scaled crash stop

Always-long TQQQ, sized inversely to ATR, with a one-sided ATR barrier that
exits to BIL for the rest of the trigger session and the night. Frozen legacy
strategy, reverified on the full 2016-2026 window with a clean 2024-2026
holdout and shared-runner OHLC/ATR adapter.
