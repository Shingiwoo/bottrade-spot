#!/usr/bin/env bash
set -Eeuo pipefail
[[ "$(id -u)" -eq 0 ]] || { echo ROOT_REQUIRED; exit 77; }
[[ "$#" -eq 2 && "$1" =~ ^[0-9a-f]{40}$ && ( "$2" == install || "$2" == deploy ) ]] || { echo SHA_AND_MODE_REQUIRED; exit 78; }
SHA="$1"; MODE="$2"
REPO=/home/sentinelx-bot-worktrees/spot-macro-w42-offline-recovery-20261012
BASE=/home/coin_screener_v4_0_0_rc1_1
ROOT="$BASE/research/spot_v4_weekly_macro_context_v1"
STAGE=/mnt/spot/ext/tmp/spot-macro-w42-official-adapters-20261011
DS="$BASE/app/screener_v33/spot_v4/macro_event_dispatcher_v1.py"
ES="$BASE/app/screener_v33/spot_v4/macro_event_state_v1.py"
LOG=/mnt/spot/ext/tmp/spot-macro-w42-official-adapters-20261012.log
exec > >(tee -a "$LOG") 2>&1
exec 9>/run/lock/spot-macro-w42-official-adapters.lock
flock -n 9 || { echo LOCK_BUSY; exit 73; }
gitc() { git -c safe.directory="$REPO" -C "$REPO" "$@"; }
# Verified local Git commit only; never fetch or require root GitHub credentials.
gitc cat-file -e "$SHA^{commit}"
[[ "$(gitc rev-parse "$SHA:deploy/spot_macro_w42_official_actual/cutover_offline_recovery.sh")" == "$(gitc hash-object "$0")" ]] || { echo SCRIPT_GIT_MISMATCH; exit 72; }
for name in macro_event_dispatcher_v1.py macro_event_state_v1.py; do
  [[ -f "$STAGE/$name" ]] || { echo SOURCE_STAGE_MISSING; exit 71; }
  [[ "$(gitc show "$SHA:screener_v33/spot_v4/$name" | sha256sum | cut -d' ' -f1)" == "$(sha256sum "$STAGE/$name" | cut -d' ' -f1)" ]] || { echo "STAGE_NOT_GIT_EXACT=$name"; exit 71; }
done
if [[ "$MODE" == install ]]; then
  [[ "$(date -u +%Y%m%d%H%M)" -lt 202610111708 ]] || { echo TARGET_TIME_PASSED; exit 69; }
  systemd-run --unit=spot-macro-w42-official-adapters-20261012 --on-calendar='2026-10-11 17:08:00 UTC' \
    /bin/bash /mnt/spot/ext/tmp/spot-macro-w42-official-adapters-20261011.sh "$SHA" deploy
  echo FINAL_STATUS=PASS_W42_OFFICIAL_ADAPTERS_SCHEDULED
  echo TARGET=2026-10-12T00:08:00+07:00
  echo "GIT_SHA=$SHA"
  exit 0
fi
[[ "$(date -u +%Y%m%d%H%M)" -ge 202610111700 ]] || { echo EARLY_DEPLOY_BLOCK; exit 68; }
BASELINE="$("$BASE/.venv/bin/python" -c 'import json,sys;print(json.load(open(sys.argv[1]))["baseline_id"])' "$ROOT/macro_baseline_active.json")"
[[ "$BASELINE" == MW-2026-W42-CANARY-v1 ]] || { echo "W42_NOT_ACTIVE=$BASELINE"; exit 67; }
grep -Fqx 'FINAL_STATUS=PASS_W42_BASELINE_ACTIVE' /mnt/spot/ext/tmp/spot-macro-w42-rollover-20261012.log || { echo W42_ROLLOVER_RECEIPT_MISSING; exit 66; }
[[ "$(sha256sum "$DS" | cut -d' ' -f1)" == 'd16256441ae97ae3199f507c74b21d7c8d4376a1265e0b47db5f6630e8e42dc3' ]] || { echo DISPATCHER_DRIFT_ABORT; exit 65; }
[[ "$(sha256sum "$ES" | cut -d' ' -f1)" == '136f942ad442c2e2ccbfbc9525d36c3517dcd10e6d75612daab130504b6b4d57' ]] || { echo EVENT_STATE_DRIFT_ABORT; exit 65; }
for unit in fresh-rotation-web.service spot-v4-unified-bs-v1.timer spot-v4-canonical-signal-dev-paper-v1.timer; do
 [[ "$(systemctl is-active "$unit")" == active ]]
done
curl -fsS -m 8 http://127.0.0.1:8877/health >/dev/null
BACKUP="/mnt/spot/ext/tmp/spot-macro-w42-adapters-backup-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$BACKUP"
cp -a "$DS" "$BACKUP/dispatcher.py"
cp -a "$ES" "$BACKUP/event_state.py"
DID_DS=0; DID_ES=0
rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  if [[ "$DID_DS" == 1 ]]; then cp -a "$BACKUP/dispatcher.py" "$DS.rollback"; mv -Tf "$DS.rollback" "$DS"; fi
  if [[ "$DID_ES" == 1 ]]; then cp -a "$BACKUP/event_state.py" "$ES.rollback"; mv -Tf "$ES.rollback" "$ES"; fi
  echo "FINAL_STATUS=ROLLBACK_W42_ADAPTERS code=$rc"
  exit "$rc"
}
trap rollback ERR INT TERM
for name in macro_event_dispatcher_v1.py macro_event_state_v1.py; do
 file="$BASE/app/screener_v33/spot_v4/$name"
 cp -a "$STAGE/$name" "$file.next"
 chown --reference="$file" "$file.next"
 chmod --reference="$file" "$file.next"
 mv -Tf "$file.next" "$file"
 if [[ "$name" == macro_event_dispatcher_v1.py ]]; then DID_DS=1; else DID_ES=1; fi
done
PYTHONPATH="$BASE/app" "$BASE/.venv/bin/python" - "$ROOT" <<'PY'
from pathlib import Path
import sys,json
from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
from screener_v33.spot_v4.macro_baseline_v1 import validate_baseline
r=Path(sys.argv[1])
b=json.loads((r/"latest_baseline.json").read_text())
validate_baseline(b,require_content_hash=True)
assert b["baseline_id"]=="MW-2026-W42-CANARY-v1"
assert sum(_approved_m2_adapter(e) for e in b["scheduled_events"])==3
print("W42_M2_ADAPTERS=3_OF_6")
PY
curl -fsS -m 8 http://127.0.0.1:8877/health >/dev/null
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
trap - ERR INT TERM
echo FINAL_STATUS=PASS_W42_OFFICIAL_ADAPTERS_DEPLOYED
echo "GIT_SHA=$SHA"
echo "BACKUP=$BACKUP"
echo NO_TRADING_AUTHORITY_CHANGE=YES
