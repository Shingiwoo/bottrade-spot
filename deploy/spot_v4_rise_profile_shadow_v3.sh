#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_RISE_PROFILE_SHADOW_V3"
BASE_SHA="467a588e9c430e823e6b23774863e960ecf6d561"
EXPECTED_SHA="${1:-${DEPLOY_SHA:-}}"
SOURCE_ROOT="${2:-$(pwd)}"
RUNTIME_ROOT="/home/coin_screener_v4_0_0_rc1_1"
APP_ROOT="$RUNTIME_ROOT/app"
RESEARCH_ROOT="$RUNTIME_ROOT/research"
OUTPUT_ROOT="$RESEARCH_ROOT/spot_v4_rise_profile_shadow_v3"
FRIX_ROOT="$RESEARCH_ROOT/frix_ops"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_DIR="$FRIX_ROOT/deployments/${TASK_ID}-${STAMP}"
BACKUP_ROOT="$EVIDENCE_DIR/backup"
UNIT="spot-v4-rise-profile-shadow-v3.service"
TIMER="spot-v4-rise-profile-shadow-v3.timer"
MODULE_REL="screener_v33/spot_v4/rise_profile_shadow_v3.py"
SCRIPT_REL="scripts/spot_v4_rise_profile_shadow_v3.py"
TEST_REL="tests/test_spot_v4_rise_profile_shadow_v3.py"
DOC_REL="docs/SPOT_V4_RISE_PROFILE_SHADOW_V3.md"
DEPLOY_REL="deploy/spot_v4_rise_profile_shadow_v3.sh"
RUNTIME_RELS=("$MODULE_REL" "$SCRIPT_REL" "$DOC_REL")
MUTATION_STARTED=0
CURRENT_STAGE="BOOTSTRAP"

if [[ ! "$EXPECTED_SHA" =~ ^[0-9a-f]{40}$ ]]; then
  echo "ERROR=EXACT_40_HEX_DEPLOY_SHA_REQUIRED" >&2
  exit 64
fi
if [[ "$(id -u)" -ne 0 ]]; then
  echo "ERROR=ROOT_REQUIRED" >&2
  exit 64
fi

mkdir -p "$EVIDENCE_DIR" "$BACKUP_ROOT/runtime" "$OUTPUT_ROOT"
exec 3>&2

restore_runtime() {
  set +e
  local rel
  for rel in "${RUNTIME_RELS[@]}"; do
    if [[ -f "$BACKUP_ROOT/runtime/$rel" ]]; then
      install -D -m 0644 "$BACKUP_ROOT/runtime/$rel" "$APP_ROOT/$rel"
      [[ "$rel" == scripts/* ]] && chmod 0755 "$APP_ROOT/$rel"
    elif [[ -f "$BACKUP_ROOT/runtime/.absent/$rel" ]]; then
      rm -f "$APP_ROOT/$rel"
    fi
  done
  if [[ -f "$BACKUP_ROOT/$UNIT" ]]; then
    install -m 0644 "$BACKUP_ROOT/$UNIT" "/etc/systemd/system/$UNIT"
  elif [[ -f "$BACKUP_ROOT/.absent/$UNIT" ]]; then
    rm -f "/etc/systemd/system/$UNIT"
  fi
  if [[ -f "$BACKUP_ROOT/$TIMER" ]]; then
    install -m 0644 "$BACKUP_ROOT/$TIMER" "/etc/systemd/system/$TIMER"
  elif [[ -f "$BACKUP_ROOT/.absent/$TIMER" ]]; then
    rm -f "/etc/systemd/system/$TIMER"
  fi
  systemctl daemon-reload >/dev/null 2>&1 || true
}

fail() {
  local rc="$?"
  trap - ERR
  set +e
  if [[ "$MUTATION_STARTED" == "1" ]]; then restore_runtime; fi
  {
    echo "TASK_ID=$TASK_ID"
    echo "DEPLOY_SHA=$EXPECTED_SHA"
    echo "BASE_SHA=$BASE_SHA"
    echo "FAILED_STAGE=$CURRENT_STAGE"
    echo "EXIT_CODE=$rc"
    echo "ROLLBACK_ATTEMPTED=$([[ "$MUTATION_STARTED" == "1" ]] && echo YES || echo NO)"
    echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY"
    echo "EVIDENCE_DIR=$EVIDENCE_DIR"
  } | tee "$EVIDENCE_DIR/failure-summary.txt" >&3
  exit "$rc"
}
trap fail ERR

CURRENT_STAGE="STORAGE_PREFLIGHT"
AVAIL_KB="$(df -Pk / | awk 'NR==2 {print $4}')"
MIN_KB=$((5 * 1024 * 1024))
echo "AVAILABLE_KB=$AVAIL_KB" >"$EVIDENCE_DIR/storage-preflight.txt"
[[ "$AVAIL_KB" -ge "$MIN_KB" ]]

CURRENT_STAGE="SOURCE_GATE"
cd "$SOURCE_ROOT"
ACTUAL_SHA="$(git rev-parse HEAD^{commit})"
PARENT_SHA="$(git rev-parse HEAD^)"
[[ "$ACTUAL_SHA" == "$EXPECTED_SHA" ]]
[[ "$PARENT_SHA" == "$BASE_SHA" ]]
CHANGED="$(git diff --name-only "$BASE_SHA" "$EXPECTED_SHA" | sort)"
EXPECTED_CHANGED="$(printf '%s\n' "$MODULE_REL" "$SCRIPT_REL" "$TEST_REL" "$DOC_REL" "$DEPLOY_REL" | sort)"
[[ "$CHANGED" == "$EXPECTED_CHANGED" ]]
for rel in "$MODULE_REL" "$SCRIPT_REL" "$TEST_REL" "$DOC_REL" "$DEPLOY_REL"; do
  EXPECTED_BLOB="$(git rev-parse "$EXPECTED_SHA:$rel")"
  ACTUAL_BLOB="$(git hash-object "$SOURCE_ROOT/$rel")"
  echo "$rel|$EXPECTED_BLOB|$ACTUAL_BLOB" >>"$EVIDENCE_DIR/source-blobs.txt"
  [[ "$EXPECTED_BLOB" == "$ACTUAL_BLOB" ]]
done

CURRENT_STAGE="STATIC_VALIDATION"
PY="$RUNTIME_ROOT/.venv/bin/python"
[[ -x "$PY" ]]
"$PY" -m py_compile "$MODULE_REL" "$SCRIPT_REL" "$TEST_REL"
bash -n "$SOURCE_ROOT/$DEPLOY_REL"

CURRENT_STAGE="TARGETED_TESTS"
DEPS="$(mktemp -d /tmp/spot-v4-rise-profile-v3-pytest.XXXXXX)"
trap 'rm -rf -- "$DEPS" 2>/dev/null || true' EXIT
"$PY" -m pip install --disable-pip-version-check --no-input --target "$DEPS" "pytest==8.3.5" >"$EVIDENCE_DIR/pytest-install.txt" 2>&1
PYTHONPATH="$DEPS:$SOURCE_ROOT" "$PY" -m pytest -q "$TEST_REL" >"$EVIDENCE_DIR/targeted-tests.txt" 2>&1

CURRENT_STAGE="FULL_REGRESSION"
PYTHONPATH="$DEPS:$SOURCE_ROOT" "$PY" -m pytest -q "$SOURCE_ROOT/tests" >"$EVIDENCE_DIR/full-regression.txt" 2>&1

CURRENT_STAGE="BACKUP"
for rel in "${RUNTIME_RELS[@]}"; do
  if [[ -f "$APP_ROOT/$rel" ]]; then
    mkdir -p "$BACKUP_ROOT/runtime/$(dirname "$rel")"
    cp -a "$APP_ROOT/$rel" "$BACKUP_ROOT/runtime/$rel"
  else
    mkdir -p "$BACKUP_ROOT/runtime/.absent/$(dirname "$rel")"
    : >"$BACKUP_ROOT/runtime/.absent/$rel"
  fi
done
mkdir -p "$BACKUP_ROOT/.absent"
if [[ -f "/etc/systemd/system/$UNIT" ]]; then cp -a "/etc/systemd/system/$UNIT" "$BACKUP_ROOT/$UNIT"; else : >"$BACKUP_ROOT/.absent/$UNIT"; fi
if [[ -f "/etc/systemd/system/$TIMER" ]]; then cp -a "/etc/systemd/system/$TIMER" "$BACKUP_ROOT/$TIMER"; else : >"$BACKUP_ROOT/.absent/$TIMER"; fi

CURRENT_STAGE="RUNTIME_INSTALL"
MUTATION_STARTED=1
install -D -m 0644 "$SOURCE_ROOT/$MODULE_REL" "$APP_ROOT/$MODULE_REL"
install -D -m 0755 "$SOURCE_ROOT/$SCRIPT_REL" "$APP_ROOT/$SCRIPT_REL"
install -D -m 0644 "$SOURCE_ROOT/$DOC_REL" "$APP_ROOT/$DOC_REL"
for rel in "$MODULE_REL" "$SCRIPT_REL"; do
  EXPECTED_BLOB="$(git rev-parse "$EXPECTED_SHA:$rel")"
  ACTUAL_BLOB="$(git hash-object "$APP_ROOT/$rel")"
  echo "$rel|$EXPECTED_BLOB|$ACTUAL_BLOB" >>"$EVIDENCE_DIR/runtime-blobs.txt"
  [[ "$EXPECTED_BLOB" == "$ACTUAL_BLOB" ]]
done

CURRENT_STAGE="UNIT_INSTALL"
cat >"/etc/systemd/system/$UNIT" <<EOF
[Unit]
Description=Spot V4 Rise Profile Shadow V3 Companion
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
WorkingDirectory=$APP_ROOT
Environment=PYTHONPATH=$APP_ROOT
ExecStart=$PY $APP_ROOT/$SCRIPT_REL --app-root $RUNTIME_ROOT --context-wait-max-min 12
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=6
NoNewPrivileges=true
PrivateTmp=true
EOF
cat >"/etc/systemd/system/$TIMER" <<EOF
[Unit]
Description=Run Spot V4 Rise Profile Shadow V3 every 5 minutes

[Timer]
OnCalendar=*-*-* *:00/5:00
Persistent=true
RandomizedDelaySec=22
Unit=$UNIT

[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload

CURRENT_STAGE="FIRST_CYCLE"
systemctl start "$UNIT" >"$EVIDENCE_DIR/first-cycle.txt" 2>&1
[[ "$(systemctl show "$UNIT" -p Result --value)" == "success" ]]
[[ "$(systemctl show "$UNIT" -p ExecMainStatus --value)" == "0" ]]
[[ -s "$OUTPUT_ROOT/latest_summary.json" ]]

CURRENT_STAGE="FIRST_CYCLE_CONTRACT"
python3 - "$OUTPUT_ROOT/latest_summary.json" <<'PY' >"$EVIDENCE_DIR/first-cycle-contract.txt"
import json,sys
p=json.load(open(sys.argv[1],encoding='utf-8'))
assert p['model']=='SPOT_V4_RISE_PROFILE_SHADOW_V3'
assert p['execution_effect']=='NONE'
assert p['production_mutation'] is False
assert p['strategy_mutation'] is False
assert p['ready_mutation'] is False
assert p['paper_mutation'] is False
assert p['telegram_mutation'] is False
assert p['live_order_change'] is False
assert p['v1_shadow_mutation'] is False
assert p['v2_shadow_mutation'] is False
assert p['profile_assignment_uses_outcome'] is False
assert p['outcome_selection_feedback']=='FORBIDDEN'
assert p['historical_backfill'] is False
assert p['forward_registration_is_immutable'] is True
assert p['context_wait_max_min']==12
assert p['source_contract']['market_fetch']=='NO'
assert p['source_contract']['context_lag']=='BOUNDED_PENDING_BEFORE_DATA_INCOMPLETE_FREEZE'
assert p['profile_contract']['early_base_ignition_status']=='FORWARD_RESEARCH_ONLY_WAIT_SAMPLE'
assert p['profile_contract']['profile_assignment_uses_outcome'] is False
assert 'EARLY_BASE_IGNITION' in p['historical_class_evaluation']
print('FIRST_CYCLE_CONTRACT=PASS')
print('BUY_ALL_REGISTRATIONS='+str(p['source_counts']['buy_all_registrations']))
print('MACRO_CAUSAL_JOIN_COUNT='+str(p['source_counts']['macro_causal_join_count']))
print('FORWARD_FROZEN_ROWS='+str(p['source_counts']['forward_frozen_rows']))
print('CONTEXT_PENDING='+str(p['source_counts']['context_pending_unresolved_total']))
print('CONTEXT_RECOVERED='+str(p['source_counts']['context_recovered_total']))
print('EARLY_BASE_IGNITION_HISTORICAL='+str(p['historical_decision_class_counts'].get('EARLY_BASE_IGNITION',0)))
PY

CURRENT_STAGE="CONTROL_GUARDS"
[[ "$(systemctl is-active spot-v4-rise-profile-shadow-v1.timer)" == "active" ]]
[[ "$(systemctl is-active spot-v4-rise-profile-shadow-v2.timer)" == "active" ]]
echo "V1_TIMER_ACTIVE=PASS" >"$EVIDENCE_DIR/control-guards.txt"
echo "V2_TIMER_ACTIVE=PASS" >>"$EVIDENCE_DIR/control-guards.txt"

CURRENT_STAGE="TIMER_ACTIVATION"
systemctl enable --now "$TIMER" >/dev/null
[[ "$(systemctl is-active "$TIMER")" == "active" ]]
[[ "$(systemctl is-enabled "$TIMER")" == "enabled" ]]

CURRENT_STAGE="FINAL_MANIFEST"
TARGETED_RESULT="$(tail -n 1 "$EVIDENCE_DIR/targeted-tests.txt")"
FULL_RESULT="$(tail -n 1 "$EVIDENCE_DIR/full-regression.txt")"
cat >"$EVIDENCE_DIR/manifest.json" <<EOF
{
  "task_id": "$TASK_ID",
  "git_deploy_sha": "$EXPECTED_SHA",
  "base_sha": "$BASE_SHA",
  "direct_child_of_base": true,
  "changed_file_count": 5,
  "targeted_tests": "$TARGETED_RESULT",
  "full_regression": "$FULL_RESULT",
  "execution_effect": "NONE",
  "rise_profile_shadow_v3": true,
  "v1_shadow_mutation": false,
  "v2_shadow_mutation": false,
  "early_base_ignition_profile": true,
  "context_lag_recovery": true,
  "profile_assignment_uses_outcome": false,
  "historical_backfill": false,
  "market_fetch": false,
  "strategy_mutation": false,
  "ready_mutation": false,
  "paper_mutation": false,
  "telegram_mutation": false,
  "live_order_change": false,
  "timer_active": true,
  "final_verdict": "PASS_CONTROLLED_DEPLOY"
}
EOF
cp -f "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/rise_profile_shadow_v3_latest.json"
chmod 0644 "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/rise_profile_shadow_v3_latest.json" "$OUTPUT_ROOT/latest_summary.json" "$OUTPUT_ROOT/activation_manifest.json"

MUTATION_STARTED=0

echo "======================================================================"
echo "$TASK_ID — FINAL SUMMARY"
echo "======================================================================"
echo "DEPLOY_SHA=$EXPECTED_SHA"
echo "BASE_SHA=$BASE_SHA"
echo "ATOMIC_DIRECT_CHILD_OF_BASE=PASS"
echo "TARGETED_TESTS=$TARGETED_RESULT"
echo "FULL_REGRESSION=$FULL_RESULT"
echo "EXECUTION_EFFECT=NONE"
echo "V1_SHADOW_MUTATION=NO"
echo "V2_SHADOW_MUTATION=NO"
echo "EARLY_BASE_IGNITION=RESEARCH_ONLY"
echo "CONTEXT_LAG_RECOVERY=YES"
echo "PROFILE_ASSIGNMENT_USES_OUTCOME=NO"
echo "HISTORICAL_BACKFILL=NO"
echo "MARKET_FETCH=NO"
echo "STRATEGY_MUTATION=NO"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "TELEGRAM_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "TIMER_ACTIVE=active"
echo "EVIDENCE_DIR=$EVIDENCE_DIR"
echo "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"
