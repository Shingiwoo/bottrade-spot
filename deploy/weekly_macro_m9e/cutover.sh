#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ROOT_REQUIRED=YES"
  exit 77
fi
if [[ $# -ne 1 || ! "$1" =~ ^[0-9a-f]{40}$ ]]; then
  echo "USAGE: sudo bash $0 <exact-40-char-merge-sha>"
  exit 64
fi

SHA="$1"
REPO=/home/bottrade-spot-sync
R=/home/coin_screener_v4_0_0_rc1_1
APP="$R/app"
ENV_FILE=/etc/bottrade-spot/spot-v4-unified-bs.env
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
DEP="$R/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9E-${SHA:0:8}-$STAMP"
STAGE="$DEP/stage"
BACKUP="$DEP/backup"
mkdir -p "$STAGE/screener_v33/spot_v4" "$BACKUP/screener_v33/spot_v4" "$BACKUP/etc"

echo "SPOT_V4_WEEKLY_MACRO_M9E_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"

git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"
for f in   screener_v33/spot_v4/macro_event_dispatcher_v1.py   screener_v33/spot_v4/macro_automation_v1.py
do
  git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$f" > "$STAGE/$f"
done
python3 -m py_compile   "$STAGE/screener_v33/spot_v4/macro_event_dispatcher_v1.py"   "$STAGE/screener_v33/spot_v4/macro_automation_v1.py"
echo "EXACT_SHA_SOURCE=PASS"
echo "PY_COMPILE=PASS"

cp -a "$APP/screener_v33/spot_v4/macro_automation_v1.py" "$BACKUP/screener_v33/spot_v4/macro_automation_v1.py"
if [[ -f "$APP/screener_v33/spot_v4/macro_event_dispatcher_v1.py" ]]; then
  cp -a "$APP/screener_v33/spot_v4/macro_event_dispatcher_v1.py" "$BACKUP/screener_v33/spot_v4/macro_event_dispatcher_v1.py"
  echo EXISTING_EVENT_DISPATCHER=YES > "$BACKUP/event_dispatcher.state"
else
  echo EXISTING_EVENT_DISPATCHER=NO > "$BACKUP/event_dispatcher.state"
fi
cp -a "$ENV_FILE" "$BACKUP/etc/spot-v4-unified-bs.env"

rollback() {
  set +e
  cp -a "$BACKUP/screener_v33/spot_v4/macro_automation_v1.py" "$APP/screener_v33/spot_v4/macro_automation_v1.py"
  if grep -q '=YES' "$BACKUP/event_dispatcher.state"; then
    cp -a "$BACKUP/screener_v33/spot_v4/macro_event_dispatcher_v1.py" "$APP/screener_v33/spot_v4/macro_event_dispatcher_v1.py"
  else
    rm -f "$APP/screener_v33/spot_v4/macro_event_dispatcher_v1.py"
  fi
  cp -a "$BACKUP/etc/spot-v4-unified-bs.env" "$ENV_FILE"
  echo "ROLLBACK_M9E=PASS"
}
trap 'echo "CUTOVER_FAILED=YES"; rollback' ERR

install -m 0644 "$STAGE/screener_v33/spot_v4/macro_event_dispatcher_v1.py" "$APP/screener_v33/spot_v4/macro_event_dispatcher_v1.py"
install -m 0644 "$STAGE/screener_v33/spot_v4/macro_automation_v1.py" "$APP/screener_v33/spot_v4/macro_automation_v1.py"

for f in macro_event_dispatcher_v1.py macro_automation_v1.py; do
  test "$(sha256sum "$STAGE/screener_v33/spot_v4/$f" | awk '{print $1}')" =        "$(sha256sum "$APP/screener_v33/spot_v4/$f" | awk '{print $1}')"
done
echo "RUNTIME_PARITY=2/2 PASS"

python3 - "$ENV_FILE" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
lines=p.read_text().splitlines()
wanted={
 "SPOT_V4_MACRO_AUTOMATION_ENABLED":"1",
 "SPOT_V4_MACRO_EVENT_AUTO":"1",
 "SPOT_V4_MACRO_WEEKLY_AUTO":"0",
 "SPOT_V4_MACRO_REACTION_AUTO":"0",
 "SPOT_V4_MACRO_REFORECAST_AUTO":"0",
 "SPOT_V4_MACRO_POSTWEEK_AUTO":"0",
 "SPOT_V4_MACRO_AUTO_PUBLISH":"0",
}
out=[]
seen=set()
for line in lines:
    if "=" in line and not line.lstrip().startswith("#"):
        key=line.split("=",1)[0].strip()
        if key in wanted:
            out.append(f"{key}={wanted[key]}")
            seen.add(key)
            continue
    out.append(line)
for key,val in wanted.items():
    if key not in seen:
        out.append(f"{key}={val}")
p.write_text("\n".join(out)+"\n")
PY

echo "M9_FLAGS_AFTER:"
grep '^SPOT_V4_MACRO_' "$ENV_FILE" | sort || true

PRE=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
# Unified BS can take >5 minutes per natural cycle. If cutover begins mid-cycle,
# wait for the first *subsequent completed* run instead of false rollback at 7m.
# The 15-minute bound allows the in-flight cycle + the next full run.
DEADLINE=$((SECONDS+900))
LAST_WAIT_NOTICE=$SECONDS
while [[ "$SECONDS" -lt "$DEADLINE" ]]; do
  START=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStartTimestampMonotonic --value)
  EXIT=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainExitTimestampMonotonic --value)
  ACTIVE=$(systemctl is-active spot-v4-unified-bs-v1.service || true)
  RESULT=$(systemctl show spot-v4-unified-bs-v1.service -p Result --value)
  STATUS=$(systemctl show spot-v4-unified-bs-v1.service -p ExecMainStatus --value)
  if [[ "$START" -gt "$PRE" && "$ACTIVE" == inactive && "$EXIT" -gt "$START" && "$RESULT" == success && "$STATUS" == 0 ]]; then
    break
  fi
  if (( SECONDS - LAST_WAIT_NOTICE >= 30 )); then
    echo "WAIT_NATURAL_UNIFIED_BS_CYCLE=IN_PROGRESS elapsed=${SECONDS}s active=$ACTIVE result=$RESULT"
    LAST_WAIT_NOTICE=$SECONDS
  fi
  sleep 2
done
test "$START" -gt "$PRE"
test "$RESULT" = success
test "$STATUS" = 0
echo "NATURAL_UNIFIED_BS_CYCLE=PASS"

S="$R/research/spot_v4_weekly_macro_context_v1"
python3 - "$S" <<'PY'
import json,sys
from pathlib import Path
root=Path(sys.argv[1])
state=json.load(open(root/"automation"/"latest_automation_state.json"))
print("AUTOMATION_STATUS="+str(state.get("status")))
print("EVENT_WORK_STATUS="+str(state.get("event_work_status")))
flags=state.get("feature_flags") or {}
assert flags.get("SPOT_V4_MACRO_AUTOMATION_ENABLED") is True
assert flags.get("SPOT_V4_MACRO_EVENT_AUTO") is True
for key in (
 "SPOT_V4_MACRO_WEEKLY_AUTO",
 "SPOT_V4_MACRO_REACTION_AUTO",
 "SPOT_V4_MACRO_REFORECAST_AUTO",
 "SPOT_V4_MACRO_POSTWEEK_AUTO",
 "SPOT_V4_MACRO_AUTO_PUBLISH",
):
    assert flags.get(key) is False

jobs=[]
for p in (root/"automation"/"due_jobs").glob("*.json"):
    d=json.load(open(p))
    if d.get("job_type")=="M2_OFFICIAL_ACTUAL" and d.get("week_id")=="2026-10-05/2026-10-11":
        jobs.append(d)
print("M9E_DUE_JOB_COUNT="+str(len(jobs)))
for d in sorted(jobs,key=lambda x:x["due_at"]):
    print("M9E_JOB="+str(d["event_id"])+"|"+str(d["due_at"])+"|"+str(d["job_id"]))
assert {d["event_id"] for d in jobs} >= {
 "BEA-TRADE-2026-10-06",
 "FED-FOMC-MINUTES-2026-10-07",
}
assert all(d.get("decision_authority")=="NONE" for d in jobs)
run=json.load(open(root/"automation"/"latest_weekly_run.json"))
assert int(run.get("network_call_count") or 0)==0
print("PRE_T0_NETWORK_CALL_COUNT=0")
print("PRE_T0_EXTERNAL_WORK_EXECUTED="+str(run.get("external_work_executed")))
PY

for p in /api/v3/live-root /candidate /api/v2/custom-signal/feed; do
  c=$(curl -sS --max-time 8 -o /dev/null -w '%{http_code}' "http://127.0.0.1:8877$p")
  echo "HTTP_${p//\//_}=$c"
  test "$c" = 200
done

test "$(systemctl is-active spot-v4-unified-bs-v1.timer)" = active
test "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" = enabled
test "$(systemctl is-active spot-v4-custom-signal-v1.timer)" = active
test "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" = enabled
test "$(systemctl is-active spot-v4-macro-context-shadow-v1.timer 2>/dev/null || true)" != active

cat > "$DEP/deploy.receipt.txt" <<EOF
SPOT_V4_WEEKLY_MACRO_M9E_CONTROLLED_ACTIVATION
DEPLOY_SHA=$SHA
UTC=$STAMP
RUNTIME_PARITY=2/2_PASS
AUTOMATION_ENABLED=1
EVENT_AUTO=1
WEEKLY_AUTO=0
REACTION_AUTO=0
REFORECAST_AUTO=0
POSTWEEK_AUTO=0
AUTO_PUBLISH=0
NATURAL_UNIFIED_BS_CYCLE=PASS
PRE_T0_NETWORK_CALL_COUNT=0
NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
LEGACY_MACRO_SHADOW_ACTIVE=NO
FINAL_STATUS=PASS_MACRO_M9E_ACTIVE_WAIT_REAL_EVENT
EOF
cp "$DEP/deploy.receipt.txt" "$S/m9e.deploy.receipt.txt"
trap - ERR
echo "RECEIPT=$DEP/deploy.receipt.txt"
cat "$DEP/deploy.receipt.txt"
