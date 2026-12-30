#!/bin/bash
# Asks for the Alpaca PAPER keys, then downloads past QQQ quotes (quotes.py). Market data only, no orders. Keys are not saved.
cd "$(dirname "$0")/../.." || exit 1
read -r -p "Alpaca paper key ID: " APCA_API_KEY_ID
read -r -s -p "Secret (stays hidden): " APCA_API_SECRET_KEY
echo
export APCA_API_KEY_ID APCA_API_SECRET_KEY
data/.venv/bin/python research/daytrade/quotes.py "$@" 2>&1 | tee data/daytrade/quotes-last-run.txt
