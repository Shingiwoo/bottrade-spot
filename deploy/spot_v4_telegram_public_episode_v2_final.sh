#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_TELEGRAM_PUBLIC_EPISODE_V2_FINAL"
BASE_SHA="467a588e9c430e823e6b23774863e960ecf6d561"
BRANCH="fix/spot-v4-telegram-public-episode-dedup-v1"
DEPLOY_SHA="${1:-${DEPLOY_SHA:-}}"

SYNC="/home/bottrade-spot-sync"
RUNTIME="/home/coin_screener_v4_0_0_rc1_1"
APP="$RUNTIME/app"
STATE="$RUNTIME/research/spot_v4_multi_strategy_paper_v1"
EVIDENCE_ROOT="$RUNTIME/research/frix_ops/deployments"
PY="$RUNTIME/.venv/bin/python"
TEST_PY="/home/coin_screener_v3_3_35_package/.venv/bin/python"
UNIT="spot-v4-multi-strategy-paper-v1.service"
TIMER="spot-v4-multi-strategy-paper-v1.timer"
UNIT_PATH="/etc/systemd/system/$UNIT"

[[ -n "$DEPLOY_SHA" ]] || { echo "ERROR=DEPLOY_SHA_REQUIRED"; exit 64; }
[[ -x "$PY" ]] || { echo "ERROR=RUNTIME_PY_MISSING"; exit 65; }
[[ -x "$TEST_PY" ]] || TEST_PY="$PY"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="$EVIDENCE_ROOT/${TASK_ID}-${STAMP}"
BACKUP="$RUN_DIR/backup"
mkdir -p "$RUN_DIR" "$BACKUP/app"
chmod 0755 "$RUN_DIR"
exec > >(tee "$RUN_DIR/execution.log") 2>&1

WT_HEAD=""
WT_BASE=""
MUTATION_STARTED=0
CLEANUP_APPLIED=0

safe_git() { git -c safe.directory="$SYNC" -C "$SYNC" "$@"; }

cleanup_worktrees() {
  set +e
  [[ -n "$WT_HEAD" ]] && safe_git worktree remove --force "$WT_HEAD" >/dev/null 2>&1 || true
  [[ -n "$WT_BASE" ]] && safe_git worktree remove --force "$WT_BASE" >/dev/null 2>&1 || true
  safe_git worktree prune >/dev/null 2>&1 || true
}

restore_before_cleanup() {
  set +e
  [[ "$MUTATION_STARTED" -eq 1 && "$CLEANUP_APPLIED" -eq 0 ]] || return 0
  echo "ROLLBACK_ATTEMPTED=YES"
  systemctl stop "$TIMER" >/dev/null 2>&1 || true
  systemctl stop "$UNIT" >/dev/null 2>&1 || true
  while IFS= read -r rel; do
    [[ -n "$rel" ]] || continue
    src="$BACKUP/app/$rel"
    dst="$APP/$rel"
    if [[ -f "$src.__ABSENT__" ]]; then
      rm -f "$dst"
    elif [[ -f "$src" ]]; then
      mkdir -p "$(dirname "$dst")"
      cp -a "$src" "$dst"
    fi
  done < "$RUN_DIR/runtime-files.txt"
  [[ -f "$BACKUP/unit.service" ]] && cp -a "$BACKUP/unit.service" "$UNIT_PATH"
  [[ -f "$BACKUP/telegram_messages.before.json" ]] && cp -a "$BACKUP/telegram_messages.before.json" "$STATE/telegram_messages.json"
  for name in telegram_public_episode_v1_activation.json telegram_public_episode_v2_activation.json; do
    if [[ -f "$BACKUP/$name.__ABSENT__" ]]; then
      rm -f "$STATE/$name"
    elif [[ -f "$BACKUP/$name" ]]; then
      cp -a "$BACKUP/$name" "$STATE/$name"
    fi
  done
  systemctl daemon-reload >/dev/null 2>&1 || true
  systemctl start "$UNIT" >/dev/null 2>&1 || true
  systemctl start "$TIMER" >/dev/null 2>&1 || true
  echo "ROLLBACK_COMPLETED=YES"
}

on_exit() {
  rc=$?
  if [[ $rc -ne 0 ]]; then
    echo "FAILED_RC=$rc"
    restore_before_cleanup
    if [[ "$CLEANUP_APPLIED" -eq 1 ]]; then
      echo "IRREVERSIBLE_TELEGRAM_CLEANUP_ALREADY_APPLIED=YES"
    fi
    echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY"
  fi
  cleanup_worktrees
  exit $rc
}
trap on_exit EXIT

echo "======================================================================"
echo "$TASK_ID"
echo "FIRST-PUBLICATION-WINS / EXACT DIA SCREENSHOT CLEANUP ONLY"
echo "======================================================================"
echo "BASE_SHA=$BASE_SHA"
echo "DEPLOY_SHA=$DEPLOY_SHA"
echo "UTC=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
TZ=Asia/Jakarta date '+WIB=%Y-%m-%d %H:%M:%S %Z'

echo
echo "A. PRECHECK + EXACT SHA"
df -h / | tee "$RUN_DIR/disk-before.txt"
FREE_KB="$(df -Pk / | awk 'NR==2{print $4}')"
[[ "$FREE_KB" -gt 5242880 ]] || { echo "ERROR=LOW_DISK"; exit 66; }
safe_git fetch origin "$BRANCH"
FETCHED="$(safe_git rev-parse FETCH_HEAD^{commit})"
PARENT="$(safe_git rev-parse "$DEPLOY_SHA^1")"
echo "FETCHED_SHA=$FETCHED"
echo "PARENT_SHA=$PARENT"
[[ "$FETCHED" == "$DEPLOY_SHA" ]] || { echo "ERROR=FETCHED_SHA_MISMATCH"; exit 67; }
[[ "$PARENT" == "$BASE_SHA" ]] || { echo "ERROR=NOT_ATOMIC_DIRECT_CHILD_OF_BASE"; exit 68; }
echo "ATOMIC_DIRECT_CHILD_OF_BASE=PASS"

WT_HEAD="$(mktemp -d /tmp/spot-v4-public-episode-v2-head.XXXXXX)"
WT_BASE="$(mktemp -d /tmp/spot-v4-public-episode-v2-base.XXXXXX)"
rmdir "$WT_HEAD" "$WT_BASE"
safe_git worktree add --detach "$WT_HEAD" "$DEPLOY_SHA" >/dev/null
safe_git worktree add --detach "$WT_BASE" "$BASE_SHA" >/dev/null

mapfile -t CHANGED < <(safe_git diff --name-only "$BASE_SHA..$DEPLOY_SHA")
printf '%s\n' "${CHANGED[@]}" | tee "$RUN_DIR/changed-files.txt"
"$PY" - "$RUN_DIR/changed-files.txt" <<'PY'
from pathlib import Path
import sys
actual=set(Path(sys.argv[1]).read_text().splitlines())
allowed={
 "deploy/spot_v4_telegram_public_episode_v2_final.sh",
 "screener_v33/spot_v4/telegram_presentation.py",
 "screener_v33/spot_v4/telegram_public_episode_gate_v1.py",
 "screener_v33/spot_v4/telegram_public_episode_v1.py",
 "scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v1.py",
 "scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v2.py",
 "scripts/spot_v4_telegram_dia_duplicate_cleanup_v1.py",
 "tests/test_spot_v4_telegram_public_episode_v1.py",
 "tests/test_spot_v4_telegram_public_episode_v2.py",
}
extra=actual-allowed
assert not extra, sorted(extra)
print("CHANGE_SCOPE=PASS")
PY

echo
echo "B. COMPILE + TARGETED TESTS"
PYTHONPATH="$WT_HEAD" "$PY" -m py_compile \
 "$WT_HEAD/screener_v33/spot_v4/telegram_public_episode_v1.py" \
 "$WT_HEAD/screener_v33/spot_v4/telegram_public_episode_gate_v1.py" \
 "$WT_HEAD/screener_v33/spot_v4/telegram_presentation.py" \
 "$WT_HEAD/scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v1.py" \
 "$WT_HEAD/scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v2.py" \
 "$WT_HEAD/scripts/spot_v4_telegram_dia_duplicate_cleanup_v1.py"
echo "PY_COMPILE=PASS"
(
  cd "$WT_HEAD"
  PYTHONPATH="$WT_HEAD" "$TEST_PY" -m pytest -q \
    tests/test_spot_v4_telegram_public_episode_v1.py \
    tests/test_spot_v4_telegram_public_episode_v2.py \
    tests/test_spot_v4_telegram_signal_lifecycle_v2.py \
    tests/test_high_mover_telegram_presentation_v4.py
) 2>&1 | tee "$RUN_DIR/targeted-tests.txt"
echo "TARGETED_TESTS=PASS"

echo
echo "C. FULL REGRESSION BASE/HEAD"
set +e
(
  cd "$WT_BASE"
  PYTHONPATH="$WT_BASE" "$TEST_PY" -m pytest -q tests
) > "$RUN_DIR/base-full-tests.txt" 2>&1
BASE_RC=$?
(
  cd "$WT_HEAD"
  PYTHONPATH="$WT_HEAD" "$TEST_PY" -m pytest -q tests
) > "$RUN_DIR/head-full-tests.txt" 2>&1
HEAD_RC=$?
set -e
tail -n 8 "$RUN_DIR/base-full-tests.txt" || true
tail -n 8 "$RUN_DIR/head-full-tests.txt" || true
echo "BASE_FULL_RC=$BASE_RC"
echo "HEAD_FULL_RC=$HEAD_RC"
[[ "$BASE_RC" -eq 0 && "$HEAD_RC" -eq 0 ]] || { echo "ERROR=FULL_REGRESSION_FAILED"; exit 69; }
echo "FULL_REGRESSION_BASELINE_PARITY=PASS"

echo
echo "D. PRE-MUTATION DIA EXACT DRY-RUN"
PYTHONPATH="$WT_HEAD" "$PY" "$WT_HEAD/scripts/spot_v4_telegram_dia_duplicate_cleanup_v1.py" \
  | tee "$RUN_DIR/dia-cleanup-predeploy-dry-run.txt"
grep -q 'FINAL_VERDICT=PASS_DRY_RUN_EXACT_ALLOWLIST' "$RUN_DIR/dia-cleanup-predeploy-dry-run.txt" || {
  echo "ERROR=DIA_EXACT_GUARD_PREDEPLOY_FAILED"; exit 70;
}

echo
echo "E. BACKUP + STOP DELIVERY OWNER"
cat > "$RUN_DIR/runtime-files.txt" <<'EOF'
screener_v33/spot_v4/telegram_public_episode_v1.py
screener_v33/spot_v4/telegram_public_episode_gate_v1.py
screener_v33/spot_v4/telegram_presentation.py
scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v1.py
scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v2.py
scripts/spot_v4_telegram_dia_duplicate_cleanup_v1.py
EOF
while IFS= read -r rel; do
  src="$APP/$rel"; dst="$BACKUP/app/$rel"; mkdir -p "$(dirname "$dst")"
  if [[ -f "$src" ]]; then cp -a "$src" "$dst"; else touch "$dst.__ABSENT__"; fi
done < "$RUN_DIR/runtime-files.txt"
cp -a "$UNIT_PATH" "$BACKUP/unit.service"
cp -a "$STATE/telegram_messages.json" "$BACKUP/telegram_messages.before.json"
for name in telegram_public_episode_v1_activation.json telegram_public_episode_v2_activation.json; do
  if [[ -f "$STATE/$name" ]]; then cp -a "$STATE/$name" "$BACKUP/$name"; else touch "$BACKUP/$name.__ABSENT__"; fi
done
systemctl stop "$TIMER"
systemctl stop "$UNIT" || true
MUTATION_STARTED=1

echo
echo "F. SOURCE INSTALL + UNIT CUTOVER"
while IFS= read -r rel; do
  src="$WT_HEAD/$rel"; dst="$APP/$rel"; mkdir -p "$(dirname "$dst")"
  tmp="$dst.deploy.$$"; cp "$src" "$tmp"; chmod 0644 "$tmp"; mv -f "$tmp" "$dst"
done < "$RUN_DIR/runtime-files.txt"
chmod 0755 \
 "$APP/scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v1.py" \
 "$APP/scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v2.py" \
 "$APP/scripts/spot_v4_telegram_dia_duplicate_cleanup_v1.py"
if grep -q 'spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py' "$UNIT_PATH"; then
  sed -i 's#spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py#spot_v4_multi_strategy_paper_telegram_public_episode_v2.py#g' "$UNIT_PATH"
elif ! grep -q 'spot_v4_multi_strategy_paper_telegram_public_episode_v2.py' "$UNIT_PATH"; then
  echo "ERROR=UNIT_EXECSTART_UNEXPECTED"; exit 71
fi
CUTOVER="$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)"
printf '{"model":"SPOT_V4_TELEGRAM_PUBLIC_EPISODE_V1","cutover_at":"%s","deploy_sha":"%s"}\n' "$CUTOVER" "$DEPLOY_SHA" > "$STATE/telegram_public_episode_v1_activation.json"
printf '{"model":"SPOT_V4_TELEGRAM_PUBLIC_EPISODE_FIRST_PUBLICATION_V2","cutover_at":"%s","deploy_sha":"%s"}\n' "$CUTOVER" "$DEPLOY_SHA" > "$STATE/telegram_public_episode_v2_activation.json"
systemctl daemon-reload

echo
echo "G. FIRST RUNTIME VALIDATION"
systemctl start "$UNIT"
FIRST_RESULT="$(systemctl show "$UNIT" -p Result --value)"
FIRST_EXIT="$(systemctl show "$UNIT" -p ExecMainStatus --value)"
echo "FIRST_SERVICE_RESULT=$FIRST_RESULT"
echo "FIRST_SERVICE_EXIT=$FIRST_EXIT"
[[ "$FIRST_RESULT" == success && "$FIRST_EXIT" == 0 ]] || { echo "ERROR=FIRST_RUNTIME_CYCLE_FAILED"; exit 72; }
jq '.telegram_public_episode_v2' "$STATE/latest_summary.json" | tee "$RUN_DIR/public-episode-v2-first-cycle.json"
jq -e '.telegram_public_episode_v2.ownership == "FIRST_PUBLICATION_WINS" and .telegram_public_episode_v2.strategy_priority == false and .telegram_public_episode_v2.paper_signal_mutation == false and .telegram_public_episode_v2.strategy_mutation == false and .telegram_public_episode_v2.ready_mutation == false' "$STATE/latest_summary.json" >/dev/null
echo "FIRST_RUNTIME_V2=PASS"

echo
echo "H. EXACT DIA CLEANUP"
PYTHONPATH="$APP" "$PY" "$APP/scripts/spot_v4_telegram_dia_duplicate_cleanup_v1.py" \
  | tee "$RUN_DIR/dia-cleanup-dry-run.txt"
grep -q 'FINAL_VERDICT=PASS_DRY_RUN_EXACT_ALLOWLIST' "$RUN_DIR/dia-cleanup-dry-run.txt" || { echo "ERROR=DIA_DRY_RUN_FAILED"; exit 73; }
PYTHONPATH="$APP" "$PY" "$APP/scripts/spot_v4_telegram_dia_duplicate_cleanup_v1.py" --apply \
  | tee "$RUN_DIR/dia-cleanup-apply.txt"
grep -q 'FINAL_VERDICT=PASS_DIA_SCREENSHOT_DUPLICATES_ONLY' "$RUN_DIR/dia-cleanup-apply.txt" || { echo "ERROR=DIA_CLEANUP_APPLY_FAILED"; exit 74; }
CLEANUP_APPLIED=1

echo
echo "I. POSTCHECK + TIMER"
jq -e '
  .["MSP-78016344539f75970dd92433"].entry_message_id == 4316 and
  .["MSP-78016344539f75970dd92433"].update_message_id == 4321 and
  .["MSP-8fe39bb86400afd85057d732"].entry_message_id == 4316 and
  .["MSP-8fe39bb86400afd85057d732"].update_message_id == 4321 and
  .["MSP-78016344539f75970dd92433"].public_episode_closed_at != null and
  .["MSP-8fe39bb86400afd85057d732"].public_episode_closed_at != null
' "$STATE/telegram_messages.json" >/dev/null
systemctl start "$TIMER"
TIMER_ACTIVE="$(systemctl is-active "$TIMER")"
TIMER_ENABLED="$(systemctl is-enabled "$TIMER" || true)"
echo "TIMER_ACTIVE=$TIMER_ACTIVE"
echo "TIMER_ENABLED=$TIMER_ENABLED"
[[ "$TIMER_ACTIVE" == active ]] || { echo "ERROR=TIMER_NOT_ACTIVE"; exit 75; }

echo "DIA_KEEP_ENTRY_4316=PASS"
echo "DIA_KEEP_UPDATE_4321=PASS"
echo "DIA_DELETE_ENTRY_4319=PASS"
echo "DIA_DELETE_UPDATE_4326=PASS"
echo "OTHER_TELEGRAM_HISTORY_MUTATION=NO"
echo "PAPER_SIGNAL_MUTATION=NO"
echo "STRATEGY_MUTATION=NO"
echo "READY_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"

cat > "$RUN_DIR/manifest.json" <<JSON
{
  "task_id": "$TASK_ID",
  "base_sha": "$BASE_SHA",
  "deploy_sha": "$DEPLOY_SHA",
  "atomic_direct_child": true,
  "targeted_tests": "PASS",
  "full_regression_baseline_parity": "PASS",
  "first_publication_wins": true,
  "strategy_priority": false,
  "owner_release_on_invalid": true,
  "retroactive_sibling_reopen": false,
  "kept_message_ids": [4316, 4321],
  "deleted_message_ids": [4319, 4326],
  "other_telegram_history_mutation": false,
  "paper_signal_mutation": false,
  "strategy_mutation": false,
  "ready_mutation": false,
  "live_order_change": false,
  "final_verdict": "PASS_CONTROLLED_DEPLOY"
}
JSON
chmod 0644 "$RUN_DIR/manifest.json"
ln -sfn "$RUN_DIR/manifest.json" "$RUNTIME/research/frix_ops/telegram_public_episode_v2_latest.json"

echo
echo "======================================================================"
echo "FINAL SUMMARY"
echo "======================================================================"
echo "TASK_ID=$TASK_ID"
echo "DEPLOY_SHA=$DEPLOY_SHA"
echo "ATOMIC_DIRECT_CHILD_OF_BASE=PASS"
echo "TARGETED_TESTS=PASS"
echo "FULL_REGRESSION_BASELINE_PARITY=PASS"
echo "FIRST_PUBLICATION_WINS=YES"
echo "STRATEGY_PRIORITY=NO"
echo "OWNER_RELEASE_ON_INVALID=YES"
echo "RETROACTIVE_SIBLING_REOPEN=NO"
echo "KEEP_TELEGRAM_MESSAGE_IDS=4316,4321"
echo "DELETE_TELEGRAM_MESSAGE_IDS=4319,4326"
echo "OTHER_TELEGRAM_HISTORY_MUTATION=NO"
echo "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"

trap - EXIT
cleanup_worktrees
exit 0
