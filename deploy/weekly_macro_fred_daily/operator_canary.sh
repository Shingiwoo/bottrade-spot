#!/usr/bin/env bash
set -euo pipefail
# Exact-SHA operator canary: stages 3 research-only files, asks for API key
# only when absent, performs four FRED public reads; no runtime deployment.
if (( EUID != 0 )); then echo ROOT_REQUIRED; exit 77; fi
if [[ $# -ne 1 || ! "$1" =~ ^[0-9a-f]{40}$ ]]; then
  echo "USAGE: sudo bash operator_canary.sh <exact-40-char-merge-sha>"
  exit 64
fi
SHA="$1"
REPO=/home/bottrade-spot-sync
PY=/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python
STAGE=$(mktemp -d /tmp/macro-fred-daily-readonly.XXXXXXXX)
trap 'rm -rf "$STAGE"' EXIT

echo SPOT_V4_FRED_DAILY_READ_ONLY_CANARY
echo "DEPLOY_SHA=$SHA"
git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"
for path in \
    screener_v33/spot_v4/macro_fred_daily_history_v1.py \
    scripts/spot_v4_macro_fred_daily_probe_v1.py \
    deploy/weekly_macro_fred_daily/setup_secret.sh; do
  mkdir -p "$STAGE/$(dirname "$path")"
  git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$path" > "$STAGE/$path"
done
PYTHONDONTWRITEBYTECODE=1 "$PY" - "$STAGE" <<'PY'
import ast
from pathlib import Path
import sys
root=Path(sys.argv[1])
for path in (
    root/"screener_v33/spot_v4/macro_fred_daily_history_v1.py",
    root/"scripts/spot_v4_macro_fred_daily_probe_v1.py",
):
    ast.parse(path.read_text(),filename=str(path))
print("STAGED_SOURCE_SYNTAX=PASS")
PY
bash -n "$STAGE/deploy/weekly_macro_fred_daily/setup_secret.sh"

SECRET=/etc/bottrade-spot/secrets/fred_api_key
if [[ ! -f "$SECRET" ]]; then
  bash "$STAGE/deploy/weekly_macro_fred_daily/setup_secret.sh"
fi
test -f "$SECRET"
test "$(stat -c '%a' "$SECRET")" = 600
test "$(stat -c '%U' "$SECRET")" = root
echo FRED_SECRET_FILE_PERMISSIONS=PASS

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" \
  "$STAGE/scripts/spot_v4_macro_fred_daily_probe_v1.py" \
  --live --secret-file "$SECRET"
echo SERVICE_RESTART=NO
echo CANONICAL_MACRO_POINTER_MUTATION=NO
echo REACTION_AUTO=UNCHANGED
echo READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
echo FINAL_STATUS=FRED_READ_ONLY_CANARY_FINISHED_CHECK_SOURCE_RESULT