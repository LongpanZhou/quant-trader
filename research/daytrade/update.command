#!/bin/bash
# Downloads new QQQ and SMH minutes (the first time from 2016, a few minutes) and adds the new
# sessions to the day-trade pages on this computer. Market data only, no orders.
# Uses the Alpaca PAPER keys saved in this Mac's Keychain; asks for them the first time (scripts/alpaca_keys.sh).
cd "$(dirname "$0")/../.." || exit 1
. scripts/alpaca_keys.sh
alpaca_keys main || exit 1
data/.venv/bin/python research/fetch_alpaca_minutes.py --symbols QQQ SMH --no-publish && data/.venv/bin/python -W ignore research/daytrade/live.py
