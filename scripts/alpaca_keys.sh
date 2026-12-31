# Shared by the .command launchers (source it): Alpaca paper keys, typed once and kept in this Mac's Keychain.
#   alpaca_keys main    sets and exports APCA_API_KEY_ID and APCA_API_SECRET_KEY; asks only if none are saved or Alpaca refuses them
# "main" is the account GitHub uses too; other names hold the keys of further paper accounts.
# To remove saved keys: security delete-generic-password -s quant-trader-alpaca-paper -a main
KEYCHAIN_SERVICE=${KEYCHAIN_SERVICE:-quant-trader-alpaca-paper}

# Alpaca's answer to a harmless market-data request: 200 accepted, 401 refused, 000 no connection.
# The keys go through standard input, never on a command line, where other programs could see them.
alpaca_check() {
  printf 'header = "APCA-API-KEY-ID: %s"\nheader = "APCA-API-SECRET-KEY: %s"\n' "$APCA_API_KEY_ID" "$APCA_API_SECRET_KEY" |
    curl -s -o /dev/null -w '%{http_code}' -m 30 --config - 'https://data.alpaca.markets/v2/stocks/QQQ/bars/latest?feed=iex'
}

alpaca_ask() {
  read -r -p "Alpaca paper key ID: " APCA_API_KEY_ID
  read -r -s -p "Secret (stays hidden): " APCA_API_SECRET_KEY
  echo
  case "$APCA_API_KEY_ID$APCA_API_SECRET_KEY" in *[!A-Za-z0-9]*) echo "Keys have only letters and digits. Nothing was saved."; return 1 ;; esac
  [ -n "$APCA_API_KEY_ID" ] && [ -n "$APCA_API_SECRET_KEY" ] || { echo "Both are needed. Nothing was saved."; return 1; }
}

alpaca_save() {
  printf 'add-generic-password -U -s %s -a %s -l "Alpaca paper keys (%s)" -w %s:%s\n' \
    "$KEYCHAIN_SERVICE" "$1" "$1" "$APCA_API_KEY_ID" "$APCA_API_SECRET_KEY" | security -i >/dev/null 2>&1
  [ "$(security find-generic-password -s "$KEYCHAIN_SERVICE" -a "$1" -w 2>/dev/null)" = "$APCA_API_KEY_ID:$APCA_API_SECRET_KEY" ]
}

alpaca_keys() {
  local saved code
  export APCA_API_KEY_ID APCA_API_SECRET_KEY
  if saved=$(security find-generic-password -s "$KEYCHAIN_SERVICE" -a "$1" -w 2>/dev/null); then
    APCA_API_KEY_ID=${saved%%:*} APCA_API_SECRET_KEY=${saved#*:}
    code=$(alpaca_check)
    [ "$code" != 401 ] && { echo "Using the Alpaca keys saved in the Keychain ($1)."; return 0; }
    echo "Alpaca no longer accepts the saved keys ($1). Enter the new ones."
  fi
  alpaca_ask || return 1
  code=$(alpaca_check)
  case "$code" in
    200) if alpaca_save "$1"; then echo "Saved in this Mac's Keychain: you will not be asked again."; else echo "The Keychain did not save the keys; using them this once."; fi ;;
    401) echo "Alpaca did not accept these keys. Nothing was saved."; return 1 ;;
    *) echo "Alpaca could not check the keys (answer $code); using them without saving." ;;
  esac
}
