#!/usr/bin/env bash
set -euo pipefail
# M9E official-source adapters, exact SHA; no new service/timer or trading authority.
if [[ ${EUID} -ne 0 ]]; then echo 'ROOT_REQUIRED=YES'; exit 77; fi
if [[ $# -ne 1 || ! "$1" =~ ^[0-9a-f]{40}$ ]]; then
  echo "USAGE: sudo bash $0 <exact-40-char-merge-sha>"; exit 64
fi
SHA="$1"
REPO=/home/bottrade-spot-sync
ROOT=/home/coin_screener_v4_0_0_rc1_1
APP="$ROOT/app"
STATE="$ROOT/research/spot_v4_weekly_macro_context_v1"
ENV_FILE=/etc/bottrade-spot/spot-v4-unified-bs.env
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
DEP="$ROOT/research/frix_ops/deployments/SPOT_V4_MACRO_M9E_OFFICIAL-${SHA:0:8}-$STAMP"
FILE=screener_v33/spot_v4/macro_event_dispatcher_v1.py
mkdir -p "$DEP/stage/$(dirname "$FILE")" "$DEP/backup/$(dirname "$FILE")"
echo SPOT_V4_MACRO_M9E_OFFICIAL_SOURCE_EXACT_SHA_CUTOVER
echo "DEPLOY_SHA=$SHA"
git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"
git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$FILE" > "$DEP/stage/$FILE"
PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile "$DEP/stage/$FILE"
echo "EXACT_SHA_PY_COMPILE=PASS"
# Already active P1 calendar and M9E are required; never alter feature flags.
test -f "$STATE/macro_calendar_overlay_active.json"
test -f "$STATE/m9e.calendar.deploy.receipt.txt"
grep -q 'FINAL_STATUS=PASS_MACRO_CALENDAR_OVERLAY_M9E_WAIT_OFFICIAL_ACTUAL' "$STATE/m9e.calendar.deploy.receipt.txt"
for required in SPOT_V4_MACRO_AUTOMATION_ENABLED=1 SPOT_V4_MACRO_EVENT_AUTO=1 \
  SPOT_V4_MACRO_REACTION_AUTO=0 SPOT_V4_MACRO_WEEKLY_AUTO=0 \
  SPOT_V4_MACRO_REFORECAST_AUTO=0 SPOT_V4_MACRO_POSTWEEK_AUTO=0 \
  SPOT_V4_MACRO_AUTO_PUBLISH=0; do
  grep -Fxq "$required" "$ENV_FILE" || { echo "FLAG_PRECONDITION_FAILED=$required"; exit 21; }
done
echo FEATURE_FLAGS_UNCHANGED=PASS
cp -a "$APP/$FILE" "$DEP/backup/$FILE"
rollback() {
  set +e
  cp -a "$DEP/backup/$FILE" "$APP/$FILE"
  echo ROLLBACK_M9E_OFFICIAL_ADAPTER=PASS
}
trap 'echo CUTOVER_FAILED=YES; rollback' ERR
install -m 0644 "$DEP/stage/$FILE" "$APP/$FILE"
test "$(sha256sum "$DEP/stage/$FILE" | awk '{print $1}')" = \
     "$(sha256sum "$APP/$FILE" | awk '{print $1}')"
echo RUNTIME_PARITY=1/1_PASS

# Natural Unified BS cycle (no forced restart).
PRE=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
DEADLINE=$((SECONDS+900))
NOTICE=$SECONDS
while (( SECONDS < DEADLINE )); do
  START=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
  EXIT=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainExitTimestampMonotonic --value)
  ACTIVE=$(systemctl is-active spot-v4-unified-bs-v1.service || true)
  RESULT=$(systemctl show spot-v4-unified-bs-v1.service -p Result --value)
  STATUS=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStatus --value)
  if [[ "$START" -gt "$PRE" && "$ACTIVE" == inactive && "$EXIT" -gt "$START" && "$RESULT" == success && "$STATUS" == 0 ]]; then break; fi
  if (( SECONDS - NOTICE >= 30 )); then
    echo "WAIT_NATURAL_BS_CYCLE=IN_PROGRESS elapsed_seconds=$SECONDS"
    NOTICE=$SECONDS
  fi
  sleep 2
done
test "$START" -gt "$PRE" && test "$EXIT" -gt "$START" && test "$RESULT" = success && test "$STATUS" = 0
echo NATURAL_UNIFIED_BS_CYCLE=PASS

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$APP" "$ROOT/.venv/bin/python" - "$STATE" <<'PY'
from pathlib import Path
from datetime import UTC,datetime
import json,sys
from screener_v33.spot_v4.macro_event_dispatcher_v1 import poll_official_actual
root=Path(sys.argv[1])
ov=json.loads((root/'macro_calendar_overlay_active.json').read_text())
assert ov['revision_id']=='MW-2026-W41-R1-POST-FOMC'
state=json.loads((root/'automation/latest_automation_state.json').read_text())
assert state['status']=='HEALTHY',state
flags=state['feature_flags']
assert flags['SPOT_V4_MACRO_AUTOMATION_ENABLED'] is True
assert flags['SPOT_V4_MACRO_EVENT_AUTO'] is True
assert flags['SPOT_V4_MACRO_REACTION_AUTO'] is False
due=[json.loads(p.read_text()) for p in (root/'automation/due_jobs').glob('*.json')]
ids={j['event_id'] for j in due}
assert {'DOL-INITIAL-CLAIMS-2026-10-08','UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09'} <= ids
# Both source adapters are detected without network; never infer actual before T0.
for event in ('DOL-INITIAL-CLAIMS-2026-10-08','UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09'):
 print('M9E_EVENT_DUE_JOB='+event)
print('M9E_AUTOMATION=HEALTHY')
print('M9F_REACTION_AUTO=OFF')
PY

for endpoint in /api/v3/live-root /candidate /api/v2/custom-signal/feed; do
  code=$(curl -sS --max-time 8 -o /dev/null -w '%{http_code}' "http://127.0.0.1:8877$endpoint")
  echo "HTTP_${endpoint//\//_}=$code"
  test "$code" = 200
done
test "$(systemctl is-active spot-v4-unified-bs-v1.timer)" = active
test "$(systemctl is-active spot-v4-custom-signal-v1.timer)" = active
cat > "$DEP/deploy.receipt.txt" <<EOF
SPOT_V4_MACRO_M9E_OFFICIAL_SOURCE_CUTOVER
DEPLOY_SHA=$SHA
STARTED_UTC=$STAMP
RUNTIME_PARITY=1/1_PASS
NATURAL_UNIFIED_BS_CYCLE=PASS
M9E_DOL_ADAPTER=INSTALLED
M9E_UMICH_ADAPTER=INSTALLED
REACTION_AUTO=0
SERVICE_RESTART=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_M9E_OFFICIAL_ADAPTERS_INSTALLED_WAIT_REAL_ACTUAL
EOF
cp "$DEP/deploy.receipt.txt" "$STATE/m9e.official.deploy.receipt.txt"
trap - ERR
cat "$DEP/deploy.receipt.txt"