#!/bin/bash
# Saves new Alpaca keys as the repository's GitHub secrets, which the daily data update uses, and in this Mac's Keychain for the other launchers. Run it after making a new key at Alpaca:
# that turns the old one off. The keys are checked with Alpaca first (market data only).
cd "$(dirname "$0")/.." || exit 1
. scripts/alpaca_keys.sh
alpaca_ask || exit 1
code=$(alpaca_check)
if [ "$code" != 200 ]; then
  echo "Alpaca did not accept these keys (answer $code). Nothing was changed."
  exit 1
fi
printf %s "$APCA_API_KEY_ID" | gh secret set APCA_API_KEY_ID && printf %s "$APCA_API_SECRET_KEY" | gh secret set APCA_API_SECRET_KEY || { echo "GitHub did not save the keys."; exit 1; }
echo "Saved. The next daily update will use them."
alpaca_save main && echo "Also saved in this Mac's Keychain for the other launchers." || echo "The Keychain did not save them: the other launchers will ask."
read -r -p "Run the daily update now? It updates the live site. [y/N] " answer
if [ "$answer" = y ]; then gh workflow run daily-update.yml --ref main && echo "Started: it takes about ten minutes."; fi
