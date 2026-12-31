#!/bin/bash
# Downloads past QQQ quotes (quotes.py). Market data only, no orders.
# Uses the Alpaca PAPER keys saved in this Mac's Keychain; asks for them the first time (scripts/alpaca_keys.sh).
cd "$(dirname "$0")/../.." || exit 1
. scripts/alpaca_keys.sh
alpaca_keys main || exit 1
data/.venv/bin/python research/daytrade/quotes.py "$@" 2>&1 | tee data/daytrade/quotes-last-run.txt
