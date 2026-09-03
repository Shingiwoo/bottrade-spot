#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_CAUSAL_GEOMETRY_FREEZER_ADAPTER_V1"
EXPECTED_SHA="${1:-}"
SOURCE_ROOT="${2:-$(pwd)}"
RUNTIME_ROOT="/home/coin_screener_v4_0_0_rc1_1"
APP_ROOT="$RUNTIME_ROOT/app"
RESEARCH_ROOT="$RUNTIME_ROOT/research"
OUTPUT_ROOT="$RESEARCH_ROOT/spot_v4_causal_geometry_freezer_adapter_v1"
PLANNER_OUTPUT="$RESEARCH_ROOT/spot_v4_entry_planner_persistent_episode_shadow_v1"
FRIX_ROOT="$RESEARCH_ROOT/frix_ops"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_DIR="$FRIX_ROOT/deployments/${TASK_ID}-${STAMP}"
UNIT="spot-v4-causal-geometry-freezer-adapter-v1.service"
TIMER="spot-v4-causal-geometry-freezer-adapter-v1.timer"
PLANNER_UNIT="spot-v4-entry-planner-persistent-episode-shadow-v1.service"

MODULE_REL="screener_v33/spot_v4/causal_geometry_freezer.py"
RUNNER_REL="scripts/spot_v4_causal_geometry_freezer_adapter_v1.py"
PLANNER_RUNNER_REL="scripts/spot_v4_entry_planner_persistent_episode_shadow_v1.py"
TEST_REL="tests/test_spot_v4_causal_geometry_freezer_adapter_v1.py"
PLANNER_TEST_REL="tests/test_spot_v4_entry_planner_persistent_episode_shadow_v1.py"
DOC_REL="docs/SPOT_V4_CAUSAL_GEOMETRY_FREEZER_ADAPTER_V1.md"

MODULE_BLOB="0cde24b991be3ace4173c831fdc8d885fb9d1441"
RUNNER_BLOB="16d396271ee6cc7c9d6c632a8cc83ff9614d7aa6"
PLANNER_RUNNER_BLOB="48200c48f1bf96dc3fe6bf85c679eb8feadd1ff0"
TEST_BLOB="addc99c66b701293653820d5d6bdbd4c55e0de28"
DOC_BLOB="4cadd4a7bd55effa89e729984309bf52be3b9a5a"
PLANNER_TEST_BLOB="1b78e0aa32fdce3649435380ec738b1ccb8bcb9d"

SNR_REL="screener_v33/support_resistance.py"
INDICATORS_REL="screener_v33/indicators.py"
CLIENT_REL="screener_v33/client.py"
PLANNER_CORE_REL="screener_v33/spot_v4/entry_planner_shadow.py"
MATRIX_REL="screener_v33/spot_v4/strategy_matrix_shadow.py"
EARLY_REL="scripts/spot_v4_early_entry_shadow_v1.py"
SNR_BASELINE_BLOB="67a036892fac0087e862d941b98ba28999a0d070"
INDICATORS_BASELINE_BLOB="390a587f4384f395a3b1ab45f13ea82d7af190e8"
CLIENT_BASELINE_BLOB="6d8018d50f74b94b43603dc303618b9826f19720"
PLANNER_CORE_BASELINE_BLOB="87ca2412fa588a85f632bb0f2df082249d1209f7"
MATRIX_BASELINE_BLOB="1cd5860ba36816217036d2b38d4c6e56b40e3067"
EARLY_BASELINE_BLOB="889fb3fc7153113e360db7866957cf02faab7a87"

mkdir -p "$EVIDENCE_DIR"
exec > >(tee -a "$EVIDENCE_DIR/deploy.log") 2>&1

fail() {
  local rc="${1:-1}"
  echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY"
  echo "EVIDENCE_DIR=$EVIDENCE_DIR"
  exit "$rc"
}
trap 'fail $?' ERR

[[ "$(id -u)" -eq 0 ]] || { echo "ERROR=ROOT_REQUIRED"; exit 77; }
[[ -n "$EXPECTED_SHA" ]] || { echo "ERROR=EXPECTED_SHA_REQUIRED"; exit 64; }
cd "$SOURCE_ROOT"
[[ "$(git rev-parse HEAD)" == "$EXPECTED_SHA" ]]
[[ -z "$(git status --porcelain)" ]]
echo "SOURCE_GIT_GATE=PASS"

for pair in \
  "$MODULE_REL:$MODULE_BLOB" \
  "$RUNNER_REL:$RUNNER_BLOB" \
  "$PLANNER_RUNNER_REL:$PLANNER_RUNNER_BLOB" \
  "$TEST_REL:$TEST_BLOB" \
  "$PLANNER_TEST_REL:$PLANNER_TEST_BLOB" \
  "$DOC_REL:$DOC_BLOB" \
  "$SNR_REL:$SNR_BASELINE_BLOB" \
  "$INDICATORS_REL:$INDICATORS_BASELINE_BLOB" \
  "$CLIENT_REL:$CLIENT_BASELINE_BLOB" \
  "$PLANNER_CORE_REL:$PLANNER_CORE_BASELINE_BLOB" \
  "$MATRIX_REL:$MATRIX_BASELINE_BLOB" \
  "$EARLY_REL:$EARLY_BASELINE_BLOB"
do
  file="${pair%%:*}"; expected="${pair##*:}"; actual="$(git hash-object "$file")"
  echo "SOURCE_BLOB file=$file expected=$expected actual=$actual"
  [[ "$actual" == "$expected" ]]
done
echo "SOURCE_BLOB_GATE=PASS"

for pair in \
  "$SNR_REL:$SNR_BASELINE_BLOB" \
  "$INDICATORS_REL:$INDICATORS_BASELINE_BLOB" \
  "$CLIENT_REL:$CLIENT_BASELINE_BLOB" \
  "$PLANNER_CORE_REL:$PLANNER_CORE_BASELINE_BLOB" \
  "$MATRIX_REL:$MATRIX_BASELINE_BLOB" \
  "$EARLY_REL:$EARLY_BASELINE_BLOB"
do
  file="${pair%%:*}"; expected="${pair##*:}"; actual="$(git hash-object "$APP_ROOT/$file")"
  echo "RUNTIME_BASELINE file=$file expected=$expected actual=$actual"
  [[ "$actual" == "$expected" ]]
done
echo "RUNTIME_OWNER_BASELINE_GATE=PASS"

python3 -m py_compile "$MODULE_REL" "$RUNNER_REL" "$PLANNER_RUNNER_REL" "$TEST_REL" "$PLANNER_TEST_REL"
bash -n "$0"
echo "STATIC_VALIDATION=PASS"

PY="$RUNTIME_ROOT/.venv/bin/python3"
[[ -x "$PY" ]]
PYTHONPATH="$SOURCE_ROOT" "$PY" - "$SOURCE_ROOT/$TEST_REL" <<'PY' | tee "$EVIDENCE_DIR/geometry-selftest.txt"
import importlib.util,pathlib,sys,tempfile
p=pathlib.Path(sys.argv[1]); spec=importlib.util.spec_from_file_location('geo_tests',p); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for name in [
 'test_ready_geometry_is_immutable_and_outcome_free','test_future_frame_is_blocked',
 'test_fast_momentum_uses_existing_initial_impulse_geometry_owner','test_non_structural_fixed_percent_fallback_is_blocked',
 'test_detection_snapshot_is_cell_specific','test_planner_accepts_only_ready_immutable_cell_geometry']:
 getattr(m,name)(); print('PASS',name)
with tempfile.TemporaryDirectory() as td: m.test_runner_activation_watermark_never_backfills(pathlib.Path(td))
print('PASS activation_no_backfill')
print('TARGETED_SELFTEST=7/7_PASS')
PY

PYTHONPATH="$SOURCE_ROOT" "$PY" - "$SOURCE_ROOT/$PLANNER_TEST_REL" <<'PY' | tee "$EVIDENCE_DIR/planner-regression.txt"
import importlib.util,pathlib,sys,tempfile
p=pathlib.Path(sys.argv[1]); spec=importlib.util.spec_from_file_location('planner_tests',p); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for name in ['test_episode_reuses_same_hypothesis_but_not_symbol_only','test_complete_fast_momentum_plan_uses_only_causal_geometry','test_lookahead_timestamp_fails_closed','test_pending_retest_requires_break_then_forward_retest']:
 getattr(m,name)(); print('PASS',name)
with tempfile.TemporaryDirectory() as td: m.test_runner_first_cycle_sets_watermark_and_never_backfills(pathlib.Path(td))
print('PASS planner_activation_no_backfill')
print('PLANNER_REGRESSION=5/5_PASS')
PY

echo "TARGETED_AND_PLANNER_REGRESSION=PASS"

python3 - "$RESEARCH_ROOT/spot_v4_strategy_matrix_shadow_v1/latest_summary.json" "$PLANNER_OUTPUT/activation.json" "$EVIDENCE_DIR/baseline.json" <<'PY'
import json,pathlib,sys
matrix=json.loads(pathlib.Path(sys.argv[1]).read_text()); planner=json.loads(pathlib.Path(sys.argv[2]).read_text())
assert matrix.get('model')=='SPOT_V4_STRATEGY_MATRIX_SHADOW_V1'
assert matrix.get('execution_effect')=='NONE' and matrix.get('selection_uses_outcome') is False
assert matrix.get('ready_mutation') is False and matrix.get('telegram_mutation') is False and matrix.get('live_order_change') is False
assert planner.get('historical_backfill') is False and planner.get('selection_uses_outcome') is False
out={'matrix_observed_at':matrix.get('observed_at'),'matrix_source_counts':matrix.get('source_counts'),'planner_activation_watermark_at':planner.get('activation_watermark_at')}
pathlib.Path(sys.argv[3]).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print('BASELINE_RUNTIME_CONTRACT=PASS')
PY

if [[ -e "$OUTPUT_ROOT/activation.json" ]]; then echo "ERROR=GEOMETRY_ACTIVATION_ALREADY_EXISTS"; exit 73; fi
if [[ -d "$OUTPUT_ROOT" ]] && find "$OUTPUT_ROOT" -mindepth 1 -print -quit | grep -q .; then echo "ERROR=GEOMETRY_OUTPUT_NOT_EMPTY"; exit 74; fi
mkdir -p "$OUTPUT_ROOT"

install -D -m 0644 "$MODULE_REL" "$APP_ROOT/$MODULE_REL"
install -D -m 0755 "$RUNNER_REL" "$APP_ROOT/$RUNNER_REL"
install -D -m 0755 "$PLANNER_RUNNER_REL" "$APP_ROOT/$PLANNER_RUNNER_REL"
install -D -m 0644 "$DOC_REL" "$APP_ROOT/$DOC_REL"

for pair in \
  "$MODULE_REL:$MODULE_BLOB" \
  "$RUNNER_REL:$RUNNER_BLOB" \
  "$PLANNER_RUNNER_REL:$PLANNER_RUNNER_BLOB"
do
  file="${pair%%:*}"; expected="${pair##*:}"; actual="$(git hash-object "$APP_ROOT/$file")"
  echo "RUNTIME_BLOB file=$file expected=$expected actual=$actual"
  [[ "$actual" == "$expected" ]]
done
echo "RUNTIME_NEW_SOURCE_PARITY=PASS"

cat > "/etc/systemd/system/$UNIT" <<EOF
[Unit]
Description=Spot V4 Causal Geometry Freezer Adapter V1
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
WorkingDirectory=$APP_ROOT
Environment=PYTHONPATH=$APP_ROOT
ExecStart=$PY $APP_ROOT/$RUNNER_REL --app-root $RUNTIME_ROOT
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=6
EOF

cat > "/etc/systemd/system/$TIMER" <<'EOF'
[Unit]
Description=Run Spot V4 Causal Geometry Freezer Adapter V1 every 5 minutes

[Timer]
OnCalendar=*-*-* *:00/5:00
Persistent=true
RandomizedDelaySec=5
Unit=spot-v4-causal-geometry-freezer-adapter-v1.service

[Install]
WantedBy=timers.target
EOF

systemctl daemon-reload
systemctl start "$UNIT"
[[ -s "$OUTPUT_ROOT/activation.json" ]]
[[ -s "$OUTPUT_ROOT/latest_summary.json" ]]
cp "$OUTPUT_ROOT/latest_summary.json" "$EVIDENCE_DIR/first-cycle.json"
python3 - "$OUTPUT_ROOT/latest_summary.json" <<'PY'
import json,sys
p=json.load(open(sys.argv[1],encoding='utf-8'))
assert p.get('status')=='ACTIVATED_NO_BACKFILL'
assert p.get('historical_backfill') is False
assert p.get('selection_uses_outcome') is False
assert p.get('execution_effect')=='NONE'
assert p.get('ready_mutation') is False and p.get('telegram_mutation') is False
assert p.get('paper_mutation') is False and p.get('live_order_change') is False
assert p.get('current_market_fetch') is False
print('FIRST_CYCLE_CONTRACT=PASS')
print('ACTIVATION_WATERMARK_AT='+str(p.get('activation_watermark_at')))
PY
if [[ -d "$OUTPUT_ROOT/snapshots" ]] && find "$OUTPUT_ROOT/snapshots" -type f -name '*.json' -print -quit | grep -q .; then echo "ERROR=HISTORICAL_GEOMETRY_CREATED_FIRST_CYCLE"; exit 75; fi
echo "FIRST_CYCLE_NO_HISTORICAL_GEOMETRY=PASS"

systemctl enable --now "$TIMER"
systemctl start "$UNIT"
cp "$OUTPUT_ROOT/latest_summary.json" "$EVIDENCE_DIR/second-cycle.json"
python3 - "$OUTPUT_ROOT/latest_summary.json" <<'PY'
import json,sys
p=json.load(open(sys.argv[1],encoding='utf-8'))
assert p.get('status')=='PASS_SHADOW_CYCLE'
assert p.get('historical_backfill') is False and p.get('selection_uses_outcome') is False
assert p.get('current_market_fetch') is False
print('SECOND_CYCLE_CONTRACT=PASS')
print('SOURCE_AFTER_WATERMARK='+str((p.get('counts') or {}).get('source_after_watermark')))
print('FROZEN_SNAPSHOT_COUNT='+str((p.get('counts') or {}).get('frozen_snapshot_count')))
print('READY_CELL_COUNT='+str((p.get('counts') or {}).get('ready_cell_count')))
PY

systemctl start "$PLANNER_UNIT"
cp "$PLANNER_OUTPUT/latest_summary.json" "$EVIDENCE_DIR/planner-post-integration.json"
python3 - "$EVIDENCE_DIR/baseline.json" "$PLANNER_OUTPUT/activation.json" "$PLANNER_OUTPUT/latest_summary.json" <<'PY'
import json,sys
baseline=json.load(open(sys.argv[1])); activation=json.load(open(sys.argv[2])); summary=json.load(open(sys.argv[3]))
assert activation.get('activation_watermark_at')==baseline.get('planner_activation_watermark_at')
assert activation.get('historical_backfill') is False
assert summary.get('historical_backfill') is False and summary.get('selection_uses_outcome') is False
assert summary.get('ready_mutation') is False and summary.get('telegram_mutation') is False and summary.get('live_order_change') is False
print('PLANNER_INTEGRATION_CONTRACT=PASS')
print('PLANNER_ACTIVATION_WATERMARK_UNCHANGED=YES')
PY

for pair in \
  "$SNR_REL:$SNR_BASELINE_BLOB" \
  "$INDICATORS_REL:$INDICATORS_BASELINE_BLOB" \
  "$CLIENT_REL:$CLIENT_BASELINE_BLOB" \
  "$PLANNER_CORE_REL:$PLANNER_CORE_BASELINE_BLOB" \
  "$MATRIX_REL:$MATRIX_BASELINE_BLOB" \
  "$EARLY_REL:$EARLY_BASELINE_BLOB"
do
  file="${pair%%:*}"; expected="${pair##*:}"; actual="$(git hash-object "$APP_ROOT/$file")"
  [[ "$actual" == "$expected" ]]
done
echo "EXISTING_OWNER_RUNTIME_UNCHANGED=PASS"

systemctl is-enabled "$TIMER" | tee "$EVIDENCE_DIR/timer-enabled.txt"
systemctl is-active "$TIMER" | tee "$EVIDENCE_DIR/timer-active.txt"
systemctl show "$UNIT" -p LoadState -p Result -p ExecMainStatus --no-pager | tee "$EVIDENCE_DIR/service-status.txt"

cat > "$EVIDENCE_DIR/manifest.json" <<EOF
{
  "task_id":"$TASK_ID",
  "git_deploy_sha":"$EXPECTED_SHA",
  "runtime_source_blob_parity":true,
  "geometry_selftest":"7/7_PASS",
  "planner_regression":"5/5_PASS",
  "first_cycle_contract":"PASS",
  "first_cycle_no_historical_geometry":true,
  "second_cycle_contract":"PASS",
  "planner_activation_watermark_unchanged":true,
  "forward_only":true,
  "historical_backfill":false,
  "exact_detection_id_binding":true,
  "cell_specific_geometry":true,
  "historical_market_fetch_bounded_to_detection":true,
  "current_market_fetch":false,
  "non_structural_fixed_percent_fallback_blocked":true,
  "existing_owner_runtime_unchanged":true,
  "production_mutation":false,
  "strategy_mutation":false,
  "ready_mutation":false,
  "telegram_mutation":false,
  "paper_mutation":false,
  "live_order_change":false,
  "selection_uses_outcome":false,
  "final_verdict":"PASS_CONTROLLED_DEPLOY"
}
EOF
cp "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/causal_geometry_freezer_adapter_v1_latest.json"
chmod 0644 "$OUTPUT_ROOT/activation.json" "$OUTPUT_ROOT/latest_summary.json" "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/causal_geometry_freezer_adapter_v1_latest.json"

echo "GIT_DEPLOY_SHA=$EXPECTED_SHA"
echo "GEOMETRY_SELFTEST=7/7_PASS"
echo "PLANNER_REGRESSION=5/5_PASS"
echo "FIRST_CYCLE_NO_HISTORICAL_GEOMETRY=PASS"
echo "PLANNER_ACTIVATION_WATERMARK_UNCHANGED=YES"
echo "EXISTING_OWNER_RUNTIME_UNCHANGED=YES"
echo "READY_MUTATION=NO"
echo "TELEGRAM_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "EVIDENCE_DIR=$EVIDENCE_DIR"
echo "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"
