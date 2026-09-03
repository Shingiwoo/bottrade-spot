#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_ENTRY_PLANNER_PERSISTENT_EPISODE_SHADOW_V1"
EXPECTED_SHA="${1:-}"
SOURCE_ROOT="${2:-$(pwd)}"
RUNTIME_ROOT="/home/coin_screener_v4_0_0_rc1_1"
APP_ROOT="$RUNTIME_ROOT/app"
RESEARCH_ROOT="$RUNTIME_ROOT/research"
OUTPUT_ROOT="$RESEARCH_ROOT/spot_v4_entry_planner_persistent_episode_shadow_v1"
FRIX_ROOT="$RESEARCH_ROOT/frix_ops"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_DIR="$FRIX_ROOT/deployments/${TASK_ID}-${STAMP}"
UNIT="spot-v4-entry-planner-persistent-episode-shadow-v1.service"
TIMER="spot-v4-entry-planner-persistent-episode-shadow-v1.timer"

EPISODE_REL="screener_v33/spot_v4/persistent_setup_episode.py"
PLANNER_REL="screener_v33/spot_v4/entry_planner_shadow.py"
OUTCOME_REL="screener_v33/spot_v4/entry_planner_outcome.py"
RUNNER_REL="scripts/spot_v4_entry_planner_persistent_episode_shadow_v1.py"
TEST_REL="tests/test_spot_v4_entry_planner_persistent_episode_shadow_v1.py"
DOC_REL="docs/SPOT_V4_ENTRY_PLANNER_PERSISTENT_EPISODE_SHADOW_V1.md"
MATRIX_REL="screener_v33/spot_v4/strategy_matrix_shadow.py"

EPISODE_BLOB="7884ddd605b2a92c84fa1194f4a5b9f038dcf290"
PLANNER_BLOB="87ca2412fa588a85f632bb0f2df082249d1209f7"
OUTCOME_BLOB="4e194b56f294b5b1a4cbcee822078c8b5a8112c3"
RUNNER_BLOB="dd62173d1bc59f3a0e01819cf4cad57973d294fa"
TEST_BLOB="1b78e0aa32fdce3649435380ec738b1ccb8bcb9d"
DOC_BLOB="7dd7ee5e2954a739717ff6d9df45d77b6930b156"
MATRIX_BASELINE_BLOB="1cd5860ba36816217036d2b38d4c6e56b40e3067"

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

ACTUAL_HEAD="$(git rev-parse HEAD)"
echo "EXPECTED_SHA=$EXPECTED_SHA"
echo "ACTUAL_HEAD=$ACTUAL_HEAD"
[[ "$ACTUAL_HEAD" == "$EXPECTED_SHA" ]]
[[ -z "$(git status --porcelain)" ]]
echo "SOURCE_GIT_GATE=PASS"

for pair in \
  "$EPISODE_REL:$EPISODE_BLOB" \
  "$PLANNER_REL:$PLANNER_BLOB" \
  "$OUTCOME_REL:$OUTCOME_BLOB" \
  "$RUNNER_REL:$RUNNER_BLOB" \
  "$TEST_REL:$TEST_BLOB" \
  "$DOC_REL:$DOC_BLOB" \
  "$MATRIX_REL:$MATRIX_BASELINE_BLOB"
do
  file="${pair%%:*}"
  expected="${pair##*:}"
  actual="$(git hash-object "$file")"
  echo "SOURCE_BLOB file=$file expected=$expected actual=$actual"
  [[ "$actual" == "$expected" ]]
done
echo "SOURCE_BLOB_GATE=PASS"

RUNTIME_MATRIX_BLOB="$(git hash-object "$APP_ROOT/$MATRIX_REL")"
echo "RUNTIME_MATRIX_BLOB_BEFORE=$RUNTIME_MATRIX_BLOB"
[[ "$RUNTIME_MATRIX_BLOB" == "$MATRIX_BASELINE_BLOB" ]]

python3 -m py_compile \
  "$EPISODE_REL" "$PLANNER_REL" "$OUTCOME_REL" "$RUNNER_REL" "$TEST_REL"
bash -n "$0"
echo "STATIC_VALIDATION=PASS"

PY="$RUNTIME_ROOT/.venv/bin/python3"
[[ -x "$PY" ]]
PYTHONPATH="$SOURCE_ROOT" "$PY" - "$SOURCE_ROOT/$TEST_REL" <<'PY' | tee "$EVIDENCE_DIR/targeted-selftest.txt"
import importlib.util
import pathlib
import sys
import tempfile

path = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("entry_planner_v1_tests", path)
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

cases = [
    ("episode_persistence", mod.test_episode_reuses_same_hypothesis_but_not_symbol_only),
    ("causal_complete_plan", mod.test_complete_fast_momentum_plan_uses_only_causal_geometry),
    ("lookahead_fail_closed", mod.test_lookahead_timestamp_fails_closed),
    ("pending_retest_fill", mod.test_pending_retest_requires_break_then_forward_retest),
]
for name, fn in cases:
    fn()
    print(f"PASS {name}")
with tempfile.TemporaryDirectory() as td:
    mod.test_runner_first_cycle_sets_watermark_and_never_backfills(pathlib.Path(td))
print("PASS activation_no_backfill")
print("TARGETED_SELFTEST=5/5_PASS")
PY

echo "TARGETED_SELFTEST=PASS"

python3 - "$RESEARCH_ROOT/spot_v4_strategy_matrix_shadow_v1/latest_summary.json" "$EVIDENCE_DIR/matrix-baseline.json" <<'PY'
import json, pathlib, sys
src=pathlib.Path(sys.argv[1]); dst=pathlib.Path(sys.argv[2])
if not src.is_file(): raise SystemExit("MATRIX_SUMMARY_MISSING")
p=json.loads(src.read_text())
assert p.get("model")=="SPOT_V4_STRATEGY_MATRIX_SHADOW_V1"
assert p.get("execution_effect")=="NONE"
assert p.get("production_mutation") is False
assert p.get("strategy_mutation") is False
assert p.get("ready_mutation") is False
assert p.get("telegram_mutation") is False
assert p.get("live_order_change") is False
assert p.get("selection_uses_outcome") is False
dst.write_text(json.dumps({
  "observed_at":p.get("observed_at"),
  "source_counts":p.get("source_counts"),
  "active_match_count":p.get("active_match_count"),
  "contract_pass":True,
},indent=2,sort_keys=True)+"\n")
print("MATRIX_BASELINE_CONTRACT=PASS")
PY

if [[ -e "$OUTPUT_ROOT/activation.json" ]]; then
  echo "ERROR=ENTRY_PLANNER_ACTIVATION_ALREADY_EXISTS"
  exit 73
fi
if [[ -d "$OUTPUT_ROOT" ]] && find "$OUTPUT_ROOT" -mindepth 1 -print -quit | grep -q .; then
  echo "ERROR=ENTRY_PLANNER_OUTPUT_ROOT_NOT_EMPTY"
  exit 74
fi
mkdir -p "$OUTPUT_ROOT"

install -D -m 0644 "$EPISODE_REL" "$APP_ROOT/$EPISODE_REL"
install -D -m 0644 "$PLANNER_REL" "$APP_ROOT/$PLANNER_REL"
install -D -m 0644 "$OUTCOME_REL" "$APP_ROOT/$OUTCOME_REL"
install -D -m 0755 "$RUNNER_REL" "$APP_ROOT/$RUNNER_REL"
install -D -m 0644 "$DOC_REL" "$APP_ROOT/$DOC_REL"

for pair in \
  "$EPISODE_REL:$EPISODE_BLOB" \
  "$PLANNER_REL:$PLANNER_BLOB" \
  "$OUTCOME_REL:$OUTCOME_BLOB" \
  "$RUNNER_REL:$RUNNER_BLOB"
do
  file="${pair%%:*}"
  expected="${pair##*:}"
  actual="$(git hash-object "$APP_ROOT/$file")"
  echo "RUNTIME_BLOB file=$file expected=$expected actual=$actual"
  [[ "$actual" == "$expected" ]]
done
[[ "$(git hash-object "$APP_ROOT/$MATRIX_REL")" == "$MATRIX_BASELINE_BLOB" ]]
echo "RUNTIME_SOURCE_BLOB_PARITY=PASS"

cat > "/etc/systemd/system/$UNIT" <<EOF
[Unit]
Description=Spot V4 Entry Planner + Persistent Episode Shadow V1
After=network-online.target spot-v4-strategy-matrix-shadow-v1.service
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
Description=Run Spot V4 Entry Planner + Persistent Episode Shadow V1 every 5 minutes

[Timer]
OnCalendar=*-*-* *:00/5:00
Persistent=true
RandomizedDelaySec=15
Unit=spot-v4-entry-planner-persistent-episode-shadow-v1.service

[Install]
WantedBy=timers.target
EOF

systemctl daemon-reload
systemctl start "$UNIT"
[[ -s "$OUTPUT_ROOT/activation.json" ]]
[[ -s "$OUTPUT_ROOT/latest_summary.json" ]]
cp "$OUTPUT_ROOT/latest_summary.json" "$EVIDENCE_DIR/first-cycle.json"

python3 - "$OUTPUT_ROOT/activation.json" "$EVIDENCE_DIR/first-cycle.json" <<'PY'
import json, pathlib, sys
activation=json.loads(pathlib.Path(sys.argv[1]).read_text())
summary=json.loads(pathlib.Path(sys.argv[2]).read_text())
assert activation.get("historical_backfill") is False
assert activation.get("selection_uses_outcome") is False
assert summary.get("model")=="SPOT_V4_ENTRY_PLANNER_PERSISTENT_EPISODE_SHADOW_V1"
assert summary.get("status")=="ACTIVATED_NO_BACKFILL"
assert summary.get("execution_effect")=="NONE"
assert summary.get("historical_backfill") is False
assert summary.get("forward_only") is True
assert summary.get("production_mutation") is False
assert summary.get("strategy_mutation") is False
assert summary.get("ready_mutation") is False
assert summary.get("telegram_mutation") is False
assert summary.get("paper_mutation") is False
assert summary.get("live_order_change") is False
assert summary.get("market_fetch") is False
assert summary.get("selection_uses_outcome") is False
print("FIRST_CYCLE_CONTRACT=PASS")
print("ACTIVATION_WATERMARK_AT="+str(summary.get("activation_watermark_at")))
PY

if [[ -d "$OUTPUT_ROOT/episodes" ]] && find "$OUTPUT_ROOT/episodes" -type f -name '*.json' -print -quit | grep -q .; then
  echo "ERROR=HISTORICAL_EPISODE_CREATED_ON_FIRST_CYCLE"
  exit 75
fi
echo "FIRST_CYCLE_NO_HISTORICAL_EPISODES=PASS"

systemctl enable --now "$TIMER"
systemctl is-enabled "$TIMER" | tee "$EVIDENCE_DIR/timer-enabled.txt"
systemctl is-active "$TIMER" | tee "$EVIDENCE_DIR/timer-active.txt"
systemctl show "$UNIT" -p LoadState -p Result -p ExecMainStatus --no-pager | tee "$EVIDENCE_DIR/service-status.txt"

[[ "$(git hash-object "$APP_ROOT/$MATRIX_REL")" == "$MATRIX_BASELINE_BLOB" ]]
echo "MATRIX_RUNTIME_UNCHANGED=PASS"

MODULE_SHA="$(sha256sum "$APP_ROOT/$PLANNER_REL" | awk '{print $1}')"
RUNNER_SHA="$(sha256sum "$APP_ROOT/$RUNNER_REL" | awk '{print $1}')"
cat > "$EVIDENCE_DIR/manifest.json" <<EOF
{
  "task_id": "$TASK_ID",
  "git_deploy_sha": "$EXPECTED_SHA",
  "source_blob_gate": true,
  "runtime_source_blob_parity": true,
  "targeted_selftest": "5/5_PASS",
  "first_cycle_contract": "PASS",
  "first_cycle_no_historical_episodes": true,
  "forward_only": true,
  "historical_backfill": false,
  "execution_effect": "NONE",
  "strategy_matrix_runtime_unchanged": true,
  "geometry_provider": "NONE_EXACT_DETECTION_TIME_YET",
  "missing_geometry_behavior": "EVIDENCE_MISSING",
  "production_mutation": false,
  "strategy_mutation": false,
  "ready_mutation": false,
  "telegram_mutation": false,
  "paper_mutation": false,
  "live_order_change": false,
  "market_fetch": false,
  "selection_uses_outcome": false,
  "planner_sha256": "$MODULE_SHA",
  "runner_sha256": "$RUNNER_SHA",
  "final_verdict": "PASS_CONTROLLED_DEPLOY"
}
EOF
cp "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/entry_planner_persistent_episode_shadow_v1_latest.json"
chmod 0644 "$OUTPUT_ROOT/activation.json" "$OUTPUT_ROOT/latest_summary.json" "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/entry_planner_persistent_episode_shadow_v1_latest.json"

echo "GIT_DEPLOY_SHA=$EXPECTED_SHA"
echo "TARGETED_SELFTEST=5/5_PASS"
echo "FIRST_CYCLE_CONTRACT=PASS"
echo "HISTORICAL_BACKFILL=NO"
echo "MATRIX_RUNTIME_UNCHANGED=YES"
echo "READY_MUTATION=NO"
echo "TELEGRAM_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "GEOMETRY_PROVIDER=NONE_EXACT_DETECTION_TIME_YET"
echo "EVIDENCE_DIR=$EVIDENCE_DIR"
echo "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"
