#!/usr/bin/env bash
set -euo pipefail
# MACRO M4 reaction source coverage, additive metadata only.
if [[ ${EUID} -ne 0 ]]; then echo ROOT_REQUIRED=YES; exit 77; fi
if [[ $# -ne 1 || ! "$1" =~ ^[0-9a-f]{40}$ ]]; then
  echo "USAGE: sudo bash $0 <exact-merge-sha>"; exit 64
fi
SHA="$1"
REPO=/home/bottrade-spot-sync
ROOT=/home/coin_screener_v4_0_0_rc1_1
APP="$ROOT/app"
STATE="$ROOT/research/spot_v4_weekly_macro_context_v1"
ENV=/etc/bottrade-spot/spot-v4-unified-bs.env
FILE=screener_v33/spot_v4/current_macro_context_v1.py
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
DEP="$ROOT/research/frix_ops/deployments/SPOT_V4_MACRO_M4_REACTION_COVERAGE-${SHA:0:8}-$STAMP"
mkdir -p "$DEP/stage/$(dirname "$FILE")" "$DEP/backup/$(dirname "$FILE")"
echo SPOT_V4_MACRO_M4_REACTION_COVERAGE_EXACT_SHA_CUTOVER
echo "DEPLOY_SHA=$SHA"
git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"
git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$FILE" > "$DEP/stage/$FILE"
PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile "$DEP/stage/$FILE"
echo STAGED_PY_COMPILE=PASS

# M9E real adapters must be installed first, with their own receipt.
grep -q '^FINAL_STATUS=PASS_M9E_OFFICIAL_ADAPTERS_INSTALLED_WAIT_REAL_ACTUAL$' \
  "$STATE/m9e.official.deploy.receipt.txt"
grep -q '^FINAL_STATUS=PASS_MACRO_CALENDAR_OVERLAY_M9E_WAIT_OFFICIAL_ACTUAL$' \
  "$STATE/m9e.calendar.deploy.receipt.txt"
for flag in SPOT_V4_MACRO_AUTOMATION_ENABLED=1 SPOT_V4_MACRO_EVENT_AUTO=1 \
  SPOT_V4_MACRO_REACTION_AUTO=0 SPOT_V4_MACRO_WEEKLY_AUTO=0 \
  SPOT_V4_MACRO_REFORECAST_AUTO=0 SPOT_V4_MACRO_POSTWEEK_AUTO=0 \
  SPOT_V4_MACRO_AUTO_PUBLISH=0; do
 grep -Fxq "$flag" "$ENV" || { echo "FLAG_PRECONDITION_FAILED=$flag"; exit 21; }
done
echo FEATURE_FLAGS_UNCHANGED=PASS

BASELINE_HASH=$(sha256sum "$STATE/macro_baseline_active.json" | cut -d' ' -f1)
REVISION_HASH=$(sha256sum "$STATE/macro_revision_active.json" | cut -d' ' -f1)
cp -a "$APP/$FILE" "$DEP/backup/$FILE"
rollback() {
  set +e
  cp -a "$DEP/backup/$FILE" "$APP/$FILE"
  echo ROLLBACK_M4_REACTION_COVERAGE=PASS
}
trap 'echo CUTOVER_FAILED=YES; rollback' ERR
install -m 0644 "$DEP/stage/$FILE" "$APP/$FILE"
test "$(sha256sum "$DEP/stage/$FILE" | cut -d' ' -f1)" = \
     "$(sha256sum "$APP/$FILE" | cut -d' ' -f1)"
echo RUNTIME_PARITY=1/1_PASS

PRE=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
DEADLINE=$((SECONDS+900))
LAST_NOTICE=$SECONDS
while (( SECONDS < DEADLINE )); do
  START=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
  EXIT=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainExitTimestampMonotonic --value)
  ACTIVE=$(systemctl is-active spot-v4-unified-bs-v1.service || true)
  RESULT=$(systemctl show spot-v4-unified-bs-v1.service -p Result --value)
  STATUS=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStatus --value)
  if [[ "$START" -gt "$PRE" && "$ACTIVE" == inactive && "$EXIT" -gt "$START" && "$RESULT" == success && "$STATUS" == 0 ]]; then break; fi
  if (( SECONDS - LAST_NOTICE >= 30 )); then
    echo "WAIT_NATURAL_BS_CYCLE=IN_PROGRESS elapsed_seconds=$SECONDS"
    LAST_NOTICE=$SECONDS
  fi
  sleep 2
done
test "$START" -gt "$PRE" && test "$EXIT" -gt "$START" && test "$RESULT" = success && test "$STATUS" = 0
echo NATURAL_UNIFIED_BS_CYCLE=PASS
test "$(sha256sum "$STATE/macro_baseline_active.json" | cut -d' ' -f1)" = "$BASELINE_HASH"
test "$(sha256sum "$STATE/macro_revision_active.json" | cut -d' ' -f1)" = "$REVISION_HASH"
echo FROZEN_BASELINE_AND_REVISION_POINTER=UNCHANGED

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$APP" "$ROOT/.venv/bin/python" - "$STATE" <<'PY'
from pathlib import Path
from datetime import UTC,datetime
import sys
from screener_v33.spot_v4.current_macro_context_v1 import build_current_macro_context_from_state_root
s=Path(sys.argv[1])
c=build_current_macro_context_from_state_root(s,as_of=datetime.now(UTC))
assert c['status']=='AVAILABLE',c.get('degraded_sources')
assert c['active_revision_id']=='MW-2026-W41-R1-POST-FOMC'
assert c['reaction_source_status'] in {'NO_SNAPSHOT','PARTIAL','COMPLETE'}
assert c['reaction_source_complete'] == (c['reaction_source_status']=='COMPLETE')
assert isinstance(c['reaction_missing_sources'],list)
assert c['decision_authority']==c['ready_effect']==c['execution_effect']=='NONE'
print('M4_MACRO_SOURCE_COMPLETE='+str(bool(c['source_complete'])).upper())
print('M4_REACTION_SOURCE_STATUS='+c['reaction_source_status'])
print('M4_REACTION_SOURCE_COMPLETE='+str(c['reaction_source_complete']).upper())
print('M4_MISSING_REACTION_SOURCES='+','.join(sorted(c['reaction_missing_sources'])))
print('M4_ACTIVE_REVISION='+c['active_revision_id'])
PY
for endpoint in /api/v3/live-root /candidate /api/v2/custom-signal/feed; do
 code=$(curl -sS --max-time 8 -o /dev/null -w '%{http_code}' "http://127.0.0.1:8877$endpoint")
 echo "HTTP_${endpoint//\//_}=$code"
 test "$code" = 200
done
test "$(systemctl is-active spot-v4-unified-bs-v1.timer)" = active
test "$(systemctl is-active spot-v4-custom-signal-v1.timer)" = active

cat > "$DEP/deploy.receipt.txt" <<EOF
SPOT_V4_MACRO_M4_REACTION_COVERAGE_DEPLOY
DEPLOY_SHA=$SHA
STARTED_UTC=$STAMP
RUNTIME_PARITY=1/1_PASS
NATURAL_UNIFIED_BS_CYCLE=PASS
FROZEN_BASELINE=UNCHANGED
ACTIVE_REVISION=UNCHANGED
M4_MACRO_SOURCE_SEMANTICS=UNCHANGED
M4_REACTION_SOURCE_COVERAGE_FIELDS=PASS
REACTION_AUTO=0
SERVICE_RESTART=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_M4_REACTION_COVERAGE_REPORTED_SEPARATELY
EOF
cp "$DEP/deploy.receipt.txt" "$STATE/m4.reaction.coverage.deploy.receipt.txt"
trap - ERR
cat "$DEP/deploy.receipt.txt"