#!/bin/bash
# Asks for the Alpaca PAPER keys, downloads new QQQ and SMH minutes (the first time from 2016, a few minutes) and adds the new
# sessions to the day-trade pages on this computer. Market data only, no orders. Keys are not saved.
cd "$(dirname "$0")/../.." || exit 1
read -r -p "Alpaca paper key ID: " APCA_API_KEY_ID
read -r -s -p "Secret (stays hidden): " APCA_API_SECRET_KEY
echo
export APCA_API_KEY_ID APCA_API_SECRET_KEY
data/.venv/bin/python research/fetch_alpaca_minutes.py --symbols QQQ SMH --no-publish && data/.venv/bin/python -W ignore research/daytrade/live.py
