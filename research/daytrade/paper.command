#!/bin/bash
# Runs paper.py with the Alpaca PAPER keys saved in this Mac's Keychain; asks for them the first time (scripts/alpaca_keys.sh).
# Double-click for a practice run (no orders), or: research/daytrade/paper.command --send
# Add --rule pair (half noise area, half opening volume), --rule relvol (opening volume) or --rule drive (opening drive), each with a paper account of its own:
# with --send, a rule other than the noise area asks once for the keys of that account and saves them separately.
# Keep this window open, the Mac plugged in and its lid open until the market closes: a stopped program does not undo its position.
cd "$(dirname "$0")/../.." || exit 1
. scripts/alpaca_keys.sh
name=main
if [[ "$*" == *--send* ]]; then for r in drive relvol pair; do [[ "$*" == *$r* ]] && name=$r; done; fi
[ $name = main ] || echo "Paper account for --rule $name (its own account, not the one another rule trades in)."
alpaca_keys $name || exit 1
mkdir -p data/daytrade
out=data/daytrade/paper-last-run.txt
for r in drive relvol pair; do [[ "$*" == *$r* ]] && out=data/daytrade/paper-$r-last-run.txt; done
data/.venv/bin/python research/daytrade/paper.py "$@" 2>&1 | (trap "" HUP INT; exec tee "$out")  # tee outlives a closed window, to save why the program stopped
