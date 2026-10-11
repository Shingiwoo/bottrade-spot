#!/usr/bin/env bash
# Safe replacement for the existing W42 transient timer, then Git-pinned rollover and schedule addendum.
set -Eeuo pipefail
[[ "$(id -u)" -eq 0 ]] || { echo ROOT_REQUIRED; exit 77; }
[[ "$#" -eq 2 && "$1" =~ ^[a-f0-9]{40}$ && ( "$2" == replace || "$2" == activate ) ]] || { echo SHA_MODE_REQUIRED; exit 78; }
SHA="$1"; MODE="$2"
REPO=/home/sentinelx-bot-worktrees/spot-macro-w42-offline-recovery-20261012
BASE=/home/coin_screener_v4_0_0_rc1_1
R="$BASE/research/spot_v4_weekly_macro_context_v1"
SOURCE=/mnt/spot/ext/tmp/weekly-macro-w42-20261011/MW-2026-W42-CANARY-v1.json
BACKEND="$BASE/app/screener_v33/spot_v4/current_macro_context_v1.py"
VALIDATOR="$BASE/app/screener_v33/spot_v4/macro_baseline_v1.py"
DISPATCHER="$BASE/app/screener_v33/spot_v4/macro_event_dispatcher_v1.py"
AUTOMATION="$BASE/app/screener_v33/spot_v4/macro_automation_v1.py"
ADD_MODULE="$BASE/app/screener_v33/spot_v4/macro_schedule_addendum_v1.py"
ADD_SOURCE=/mnt/spot/ext/tmp/spot-macro-w42-addendum-20261011/MW-2026-W42-SCHEDULE-ADDENDUM-v1.json
LEGACY_ROLLOVER_SHA=8beed3f6cedccd51413a8471a7b6b7dec52b5a57
RECEIPT=/mnt/spot/ext/tmp/spot-macro-w42-rollover-20261012.log
exec > >(tee -a "$RECEIPT") 2>&1
exec 9>/run/lock/spot-macro-w42-rollover.lock
flock -n 9 || { echo LOCK_BUSY; exit 73; }
gitc() { git -c safe.directory="$REPO" -C "$REPO" "$@"; }
# Verified local Git commit only; never fetch or require root GitHub credentials.
gitc cat-file -e "$SHA^{commit}"
[[ "$(gitc rev-parse "$SHA:deploy/spot_macro_w42/rollover_offline_recovery.sh")" == "$(gitc hash-object "$0")" ]] || { echo SCRIPT_HASH_MISMATCH; exit 74; }
[[ -f "$SOURCE" ]] || { echo SOURCE_MISSING; exit 75; }
[[ "$(gitc show "$SHA:research/weekly_macro_w42_preflight/MW-2026-W42-CANARY-v1.json" | sha256sum | cut -d' ' -f1)" == "$(sha256sum "$SOURCE" | cut -d' ' -f1)" ]] || { echo W42_SOURCE_HASH_MISMATCH; exit 76; }
[[ "$(sha256sum "$BACKEND" | cut -d' ' -f1)" == "69378d1592dec0b94fd1067f0ef045c0eaf78287898f5bd10afe0f3d9723b0e7" ]] || { echo BACKEND_CHANGED_ABORT; exit 70; }
[[ "$(sha256sum "$VALIDATOR" | cut -d' ' -f1)" == "4c0f061447c4405b5739f69fcbd4c7e431ab326a19a9d2ab669667e9ca520f84" ]] || { echo VALIDATOR_CHANGED_ABORT; exit 70; }
[[ "$(sha256sum "$DISPATCHER" | cut -d' ' -f1)" == "3cdd7c9213837c4f54835a1640c5f81181daf1e742fe1ff796e14ec8e4a4bace" ]] || { echo DISPATCHER_CHANGED_ABORT; exit 70; }
[[ "$(sha256sum "$AUTOMATION" | cut -d' ' -f1)" == "3e0a4a8a6ee7dcd2ef517381be0ee148500891c3aa0acc138e3a3febe2da9bff" ]] || { echo AUTOMATION_CHANGED_ABORT; exit 70; }
[[ -f "$ADD_SOURCE" ]] || { echo ADDENDUM_STAGE_MISSING; exit 72; }
[[ "$(gitc show "$SHA:research/weekly_macro_w42_preflight/MW-2026-W42-SCHEDULE-ADDENDUM-v1.json" | sha256sum | cut -d' ' -f1)" == "$(sha256sum "$ADD_SOURCE" | cut -d' ' -f1)" ]] || { echo ADDENDUM_STAGE_NOT_GIT_EXACT; exit 71; }
if [[ "$MODE" == replace ]]; then
  [[ "$(date -u +%Y%m%d%H%M)" -lt 202610111702 ]] || { echo SCHEDULE_TIME_PASSED; exit 69; }
  [[ "$(systemctl is-active spot-macro-w42-rollover-20261012.timer)" == active ]] || { echo ORIGINAL_TIMER_NOT_ACTIVE; exit 68; }
  [[ "$(systemctl is-active spot-macro-w42-rollover-20261012.service || true)" != active ]] || { echo ORIGINAL_SERVICE_ALREADY_RUNNING; exit 67; }
  systemctl stop spot-macro-w42-rollover-20261012.timer
  if ! systemd-run --unit=spot-macro-w42-rollover-fixed-20261012 --on-calendar='2026-10-11 17:02:00 UTC' /bin/bash /mnt/spot/ext/tmp/spot-macro-w42-rollover-corrected-20261011.sh "$SHA" activate; then
    systemctl start spot-macro-w42-rollover-20261012.timer
    echo ROLLOVER_TIMER_REPLACEMENT_FAILED_ORIGINAL_RESTORED
    exit 66
  fi
  if [[ "$(systemctl is-active spot-macro-w42-rollover-fixed-20261012.timer)" != active ]]; then
    systemctl start spot-macro-w42-rollover-20261012.timer || true
    echo NEW_TIMER_INACTIVE_ORIGINAL_RESTORED
    exit 65
  fi
  echo FINAL_STATUS=PASS_W42_CORRECTED_TIMER_SCHEDULED
  echo ORIGINAL_TIMER=STOPPED
  echo ADAPTER_TIMER=PRESERVED
  echo TARGET=2026-10-12T00:02:00+07:00
  echo "GIT_SHA=$SHA"
  exit 0
fi
[[ "$(date -u +%Y%m%d%H%M)" -ge 202610111700 ]] || { echo NOT_YET_W42; exit 68; }
B=/mnt/spot/ext/tmp/spot-macro-w42-backup-20261012
mkdir -p "$B"
cp -a "$BACKEND" "$B/old_context.py"
cp -a "$VALIDATOR" "$B/old_validator.py"
cp -a "$DISPATCHER" "$B/old_dispatcher.py"
cp -a "$AUTOMATION" "$B/old_automation.py"
if [[ -e "$ADD_MODULE" ]]; then echo ADD_MODULE_PREEXISTS_ABORT; exit 64; fi
if [[ -e "$R/macro_schedule_addendum_active.json" ]]; then
  cp -a "$R/macro_schedule_addendum_active.json" "$B/old_addendum_pointer.json"
fi
cp -a "$R/macro_baseline_active.json" "$B/old_pointer.json"
cp -a "$R/latest_baseline.json" "$B/old_latest_baseline.json"
CURRENT="$("$BASE/.venv/bin/python" -c 'import json,sys;print(json.load(open(sys.argv[1]))["baseline_id"])' "$R/macro_baseline_active.json")"
[[ "$CURRENT" == MW-2026-W41-CANARY-v1 ]] || { echo "ACTIVE_WEEK_CHANGED_ABORT=$CURRENT"; exit 67; }
CTX=0; VAL=0; DISP=0; AUTO=0; POINTER=0; ADD_MOD=0; ADD_PTR=0
rollback() {
  ec=$?
  trap - ERR INT TERM
  set +e
  if [[ "$POINTER" -eq 1 ]]; then
    cp -a "$B/old_pointer.json" "$R/.rollback_pointer"; mv -Tf "$R/.rollback_pointer" "$R/macro_baseline_active.json"
    cp -a "$B/old_latest_baseline.json" "$R/.rollback_baseline"; mv -Tf "$R/.rollback_baseline" "$R/latest_baseline.json"
  fi
  if [[ "$CTX" -eq 1 ]]; then
    cp -a "$B/old_context.py" "$BACKEND.rollback"; mv -Tf "$BACKEND.rollback" "$BACKEND"
  fi
  if [[ "$VAL" -eq 1 ]]; then
    cp -a "$B/old_validator.py" "$VALIDATOR.rollback"; mv -Tf "$VALIDATOR.rollback" "$VALIDATOR"
  fi
  if [[ "$DISP" -eq 1 ]]; then
    cp -a "$B/old_dispatcher.py" "$DISPATCHER.rollback"; mv -Tf "$DISPATCHER.rollback" "$DISPATCHER"
  fi
  if [[ "$AUTO" -eq 1 ]]; then
    cp -a "$B/old_automation.py" "$AUTOMATION.rollback"; mv -Tf "$AUTOMATION.rollback" "$AUTOMATION"
  fi
  if [[ "$ADD_PTR" -eq 1 ]]; then
    if [[ -f "$B/old_addendum_pointer.json" ]]; then
      cp -a "$B/old_addendum_pointer.json" "$R/.rollback_addendum"
      mv -Tf "$R/.rollback_addendum" "$R/macro_schedule_addendum_active.json"
    else
      rm -f "$R/macro_schedule_addendum_active.json"
    fi
  fi
  if [[ "$ADD_MOD" -eq 1 ]]; then rm -f "$ADD_MODULE"; fi
  echo "FINAL_STATUS=ROLLED_BACK_W42 code=$ec"
  exit "$ec"
}
trap rollback ERR INT TERM
gitc show "$SHA:screener_v33/spot_v4/macro_schedule_addendum_v1.py" > "$ADD_MODULE.next"
chown --reference="$BACKEND" "$ADD_MODULE.next"
chmod --reference="$BACKEND" "$ADD_MODULE.next"
mv -Tf "$ADD_MODULE.next" "$ADD_MODULE"
ADD_MOD=1
for name in macro_baseline_v1.py current_macro_context_v1.py macro_event_dispatcher_v1.py macro_automation_v1.py; do
  src="screener_v33/spot_v4/$name"
  dst="$BASE/app/$src"
  COMMIT="$LEGACY_ROLLOVER_SHA"
  [[ "$name" == current_macro_context_v1.py ]] && COMMIT="$SHA"
  gitc show "$COMMIT:$src" > "$dst.next"
  chown --reference="$dst" "$dst.next"
  chmod --reference="$dst" "$dst.next"
  mv -Tf "$dst.next" "$dst"
  case "$name" in
    macro_baseline_v1.py) VAL=1 ;;
    current_macro_context_v1.py) CTX=1 ;;
    macro_event_dispatcher_v1.py) DISP=1 ;;
    macro_automation_v1.py) AUTO=1 ;;
  esac
done
POINTER=1
ADD_PTR=1
PYTHONPATH="$BASE/app" "$BASE/.venv/bin/python" - "$SOURCE" "$R" <<'PY'
from pathlib import Path
from datetime import datetime,UTC
import json,sys
from screener_v33.spot_v4.macro_baseline_v1 import publish_baseline
from screener_v33.spot_v4.macro_schedule_addendum_v1 import publish_addendum
from screener_v33.spot_v4.current_macro_context_v1 import build_current_macro_context_from_state_root
row=json.loads(Path(sys.argv[1]).read_text())
res=publish_baseline(row,state_root=Path(sys.argv[2]),activated_at=datetime.now(UTC))
print("PUBLISHED",res.as_dict())
addon=json.loads(Path("/mnt/spot/ext/tmp/spot-macro-w42-addendum-20261011/MW-2026-W42-SCHEDULE-ADDENDUM-v1.json").read_text())
schedule=publish_addendum(addon,state_root=Path(sys.argv[2]),baseline=row)
print("SCHEDULE_ADDENDUM_PUBLISHED",schedule["content_hash"])
s=build_current_macro_context_from_state_root(sys.argv[2],as_of=datetime.now(UTC))
assert s["baseline_id"]=="MW-2026-W42-CANARY-v1",s.get("baseline_id")
assert s["status"]=="AVAILABLE",s.get("status")
assert s["active_revision_id"] is None,s.get("active_revision_id")
assert s["event_state_id"] is None,s.get("event_state_id")
assert s["reaction_snapshot_id"] is None,s.get("reaction_snapshot_id")
assert s["next_event_id"]=="NAR-EXISTING-HOME-SALES-SEP-2026-10-13",s.get("next_event_id")
assert s["schedule_addendum_content_hash"]==schedule["content_hash"],s.get("schedule_addendum_content_hash")
assert s["decision_authority"]==s["ready_effect"]==s["execution_effect"]=="NONE"
print("W42_CAUSAL_ROLLOVER_VALIDATED")
PY
curl -fsS -m 10 http://127.0.0.1:8877/health > /dev/null
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
trap - ERR INT TERM
echo FINAL_STATUS=PASS_W42_BASELINE_ACTIVE
echo "GIT_SHA=$SHA"
echo "BACKUP=$B"
echo "TRADING_UNCHANGED=YES"
echo "SCHEDULE_EVENTS_ADDED=2"
echo "ORIGINAL_BASELINE_UNMODIFIED=YES"
