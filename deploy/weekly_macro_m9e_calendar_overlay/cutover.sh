#!/usr/bin/env bash
set -euo pipefail
# Controlled M9E calendar-overlay cutover: read-only macro authority.
if [[ ${EUID} -ne 0 ]]; then echo "ROOT_REQUIRED=YES"; exit 77; fi
if [[ $# -ne 1 || ! "$1" =~ ^[0-9a-f]{40}$ ]]; then
  echo "USAGE: sudo bash $0 <exact-merge-sha>"; exit 64
fi

SHA="$1"
REPO=/home/bottrade-spot-sync
ROOT=/home/coin_screener_v4_0_0_rc1_1
APP="$ROOT/app"
STATE="$ROOT/research/spot_v4_weekly_macro_context_v1"
ENV_FILE=/etc/bottrade-spot/spot-v4-unified-bs.env
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
DEP="$ROOT/research/frix_ops/deployments/SPOT_V4_MACRO_CALENDAR-M9E-${SHA:0:8}-$STAMP"
STAGE="$DEP/stage"
BACKUP="$DEP/backup"
mkdir -p "$STAGE" "$BACKUP"

echo "SPOT_V4_M9E_CALENDAR_OVERLAY_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"
FILES=(
  screener_v33/spot_v4/macro_calendar_overlay_v1.py
  screener_v33/spot_v4/current_macro_context_v1.py
  screener_v33/spot_v4/macro_event_dispatcher_v1.py
  screener_v33/spot_v4/macro_event_state_v1.py
)
for f in "${FILES[@]}"; do
  mkdir -p "$STAGE/$(dirname "$f")" "$BACKUP/$(dirname "$f")"
  git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$f" > "$STAGE/$f"
done
for f in scripts/spot_v4_publish_macro_calendar_overlay_v1.py docs/weekly_macro/w41_reviewed_calendar_20261008.json; do
  mkdir -p "$STAGE/$(dirname "$f")"
  git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$f" > "$STAGE/$f"
done
PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile \
  "${FILES[@]/#/$STAGE/}" "$STAGE/scripts/spot_v4_publish_macro_calendar_overlay_v1.py"
python3 -m json.tool "$STAGE/docs/weekly_macro/w41_reviewed_calendar_20261008.json" >/dev/null
echo "STAGED_CODE_AND_JSON=PASS"

# No feature-flag writes. Verify existing canary configuration.
for kv in SPOT_V4_MACRO_AUTOMATION_ENABLED=1 SPOT_V4_MACRO_EVENT_AUTO=1 \
          SPOT_V4_MACRO_REACTION_AUTO=0 SPOT_V4_MACRO_WEEKLY_AUTO=0 \
          SPOT_V4_MACRO_REFORECAST_AUTO=0 SPOT_V4_MACRO_POSTWEEK_AUTO=0 \
          SPOT_V4_MACRO_AUTO_PUBLISH=0; do
  grep -Fxq "$kv" "$ENV_FILE" || { echo "FLAG_PRECONDITION_FAILED=$kv"; exit 21; }
done
echo "FEATURE_FLAGS_UNCHANGED=PASS"

for f in "${FILES[@]}"; do
  if [[ -f "$APP/$f" ]]; then
    cp -a "$APP/$f" "$BACKUP/$f"
  else
    printf 'ABSENT\n' > "$BACKUP/$f.absent"
  fi
done
if [[ -f "$STATE/macro_calendar_overlay_active.json" ]]; then
  cp -a "$STATE/macro_calendar_overlay_active.json" "$BACKUP/calendar-pointer.json"
else
  : > "$BACKUP/calendar-pointer.absent"
fi
BASE_BEFORE=$(sha256sum "$STATE/macro_baseline_active.json" | awk '{print $1}')
REV_BEFORE=$(sha256sum "$STATE/macro_revision_active.json" | awk '{print $1}')

rollback() {
  set +e
  for f in "${FILES[@]}"; do
    if [[ -f "$BACKUP/$f.absent" ]]; then rm -f "$APP/$f"; else cp -a "$BACKUP/$f" "$APP/$f"; fi
  done
  if [[ -f "$BACKUP/calendar-pointer.absent" ]]; then
    rm -f "$STATE/macro_calendar_overlay_active.json"
  else
    cp -a "$BACKUP/calendar-pointer.json" "$STATE/macro_calendar_overlay_active.json"
  fi
  echo "ROLLBACK_M9E_CALENDAR=PASS"
}
trap 'echo "CUTOVER_FAILED=YES"; rollback' ERR

for f in "${FILES[@]}"; do
  install -m 0644 "$STAGE/$f" "$APP/$f"
  test "$(sha256sum "$STAGE/$f" | cut -d' ' -f1)" = \
       "$(sha256sum "$APP/$f" | cut -d' ' -f1)"
done
echo "RUNTIME_PARITY=4/4_PASS"

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$APP" "$ROOT/.venv/bin/python" \
  "$STAGE/scripts/spot_v4_publish_macro_calendar_overlay_v1.py" \
  --state-root "$STATE" --review-file "$STAGE/docs/weekly_macro/w41_reviewed_calendar_20261008.json" --publish
echo "CALENDAR_OVERLAY_PUBLISHED=PASS"
test "$(sha256sum "$STATE/macro_baseline_active.json" | awk '{print $1}')" = "$BASE_BEFORE"
test "$(sha256sum "$STATE/macro_revision_active.json" | awk '{print $1}')" = "$REV_BEFORE"
echo "FROZEN_BASELINE_AND_ACTIVE_REVISION_POINTER_UNCHANGED=PASS"

# Natural cycle only; do not restart/kill/trigger any trading service.
PRE=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
DEADLINE=$((SECONDS+900))
LAST_NOTICE=$SECONDS
while (( SECONDS < DEADLINE )); do
  START=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
  EXIT=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainExitTimestampMonotonic --value)
  ACTIVE=$(systemctl is-active spot-v4-unified-bs-v1.service || true)
  RESULT=$(systemctl show spot-v4-unified-bs-v1.service -p Result --value)
  STATUS=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStatus --value)
  if [[ "$START" -gt "$PRE" && "$ACTIVE" == inactive && "$EXIT" -gt "$START" && "$RESULT" == success && "$STATUS" == 0 ]]; then
    break
  fi
  if (( SECONDS - LAST_NOTICE >= 30 )); then
    echo "WAIT_NATURAL_BS_CYCLE=IN_PROGRESS elapsed_seconds=$SECONDS"
    LAST_NOTICE=$SECONDS
  fi
  sleep 2
done
test "$START" -gt "$PRE"
test "$EXIT" -gt "$START"
test "$RESULT" = success
test "$STATUS" = 0
echo "NATURAL_UNIFIED_BS_CYCLE=PASS"

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$APP" "$ROOT/.venv/bin/python" - "$STATE" <<'PY'
from datetime import UTC,datetime
import json,sys
from pathlib import Path
from screener_v33.spot_v4.current_macro_context_v1 import build_current_macro_context_from_state_root
root=Path(sys.argv[1])
ctx=build_current_macro_context_from_state_root(root,as_of=datetime.now(UTC))
assert ctx["status"] == "AVAILABLE", ctx.get("degraded_sources")
assert ctx["active_revision_id"] == "MW-2026-W41-R1-POST-FOMC"
assert ctx["next_event_id"] in {"DOL-INITIAL-CLAIMS-2026-10-08", "UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09"}
assert ctx["next_event_at_wib"]
assert ctx["source_complete"] is True and ctx["degraded_sources"] == []
assert ctx["decision_authority"] == ctx["ready_effect"] == ctx["execution_effect"] == "NONE"
print("M4_NEXT_EVENT="+str(ctx["next_event_id"]))
print("M4_NEXT_EVENT_AT_WIB="+str(ctx["next_event_at_wib"]))
print("M4_SOURCE_COMPLETE=PASS")
jobs=[]
for path in (root/"automation"/"due_jobs").glob("*.json"):
    row=json.loads(path.read_text())
    if row.get("event_id") in {"DOL-INITIAL-CLAIMS-2026-10-08","UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09"}:
        jobs.append(row)
assert len(jobs)==2, jobs
assert all(row["job_type"]=="M2_OFFICIAL_ACTUAL" for row in jobs)
print("M9E_OVERLAY_DUE_JOBS=2/2_PASS")
PY

for p in /api/v3/live-root /candidate /api/v2/custom-signal/feed; do
  CODE=$(curl --max-time 8 -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:8877$p")
  echo "HTTP_${p//\//_}=$CODE"
  test "$CODE" = 200
done
test "$(systemctl is-active spot-v4-unified-bs-v1.timer)" = active
test "$(systemctl is-active spot-v4-custom-signal-v1.timer)" = active

cat > "$DEP/deploy.receipt.txt" <<EOF
SPOT_V4_M9E_CALENDAR_OVERLAY_CUTOVER
DEPLOY_SHA=$SHA
STARTED_UTC=$STAMP
RUNTIME_PARITY=4/4_PASS
CALENDAR_OVERLAY_PUBLISHED=PASS
BASELINE_FROZEN=UNCHANGED
ACTIVE_REVISION=UNCHANGED
NATURAL_UNIFIED_BS_CYCLE=PASS
M9E_OVERLAY_DUE_JOBS=2/2_PASS
REACTION_AUTO=0
SERVICE_RESTART=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_MACRO_CALENDAR_OVERLAY_M9E_WAIT_OFFICIAL_ACTUAL
EOF
cp "$DEP/deploy.receipt.txt" "$STATE/m9e.calendar.deploy.receipt.txt"
trap - ERR
cat "$DEP/deploy.receipt.txt"