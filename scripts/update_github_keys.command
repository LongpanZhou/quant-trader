#!/bin/bash
# Saves new Alpaca keys as the repository's GitHub secrets, which the daily data update uses. Run it after making a new key at Alpaca:
# that turns the old one off. The keys are checked with Alpaca first (market data only) and are not stored on this computer.
cd "$(dirname "$0")/.." || exit 1
read -r -p "Alpaca paper key ID: " id
read -r -s -p "Secret (stays hidden): " secret
echo
code=$(printf 'header = "APCA-API-KEY-ID: %s"\nheader = "APCA-API-SECRET-KEY: %s"\n' "$id" "$secret" |
  curl -s -o /dev/null -w '%{http_code}' -m 30 --config - 'https://data.alpaca.markets/v2/stocks/QQQ/bars/latest?feed=iex')
if [ "$code" != 200 ]; then
  echo "Alpaca did not accept these keys (answer $code). Nothing was changed."
  exit 1
fi
printf %s "$id" | gh secret set APCA_API_KEY_ID && printf %s "$secret" | gh secret set APCA_API_SECRET_KEY || { echo "GitHub did not save the keys."; exit 1; }
echo "Saved. The next daily update will use them."
read -r -p "Run the daily update now? It updates the live site. [y/N] " answer
if [ "$answer" = y ]; then gh workflow run daily-update.yml --ref main && echo "Started: it takes about ten minutes."; fi
