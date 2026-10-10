#!/usr/bin/env bash
set -euo pipefail
# User-run root exact-SHA deployment for one isolated low-frequency FRED timer.
if (( EUID != 0 )); then echo ROOT_REQUIRED=YES; exit 77; fi
if [[ $# -ne 1 || ! "$1" =~ ^[0-9a-f]{40}$ ]]; then
  echo 'USAGE: sudo bash <script> <40-char-merge-sha>'; exit 64
fi
SHA="$1"
REPO=/home/bottrade-spot-sync
ROOT=/home/coin_screener_v4_0_0_rc1_1
PY="$ROOT/.venv/bin/python"
DEST=/opt/spot-v4-macro-fred-daily-v1
CACHE="$ROOT/research/spot_v4_fred_daily_history_v1"
SECRET=/etc/bottrade-spot/secrets/fred_api_key
SERVICE=spot-v4-fred-daily-v1.service
TIMER=spot-v4-fred-daily-v1.timer
ENVFILE=/etc/bottrade-spot/spot-v4-unified-bs.env
STAGE=$(mktemp -d /tmp/fred-daily-install.XXXXXXXX)
trap 'rm -rf "$STAGE"' EXIT
echo SPOT_V4_MACRO_FRED_DAILY_EXACT_SHA_CUTOVER
echo "DEPLOY_SHA=$SHA"

# Refuse colliding/suspicious prior installations. No replacement of
# existing production service, no touching Unified BS.
test ! -e "$DEST"
test ! -e "/etc/systemd/system/$SERVICE"
test ! -e "/etc/systemd/system/$TIMER"
test -f "$SECRET"
test "$(stat -c '%U:%a' "$SECRET")" = "root:600"
test -x "$PY"
git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"

for flag in SPOT_V4_MACRO_AUTOMATION_ENABLED=1 SPOT_V4_MACRO_EVENT_AUTO=1 \
  SPOT_V4_MACRO_REACTION_AUTO=0 SPOT_V4_MACRO_WEEKLY_AUTO=0 \
  SPOT_V4_MACRO_REFORECAST_AUTO=0 SPOT_V4_MACRO_POSTWEEK_AUTO=0 \
  SPOT_V4_MACRO_AUTO_PUBLISH=0; do
  grep -Fxq "$flag" "$ENVFILE" || { echo "FLAG_FAILED=$flag"; exit 21; }
done
echo FEATURE_FLAGS_UNCHANGED=PASS

FILES=(
  screener_v33/spot_v4/macro_fred_daily_history_v1.py
  screener_v33/spot_v4/macro_fred_daily_cache_v1.py
  screener_v33/spot_v4/macro_fred_daily_secret_v1.py
  scripts/spot_v4_macro_fred_daily_refresh_v1.py
  deploy/weekly_macro_fred_daily/spot-v4-fred-daily-v1.service
  deploy/weekly_macro_fred_daily/spot-v4-fred-daily-v1.timer
)
for relative in "${FILES[@]}"; do
  mkdir -p "$STAGE/$(dirname "$relative")"
  git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$relative" > "$STAGE/$relative"
done
# Minimal isolated Python-package shims avoid importing the active screener
# config or site packages. Business logic still comes exclusively from SHA.
printf '\n' > "$STAGE/screener_v33/__init__.py"
printf '\n' > "$STAGE/screener_v33/spot_v4/__init__.py"
PYTHONDONTWRITEBYTECODE=1 "$PY" - "$STAGE" <<'PYCODE'
import ast,sys
from pathlib import Path
p=Path(sys.argv[1])
for file in p.rglob("*.py"):
    ast.parse(file.read_text(),filename=str(file))
print('EXACT_SHA_SOURCE_SYNTAX=PASS')
PYCODE
systemd-analyze calendar '*-*-* 05:15:00 UTC' >/dev/null
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" \
  "$STAGE/scripts/spot_v4_macro_fred_daily_refresh_v1.py"
echo REFRESH_DEFAULT_NO_NETWORK=PASS

# FRED source canary must succeed before any scheduler install.
install -d -o root -g root -m 0700 "$CACHE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" \
  "$STAGE/scripts/spot_v4_macro_fred_daily_refresh_v1.py" \
  --refresh --root "$CACHE" --secret-file "$SECRET"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" \
  "$STAGE/scripts/spot_v4_macro_fred_daily_refresh_v1.py" \
  --audit --root "$CACHE"
echo FRED_CACHE_CANARY=PASS

INSTALLED=0
rollback() {
  set +e
  if (( INSTALLED > 0 )); then
    systemctl disable --now "$TIMER" >/dev/null 2>&1 || true
    rm -f "/etc/systemd/system/$TIMER" "/etc/systemd/system/$SERVICE"
    rm -rf "$DEST"
    systemctl daemon-reload
    echo FRED_DAILY_TIMER_ROLLBACK=PASS
  fi
}
trap 'echo CUTOVER_FAILED=YES; rollback' ERR

INSTALLED=1
mkdir -p "$DEST/screener_v33/spot_v4" "$DEST/scripts"
install -m 0644 "$STAGE/screener_v33/__init__.py" "$DEST/screener_v33/__init__.py"
install -m 0644 "$STAGE/screener_v33/spot_v4/__init__.py" "$DEST/screener_v33/spot_v4/__init__.py"
for relative in "${FILES[@]:0:4}"; do
  install -m 0644 "$STAGE/$relative" "$DEST/$relative"
  test "$(sha256sum "$STAGE/$relative" | cut -d' ' -f1)" = \
    "$(sha256sum "$DEST/$relative" | cut -d' ' -f1)"
done
echo RUNTIME_PARITY=4/4_PASS
install -o root -g root -m 0644 \
  "$STAGE/deploy/weekly_macro_fred_daily/$SERVICE" "/etc/systemd/system/$SERVICE"
install -o root -g root -m 0644 \
  "$STAGE/deploy/weekly_macro_fred_daily/$TIMER" "/etc/systemd/system/$TIMER"
systemctl daemon-reload
systemctl enable --now "$TIMER" >/dev/null
test "$(systemctl is-active "$TIMER")" = active
echo FRED_TIMER_ACTIVE=PASS
# Verify systemd sandbox permissions and code isolation, not just a direct
# root CLI canary. One additional 4-series read occurs once during install.
systemctl start "$SERVICE"
test "$(systemctl show "$SERVICE" -p Result --value)" = success
test "$(systemctl show "$SERVICE" -p ExecMainStatus --value)" = 0
echo FRED_HARDENED_SERVICE_CANARY=PASS
systemctl list-timers --all --no-pager | grep -F "$TIMER" || true
for endpoint in /api/v3/live-root /candidate /api/v2/custom-signal/feed; do
  code=$(curl --max-time 8 -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:8877$endpoint")
  echo "HTTP_${endpoint//\//_}=$code"
  test "$code" = 200
done
test "$(systemctl is-active spot-v4-unified-bs-v1.timer)" = active

cat > "$CACHE/deploy.receipt.txt" <<RECEIPT
SPOT_V4_MACRO_FRED_DAILY_ISOLATED_CUTOVER
DEPLOY_SHA=$SHA
CACHE_CANARY=PASS
HARDENED_SERVICE_CANARY=PASS
RUNTIME_PARITY=4/4_PASS
DAILY_TIMER=ACTIVE
SCHEDULE_UTC=05:15
BASELINE_MUTATION=NO
ACTIVE_REVISION_MUTATION=NO
M9B_CANONICAL_POINTER_MUTATION=NO
M9F_REACTION_AUTO=OFF
READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
UNIFIED_BS_RESTART=NO
FINAL_STATUS=PASS_FRED_DAILY_ISOLATED_REFRESH_TIMER
RECEIPT
trap - ERR
cat "$CACHE/deploy.receipt.txt"