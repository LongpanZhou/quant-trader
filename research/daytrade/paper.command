#!/bin/bash
# Asks for the Alpaca PAPER keys, then runs paper.py. The keys are not saved anywhere.
# Double-click for a practice run (no orders), or: research/daytrade/paper.command --send
# Add --rule pair (half noise area, half opening volume), --rule relvol (opening volume) or --rule drive (opening drive), each with the keys of a paper account of its own.
# Keep this window open, the Mac plugged in and its lid open until the market closes: a stopped program does not undo its position.
cd "$(dirname "$0")/../.." || exit 1
read -r -p "Alpaca paper key ID: " APCA_API_KEY_ID
read -r -s -p "Secret (stays hidden): " APCA_API_SECRET_KEY
echo
export APCA_API_KEY_ID APCA_API_SECRET_KEY
mkdir -p data/daytrade
out=data/daytrade/paper-last-run.txt
for r in drive relvol pair; do [[ "$*" == *$r* ]] && out=data/daytrade/paper-$r-last-run.txt; done
data/.venv/bin/python research/daytrade/paper.py "$@" 2>&1 | (trap "" HUP INT; exec tee "$out")  # tee outlives a closed window, to save why the program stopped
