#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_ENTRY_STRUCTURE_CONFIRMATION_REARM_SHADOW_V1"
BRANCH="research/spot-v4-entry-structure-confirmation-rearm-shadow-v1"
BASE_SHA="f9526150aae3836a54fd50cbb06e793a2b2d23e7"
DEPLOY_SHA="${DEPLOY_SHA:-${1:-}}"

REPO="/home/bottrade-spot-sync"
RUNTIME="/home/coin_screener_v4_0_0_rc1_1"
APP="$RUNTIME/app"
PY="$RUNTIME/.venv/bin/python"
OUTPUT_ROOT="$RUNTIME/research/spot_v4_entry_structure_confirmation_rearm_shadow_v1"
EVIDENCE_ROOT="$RUNTIME/research/frix_ops/deployments"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_DIR="$EVIDENCE_ROOT/${TASK_ID}-${STAMP}"
WT="$(mktemp -d /tmp/spot-v4-entry-confirm-rearm.deploy.XXXXXX)"
BASE_WT="$(mktemp -d /tmp/spot-v4-entry-confirm-rearm.base.XXXXXX)"
PYTEST_DIR="$(mktemp -d /tmp/spot-v4-entry-confirm-pytest.XXXXXX)"
BACKUP_DIR="/home/spot-v4-hotfix-backups/${TASK_ID}-${STAMP}"

SERVICE="spot-v4-entry-structure-confirmation-rearm-shadow-v1.service"
TIMER="spot-v4-entry-structure-confirmation-rearm-shadow-v1.timer"
SERVICE_PATH="/etc/systemd/system/$SERVICE"
TIMER_PATH="/etc/systemd/system/$TIMER"

WORKTREE_DEPLOY_ADDED=0
WORKTREE_BASE_ADDED=0
MUTATED=0
OUTPUT_PREEXISTED=0

log() { printf '%s\n' "$*" | tee -a "$EVIDENCE_DIR/deploy.log"; }

cleanup() {
  set +e
  if [ "$WORKTREE_DEPLOY_ADDED" -eq 1 ]; then git -C "$REPO" worktree remove --force "$WT" >/dev/null 2>&1 || true; else rm -rf "$WT"; fi
  if [ "$WORKTREE_BASE_ADDED" -eq 1 ]; then git -C "$REPO" worktree remove --force "$BASE_WT" >/dev/null 2>&1 || true; else rm -rf "$BASE_WT"; fi
  git -C "$REPO" worktree prune >/dev/null 2>&1 || true
  rm -rf "$PYTEST_DIR" >/dev/null 2>&1 || true
}
trap cleanup EXIT

rollback() {
  set +e
  [ "$MUTATED" -eq 1 ] || return 0
  systemctl disable --now "$TIMER" >/dev/null 2>&1 || true
  rm -f "$SERVICE_PATH" "$TIMER_PATH"
  for rel in \
    screener_v33/spot_v4/entry_structure_confirmation.py \
    screener_v33/spot_v4/persistent_episode_rearm_shadow.py \
    scripts/spot_v4_entry_structure_confirmation_rearm_shadow_v1.py \
    tests/test_spot_v4_entry_structure_confirmation_rearm_shadow_v1.py \
    docs/SPOT_V4_ENTRY_STRUCTURE_CONFIRMATION_REARM_SHADOW_V1.md
  do
    dst="$APP/$rel"; bak="$BACKUP_DIR/$rel"
    if [ -f "$bak" ]; then mkdir -p "$(dirname "$dst")"; cp -a "$bak" "$dst"; else rm -f "$dst"; fi
  done
  if [ -f "$BACKUP_DIR/systemd/$SERVICE" ]; then cp -a "$BACKUP_DIR/systemd/$SERVICE" "$SERVICE_PATH"; fi
  if [ -f "$BACKUP_DIR/systemd/$TIMER" ]; then cp -a "$BACKUP_DIR/systemd/$TIMER" "$TIMER_PATH"; fi
  if [ "$OUTPUT_PREEXISTED" -eq 0 ]; then rm -rf "$OUTPUT_ROOT"; fi
  systemctl daemon-reload >/dev/null 2>&1 || true
  printf 'ROLLBACK_APPLIED=YES\n' > "$EVIDENCE_DIR/rollback.txt"
}

on_error() {
  rc=$?
  rollback
  printf 'FINAL_VERDICT=FAIL_CONTROLLED_DEPLOY\nRC=%s\n' "$rc" | tee -a "$EVIDENCE_DIR/deploy.log"
  exit "$rc"
}
trap on_error ERR

[ "$(id -u)" -eq 0 ] || { echo ROOT_REQUIRED; exit 77; }
[[ "$DEPLOY_SHA" =~ ^[0-9a-f]{40}$ ]] || { echo DEPLOY_SHA_REQUIRED_40_HEX; exit 64; }

mkdir -p "$EVIDENCE_DIR" "$BACKUP_DIR/systemd"
chmod 0755 "$EVIDENCE_DIR"
[ -d "$OUTPUT_ROOT" ] && OUTPUT_PREEXISTED=1 || true

log "======================================================================"
log "$TASK_ID"
log "RESEARCH SHADOW / BASELINE-PARITY CONTROLLED DEPLOY"
log "======================================================================"
log "DEPLOY_SHA=$DEPLOY_SHA"
log "BASE_SHA=$BASE_SHA"
log "BRANCH=$BRANCH"
log "UTC=$(date -u +%FT%TZ)"

[ -x "$PY" ] || { log "RUNTIME_PYTHON_MISSING=$PY"; exit 1; }

log ""
log "A. FETCH EXACT ATOMIC SOURCE"
git -C "$REPO" fetch origin "$BRANCH"
FETCHED_SHA="$(git -C "$REPO" rev-parse FETCH_HEAD)"
log "FETCHED_SHA=$FETCHED_SHA"
[ "$FETCHED_SHA" = "$DEPLOY_SHA" ]
git -C "$REPO" cat-file -e "${BASE_SHA}^{commit}"
PARENT_SHA="$(git -C "$REPO" rev-parse "${DEPLOY_SHA}^")"
log "PARENT_SHA=$PARENT_SHA"
[ "$PARENT_SHA" = "$BASE_SHA" ]
log "ATOMIC_DIRECT_CHILD_OF_BASE=PASS"

git -C "$REPO" worktree add --detach "$WT" "$DEPLOY_SHA"
WORKTREE_DEPLOY_ADDED=1
git -C "$REPO" worktree add --detach "$BASE_WT" "$BASE_SHA"
WORKTREE_BASE_ADDED=1
[ "$(git -C "$WT" rev-parse HEAD)" = "$DEPLOY_SHA" ]
[ "$(git -C "$BASE_WT" rev-parse HEAD)" = "$BASE_SHA" ]
[ -z "$(git -C "$WT" status --porcelain)" ]
[ -z "$(git -C "$BASE_WT" status --porcelain)" ]
log "ISOLATED_WORKTREES=PASS"

ALLOWED_CHANGED="$(git -C "$WT" diff --name-only "$BASE_SHA..$DEPLOY_SHA" | sort)"
printf '%s\n' "$ALLOWED_CHANGED" > "$EVIDENCE_DIR/changed_files.txt"
"$PY" - "$EVIDENCE_DIR/changed_files.txt" <<'PY'
from pathlib import Path
import sys
actual={x.strip() for x in Path(sys.argv[1]).read_text().splitlines() if x.strip()}
allowed={
 'deploy/spot_v4_entry_structure_confirmation_rearm_shadow_v1.sh',
 'docs/SPOT_V4_ENTRY_STRUCTURE_CONFIRMATION_REARM_SHADOW_V1.md',
 'screener_v33/spot_v4/entry_structure_confirmation.py',
 'screener_v33/spot_v4/persistent_episode_rearm_shadow.py',
 'scripts/spot_v4_entry_structure_confirmation_rearm_shadow_v1.py',
 'tests/test_spot_v4_entry_structure_confirmation_rearm_shadow_v1.py',
}
assert actual == allowed, (sorted(actual-allowed), sorted(allowed-actual))
print('CHANGE_SCOPE=PASS')
PY

log ""
log "B. COMPILE + TARGETED CONTRACT TESTS"
"$PY" -m py_compile \
  "$WT/screener_v33/spot_v4/entry_structure_confirmation.py" \
  "$WT/screener_v33/spot_v4/persistent_episode_rearm_shadow.py" \
  "$WT/scripts/spot_v4_entry_structure_confirmation_rearm_shadow_v1.py" \
  "$WT/tests/test_spot_v4_entry_structure_confirmation_rearm_shadow_v1.py"
log "PY_COMPILE=PASS"

"$PY" -m pip install --disable-pip-version-check --quiet --target "$PYTEST_DIR" pytest==8.3.5
export PYTHONPATH="$PYTEST_DIR:$WT"
(
  cd "$WT"
  "$PY" -m pytest -q \
    tests/test_spot_v4_entry_structure_confirmation_rearm_shadow_v1.py \
    tests/test_spot_v4_entry_planner_persistent_episode_shadow_v1.py \
    tests/test_spot_v4_causal_geometry_freezer_adapter_v1.py \
    tests/test_spot_v4_strategy_matrix_shadow_v1.py
) | tee "$EVIDENCE_DIR/targeted_tests.txt"
log "TARGETED_CONTRACT_TESTS=PASS"

log ""
log "C. FULL REGRESSION BASELINE PARITY"
set +e
(
  cd "$BASE_WT"
  PYTHONPATH="$PYTEST_DIR:$BASE_WT" "$PY" -m pytest -q tests
) > "$EVIDENCE_DIR/full_base.txt" 2>&1
BASE_RC=$?
(
  cd "$WT"
  PYTHONPATH="$PYTEST_DIR:$WT" "$PY" -m pytest -q tests
) > "$EVIDENCE_DIR/full_deploy.txt" 2>&1
DEPLOY_RC=$?
set -e
"$PY" - "$EVIDENCE_DIR/full_base.txt" "$EVIDENCE_DIR/full_deploy.txt" "$EVIDENCE_DIR/regression_parity.json" <<'PY'
from pathlib import Path
import json,re,sys

def failures(path):
    result=set()
    for line in Path(path).read_text(errors='replace').splitlines():
        if line.startswith(('FAILED ','ERROR ')):
            token=line.split(' - ',1)[0].strip()
            result.add(token)
    return sorted(result)
base=failures(sys.argv[1]); deploy=failures(sys.argv[2])
new=sorted(set(deploy)-set(base))
missing=sorted(set(base)-set(deploy))
out={'base_failures':base,'deploy_failures':deploy,'new_failures':new,'baseline_failures_disappeared':missing}
Path(sys.argv[3]).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
assert not new, f'NEW_REGRESSION_FAILURES:{new}'
print('FULL_REGRESSION_BASELINE_PARITY=PASS')
print('BASE_FAILURE_COUNT='+str(len(base)))
print('DEPLOY_FAILURE_COUNT='+str(len(deploy)))
PY
log "BASE_FULL_RC=$BASE_RC"
log "DEPLOY_FULL_RC=$DEPLOY_RC"
log "FULL_REGRESSION_BASELINE_PARITY=PASS"

log ""
log "D. OWNER HASH GUARD"
OWNER_FILES=(
  screener_v33/spot_v4/strategy_matrix_shadow.py
  screener_v33/spot_v4/entry_planner_shadow.py
  screener_v33/spot_v4/persistent_setup_episode.py
  screener_v33/spot_v4/causal_geometry_freezer.py
  screener_v33/spot_v4/multi_strategy_paper.py
  screener_v33/spot_v4/telegram_presentation.py
)
: > "$EVIDENCE_DIR/owner_hashes_before.txt"
for rel in "${OWNER_FILES[@]}"; do sha256sum "$APP/$rel" >> "$EVIDENCE_DIR/owner_hashes_before.txt"; done
log "OWNER_HASH_CAPTURE=PASS"

if [ -e "$OUTPUT_ROOT/activation.json" ]; then
  log "OUTPUT_ACTIVATION_ALREADY_EXISTS=YES"
  exit 73
fi
if [ -d "$OUTPUT_ROOT" ] && find "$OUTPUT_ROOT" -mindepth 1 -print -quit | grep -q .; then
  log "OUTPUT_ROOT_NOT_EMPTY=YES"
  exit 74
fi

log ""
log "E. BACKUP + INSTALL SHADOW FILES"
[ -f "$SERVICE_PATH" ] && cp -a "$SERVICE_PATH" "$BACKUP_DIR/systemd/$SERVICE" || true
[ -f "$TIMER_PATH" ] && cp -a "$TIMER_PATH" "$BACKUP_DIR/systemd/$TIMER" || true
for rel in \
  screener_v33/spot_v4/entry_structure_confirmation.py \
  screener_v33/spot_v4/persistent_episode_rearm_shadow.py \
  scripts/spot_v4_entry_structure_confirmation_rearm_shadow_v1.py \
  tests/test_spot_v4_entry_structure_confirmation_rearm_shadow_v1.py \
  docs/SPOT_V4_ENTRY_STRUCTURE_CONFIRMATION_REARM_SHADOW_V1.md
 do
  src="$WT/$rel"; dst="$APP/$rel"; bak="$BACKUP_DIR/$rel"
  mkdir -p "$(dirname "$bak")" "$(dirname "$dst")"
  [ -f "$dst" ] && cp -a "$dst" "$bak" || true
  install -m 0644 "$src" "$dst"
 done
chmod 0755 "$APP/scripts/spot_v4_entry_structure_confirmation_rearm_shadow_v1.py"
MUTATED=1
log "SOURCE_INSTALL=PASS"

for rel in \
  screener_v33/spot_v4/entry_structure_confirmation.py \
  screener_v33/spot_v4/persistent_episode_rearm_shadow.py \
  scripts/spot_v4_entry_structure_confirmation_rearm_shadow_v1.py
do
  EXPECTED="$(git -C "$WT" hash-object "$WT/$rel")"
  ACTUAL="$(git -C "$WT" hash-object "$APP/$rel")"
  log "RUNTIME_BLOB file=$rel expected=$EXPECTED actual=$ACTUAL"
  [ "$EXPECTED" = "$ACTUAL" ]
done
log "RUNTIME_NEW_SOURCE_PARITY=PASS"

log ""
log "F. SYSTEMD SHADOW UNIT"
cat > "$SERVICE_PATH" <<EOF
[Unit]
Description=Spot V4 Entry Structure Confirmation + Post Invalid Rearm Shadow V1
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
WorkingDirectory=$APP
Environment=PYTHONPATH=$APP
ExecStart=$PY $APP/scripts/spot_v4_entry_structure_confirmation_rearm_shadow_v1.py
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=6
EOF
cat > "$TIMER_PATH" <<EOF
[Unit]
Description=Run Spot V4 Entry Structure Confirmation + Post Invalid Rearm Shadow V1 every 5 minutes

[Timer]
OnCalendar=*-*-* *:00/5:00
Persistent=true
RandomizedDelaySec=5
Unit=$SERVICE

[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
log "SYSTEMD_UNIT_WRITE=PASS"

log ""
log "G. FIRST CYCLE = ACTIVATION ONLY"
mkdir -p "$OUTPUT_ROOT"
systemctl start "$SERVICE"
SUMMARY="$OUTPUT_ROOT/latest_summary.json"
[ -s "$SUMMARY" ]
cp -a "$SUMMARY" "$EVIDENCE_DIR/first_cycle.json"
"$PY" - "$SUMMARY" <<'PY'
import json,sys
p=json.load(open(sys.argv[1]))
assert p.get('status')=='ACTIVATED_NO_BACKFILL'
assert p.get('historical_backfill') is False
assert p.get('selection_uses_outcome') is False
assert p.get('ready_mutation') is False
assert p.get('telegram_mutation') is False
assert p.get('paper_mutation') is False
assert p.get('live_order_change') is False
print('FIRST_CYCLE_NO_BACKFILL=PASS')
print('ACTIVATION_WATERMARK_AT='+str(p.get('activation_watermark_at')))
PY
if [ -d "$OUTPUT_ROOT/post_invalid_watches" ] && find "$OUTPUT_ROOT/post_invalid_watches" -type f -name '*.json' -print -quit | grep -q .; then
  log "ERROR=FIRST_CYCLE_HISTORICAL_POST_INVALID_WATCH_CREATED"
  exit 75
fi

log ""
log "H. ENABLE TIMER + SECOND FORWARD CYCLE"
systemctl enable --now "$TIMER"
systemctl start "$SERVICE"
SERVICE_RESULT="$(systemctl show "$SERVICE" -p Result --value)"
SERVICE_EXIT="$(systemctl show "$SERVICE" -p ExecMainStatus --value)"
TIMER_ACTIVE="$(systemctl is-active "$TIMER")"
TIMER_ENABLED="$(systemctl is-enabled "$TIMER")"
log "SERVICE_RESULT=$SERVICE_RESULT"
log "SERVICE_EXIT=$SERVICE_EXIT"
log "TIMER_ACTIVE=$TIMER_ACTIVE"
log "TIMER_ENABLED=$TIMER_ENABLED"
[ "$SERVICE_RESULT" = success ]
[ "$SERVICE_EXIT" = 0 ]
[ "$TIMER_ACTIVE" = active ]
[ "$TIMER_ENABLED" = enabled ]
cp -a "$SUMMARY" "$EVIDENCE_DIR/second_cycle.json"
"$PY" - "$SUMMARY" <<'PY'
import json,sys
p=json.load(open(sys.argv[1]))
assert p.get('status')=='PASS_SHADOW_CYCLE'
assert p.get('historical_backfill') is False
assert p.get('selection_uses_outcome') is False
assert p.get('canonical_stop_first_preserved') is True
assert p.get('stop_first_is_direct_buy') is False
assert p.get('ready_mutation') is False
assert p.get('telegram_mutation') is False
assert p.get('paper_mutation') is False
assert p.get('live_order_change') is False
print('SECOND_FORWARD_CONTRACT=PASS')
PY

log ""
log "I. OWNER HASH PARITY"
: > "$EVIDENCE_DIR/owner_hashes_after.txt"
for rel in "${OWNER_FILES[@]}"; do sha256sum "$APP/$rel" >> "$EVIDENCE_DIR/owner_hashes_after.txt"; done
cmp "$EVIDENCE_DIR/owner_hashes_before.txt" "$EVIDENCE_DIR/owner_hashes_after.txt"
log "OWNER_FILES_UNCHANGED=PASS"

cat > "$EVIDENCE_DIR/manifest.json" <<EOF
{
  "task_id": "$TASK_ID",
  "status": "PASS_CONTROLLED_DEPLOY",
  "deploy_sha": "$DEPLOY_SHA",
  "base_sha": "$BASE_SHA",
  "atomic_direct_child": true,
  "patch_class": "RESEARCH_SHADOW_ONLY",
  "forward_only": true,
  "historical_backfill": false,
  "full_regression_gate": "BASELINE_PARITY_NO_NEW_FAILURES",
  "strategy_mutation": false,
  "ready_mutation": false,
  "telegram_mutation": false,
  "paper_mutation": false,
  "live_order_change": false,
  "canonical_stop_first_preserved": true,
  "stop_first_is_direct_buy": false,
  "htf_support_role": "CONTEXT_NOT_TRIGGER",
  "owner_files_unchanged": true,
  "timer": "$TIMER",
  "evidence_dir": "$EVIDENCE_DIR"
}
EOF
chmod 0644 "$EVIDENCE_DIR"/*.json "$EVIDENCE_DIR"/*.txt "$EVIDENCE_DIR"/*.log 2>/dev/null || true

log ""
log "======================================================================"
log "FINAL SUMMARY"
log "======================================================================"
log "TASK_ID=$TASK_ID"
log "DEPLOY_SHA=$DEPLOY_SHA"
log "BASE_SHA=$BASE_SHA"
log "ATOMIC_DIRECT_CHILD_OF_BASE=PASS"
log "PATCH_CLASS=RESEARCH_SHADOW_ONLY"
log "FORWARD_ONLY=YES"
log "HISTORICAL_BACKFILL=NO"
log "FULL_REGRESSION_BASELINE_PARITY=PASS"
log "STOP_FIRST_IS_DIRECT_BUY=NO"
log "CANONICAL_STOP_FIRST_PRESERVED=YES"
log "HTF_SUPPORT_ROLE=CONTEXT_NOT_TRIGGER"
log "STRATEGY_MUTATION=NO"
log "READY_MUTATION=NO"
log "TELEGRAM_MUTATION=NO"
log "PAPER_MUTATION=NO"
log "LIVE_ORDER_CHANGE=NO"
log "OWNER_FILES_UNCHANGED=PASS"
log "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"
