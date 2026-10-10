#!/usr/bin/env bash
set -euo pipefail
# Interactive, root-only FRED API key setup. Does not echo or log the secret.
if (( EUID != 0 )); then echo "ROOT_REQUIRED"; exit 77; fi
if [[ ! -t 0 ]]; then echo "INTERACTIVE_TTY_REQUIRED"; exit 64; fi
DIR=/etc/bottrade-spot/secrets
DEST="$DIR/fred_api_key"
if [[ -e "$DEST" || -L "$DEST" ]]; then
  echo "FRED_SECRET_ALREADY_PRESENT_NO_OVERWRITE"
  exit 0
fi
umask 077
read -r -s -p 'Tempel API key FRED (input tersembunyi): ' FRED_KEY
printf '\n'
if [[ ! "$FRED_KEY" =~ ^[A-Za-z0-9]{32}$ ]]; then
  unset FRED_KEY
  echo "INVALID_FRED_KEY_FORMAT_NO_FILE_WRITTEN"
  exit 65
fi
install -d -o root -g root -m 0700 "$DIR"
TEMP="$DIR/.fred_api_key.$$"
trap 'unset FRED_KEY; rm -f "$TEMP"' EXIT
printf '%s\n' "$FRED_KEY" > "$TEMP"
chmod 0600 "$TEMP"
chown root:root "$TEMP"
mv -n "$TEMP" "$DEST"
unset FRED_KEY
test -f "$DEST"
test "$(stat -c '%a' "$DEST")" = 600
test "$(stat -c '%U' "$DEST")" = root
echo "FRED_SECRET_STORED_ROOT_ONLY=PASS"
echo "FRED_SERVICE_CONFIG=UNCHANGED"
echo "REACTION_AUTO=UNCHANGED"