#!/usr/bin/env bash
# One-time recovery after W42 and M2 timers failed due to root Git fetch auth.
set -Eeuo pipefail
[[ "$(id -u)" -eq 0 ]] || { echo ROOT_REQUIRED; exit 77; }
[[ "$#" -eq 1 && "$1" =~ ^[0-9a-f]{40}$ ]] || { echo EXACT_COMMIT_SHA_REQUIRED; exit 78; }
SHA="$1"
REPO=/home/sentinelx-bot-worktrees/spot-macro-w42-offline-recovery-20261012
BASE=/home/coin_screener_v4_0_0_rc1_1
ROOT="$BASE/research/spot_v4_weekly_macro_context_v1"
ROLL=/mnt/spot/ext/tmp/spot-macro-w42-rollover-offline-recovery-20261012.sh
ADAPT=/mnt/spot/ext/tmp/spot-macro-w42-adapters-offline-recovery-20261012.sh
RECEIPT=/mnt/spot/ext/tmp/spot-macro-w42-offline-recovery-20261012.log
exec > >(tee -a "$RECEIPT") 2>&1
exec 9>/run/lock/spot-macro-w42-offline-recovery.lock
flock -n 9 || { echo RECOVERY_LOCK_BUSY; exit 73; }
gitc() { git -c safe.directory="$REPO" -C "$REPO" "$@"; }
# Never fetch. The signed-off exact SHA blob is the security invariant.
gitc cat-file -e "$SHA^{commit}"
for item in "deploy/spot_macro_w42/recover_w42_offline.sh:$0" \
   "deploy/spot_macro_w42/rollover_offline_recovery.sh:$ROLL" \
   "deploy/spot_macro_w42_official_actual/cutover_offline_recovery.sh:$ADAPT"; do
  FILE_IN_GIT="$(printf '%s' "$item" | cut -d: -f1)"
  STAGED="$(printf '%s' "$item" | cut -d: -f2-)"
  [[ "$(gitc rev-parse "$SHA:$FILE_IN_GIT")" == "$(gitc hash-object "$STAGED")" ]] ||
    { echo "GIT_SCRIPT_BLOB_MISMATCH=$FILE_IN_GIT"; exit 72; }
done
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]] || { echo WEB_DOWN_ABORT; exit 70; }
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]] || { echo BS_TIMER_DOWN_ABORT; exit 70; }
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]] || { echo PAPER_TIMER_DOWN_ABORT; exit 70; }
curl -fsS -m 8 http://127.0.0.1:8877/health >/dev/null
OLD_LOG=/mnt/spot/ext/tmp/spot-macro-w42-rollover-20261012.log
ADAPTER_LOG=/mnt/spot/ext/tmp/spot-macro-w42-official-adapters-20261012.log
CURRENT="$("$BASE/.venv/bin/python" -c 'import json,sys;print(json.load(open(sys.argv[1]))["baseline_id"])' "$ROOT/macro_baseline_active.json")"
case "$CURRENT" in
  MW-2026-W41-CANARY-v1)
    echo 'RECOVERY_STEP_1=ROLLOVER_W42'
    if ! bash "$ROLL" "$SHA" activate; then
       echo 'FINAL_STATUS=FAIL_W42_RECOVERY_ROLLOVER'
       echo "W41_POINTER_RESTORED_CHECK_REQUIRED=$ROOT/macro_baseline_active.json"
       exit 1
    fi
    ;;
  MW-2026-W42-CANARY-v1)
    if ! grep -Fqx 'FINAL_STATUS=PASS_W42_BASELINE_ACTIVE' "$OLD_LOG"; then
      echo 'W42_POINTER_PRESENT_BUT_ROLLOVER_RECEIPT_MISSING_ABORT'
      exit 69
    fi
    echo 'RECOVERY_STEP_1=ALREADY_ACTIVE'
    ;;
  *) echo "UNEXPECTED_ACTIVE_BASELINE_ABORT=$CURRENT"; exit 68 ;;
esac
[[ "$("$BASE/.venv/bin/python" -c 'import json,sys;print(json.load(open(sys.argv[1]))["baseline_id"])' "$ROOT/macro_baseline_active.json")" == MW-2026-W42-CANARY-v1 ]] ||
  { echo W42_ROLLOVER_POINTER_MISSING; exit 67; }
grep -Fqx 'FINAL_STATUS=PASS_W42_BASELINE_ACTIVE' "$OLD_LOG" ||
  { echo W42_ROLLOVER_RECEIPT_MISSING; exit 66; }
echo 'RECOVERY_STEP_2=OFFICIAL_M2_ADAPTERS'
if ! bash "$ADAPT" "$SHA" deploy; then
  echo FINAL_STATUS=PARTIAL_W42_ACTIVE_ADAPTERS_FAILED
  echo 'W42_BASELINE_RETAINED=YES'
  exit 2
fi
grep -Fqx 'FINAL_STATUS=PASS_W42_OFFICIAL_ADAPTERS_DEPLOYED' "$ADAPTER_LOG" ||
  { echo ADAPTER_RECEIPT_MISSING; exit 65; }
curl -fsS -m 10 http://127.0.0.1:8877/health >/dev/null
curl -fsS -m 15 http://127.0.0.1:8877/api/v3/live-root >/dev/null
for UNIT in fresh-rotation-web.service spot-v4-unified-bs-v1.timer spot-v4-canonical-signal-dev-paper-v1.timer; do
 [[ "$(systemctl is-active "$UNIT")" == active ]] || { echo "POSTCHECK_DOWN=$UNIT"; exit 64; }
done
echo 'FINAL_STATUS=PASS_W42_OFFLINE_RECOVERY'
echo "GIT_SHA=$SHA"
echo 'BASELINE=W42'
echo 'M2_ADAPTERS=DEPLOYED'
echo 'W41_HISTORY_PRESERVED=YES'
echo 'BS_PAPER_TRADING_UNCHANGED=YES'
echo "RECEIPT=$RECEIPT"
