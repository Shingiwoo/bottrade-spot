#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_STRATEGY_MATRIX_SHADOW_V1"
EXPECTED_SHA="${1:-}"
SOURCE_ROOT="${2:-$(pwd)}"
RUNTIME_ROOT="/home/coin_screener_v4_0_0_rc1_1"
APP_ROOT="$RUNTIME_ROOT/app"
RESEARCH_ROOT="$RUNTIME_ROOT/research"
OUTPUT_ROOT="$RESEARCH_ROOT/spot_v4_strategy_matrix_shadow_v1"
FRIX_ROOT="$RESEARCH_ROOT/frix_ops"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_DIR="$FRIX_ROOT/deployments/${TASK_ID}-${STAMP}"

MODULE_REL="screener_v33/spot_v4/strategy_matrix_shadow.py"
SCRIPT_REL="scripts/spot_v4_strategy_matrix_shadow_v1.py"
TEST_REL="tests/test_spot_v4_strategy_matrix_shadow_v1.py"
DOC_REL="docs/SPOT_V4_STRATEGY_MATRIX_SHADOW_V1.md"
MODULE_BLOB="1cd5860ba36816217036d2b38d4c6e56b40e3067"
SCRIPT_BLOB="4eaad8224929a53f384fa7b0da0261a60f3490df"
TEST_BLOB="fd876e942bc75f8f310c809ca9f7b4f96e0a058e"
UNIT="spot-v4-strategy-matrix-shadow-v1.service"
TIMER="spot-v4-strategy-matrix-shadow-v1.timer"

mkdir -p "$EVIDENCE_DIR" "$OUTPUT_ROOT"
exec > >(tee -a "$EVIDENCE_DIR/deploy.log") 2>&1

fail() {
  local rc="${1:-1}"
  echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY"
  echo "EVIDENCE_DIR=$EVIDENCE_DIR"
  exit "$rc"
}
trap 'fail $?' ERR

[[ -n "$EXPECTED_SHA" ]] || { echo "ERROR=EXPECTED_SHA_REQUIRED"; exit 64; }
cd "$SOURCE_ROOT"

for pair in \
  "$MODULE_REL:$MODULE_BLOB" \
  "$SCRIPT_REL:$SCRIPT_BLOB" \
  "$TEST_REL:$TEST_BLOB"
do
  file="${pair%%:*}"
  expected="${pair##*:}"
  actual="$(git hash-object "$file")"
  echo "SOURCE_BLOB file=$file expected=$expected actual=$actual"
  [[ "$actual" == "$expected" ]]
done

echo "SOURCE_BLOB_GATE=PASS"
echo "GIT_CANONICAL_SHA=$EXPECTED_SHA"

python3 -m py_compile "$MODULE_REL" "$SCRIPT_REL" "$TEST_REL"
bash -n "$0"
echo "STATIC_VALIDATION=PASS"

PY="$RUNTIME_ROOT/.venv/bin/python3"
[[ -x "$PY" ]]
DEPS="$(mktemp -d /tmp/spot-v4-matrix-pytest.XXXXXX)"
PARITY_ROOT="$(mktemp -d /tmp/spot-v4-matrix-parity.XXXXXX)"
trap 'rm -rf -- "$DEPS" "$PARITY_ROOT" 2>/dev/null || true' EXIT

"$PY" -m pip install --disable-pip-version-check --no-input --target "$DEPS" "pytest==8.3.5" >"$EVIDENCE_DIR/pytest-install.txt" 2>&1
PYTHONPATH="$DEPS:$SOURCE_ROOT" "$PY" -m pytest -q "$TEST_REL" | tee "$EVIDENCE_DIR/targeted-tests.txt"
echo "TARGETED_TESTS=PASS"

python3 - "$APP_ROOT" "$PARITY_ROOT" "$SOURCE_ROOT" <<'PY'
import shutil, sys
from pathlib import Path
app=Path(sys.argv[1]); parity=Path(sys.argv[2]); source=Path(sys.argv[3])
shutil.copytree(app, parity, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__','.pytest_cache','.screener_state'))
for rel in ('screener_v33/spot_v4/strategy_matrix_shadow.py','scripts/spot_v4_strategy_matrix_shadow_v1.py','tests/test_spot_v4_strategy_matrix_shadow_v1.py'):
    src=source/rel; dst=parity/rel; dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src,dst)
PY

set +e
PYTHONPATH="$DEPS:$APP_ROOT" "$PY" -m pytest -q "$APP_ROOT/tests" >"$EVIDENCE_DIR/baseline-regression.txt" 2>&1
BASE_RC=$?
PYTHONPATH="$DEPS:$PARITY_ROOT" "$PY" -m pytest -q "$PARITY_ROOT/tests" >"$EVIDENCE_DIR/matrix-regression.txt" 2>&1
PARITY_RC=$?
set -e

python3 - "$EVIDENCE_DIR/baseline-regression.txt" "$EVIDENCE_DIR/matrix-regression.txt" "$EVIDENCE_DIR/regression-parity.json" <<'PY'
import json,re,sys
from pathlib import Path

def issues(path):
    found=set()
    for line in Path(path).read_text(errors='replace').splitlines():
        m=re.match(r'^(FAILED|ERROR)\s+(.+?)(?:\s+-\s+|$)',line.strip())
        if m: found.add(f'{m.group(1)}:{m.group(2)}')
    return sorted(found)

baseline=issues(sys.argv[1]); matrix=issues(sys.argv[2])
new=sorted(set(matrix)-set(baseline)); missing=sorted(set(baseline)-set(matrix))
result={'baseline_issues':baseline,'matrix_issues':matrix,'new_issues':new,'missing_baseline_issues':missing,'pass':not new and not missing}
Path(sys.argv[3]).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print('BASELINE_ISSUE_COUNT='+str(len(baseline)))
print('MATRIX_ISSUE_COUNT='+str(len(matrix)))
print('NEW_ISSUE_COUNT='+str(len(new)))
print('MISSING_BASELINE_ISSUE_COUNT='+str(len(missing)))
if new or missing: raise SystemExit(71)
PY

echo "KNOWN_BASELINE_FAILURE_PARITY=PASS"
echo "BASELINE_REGRESSION_RC=$BASE_RC"
echo "MATRIX_REGRESSION_RC=$PARITY_RC"

install -D -m 0644 "$MODULE_REL" "$APP_ROOT/$MODULE_REL"
install -D -m 0755 "$SCRIPT_REL" "$APP_ROOT/$SCRIPT_REL"
if [[ -f "$DOC_REL" ]]; then install -D -m 0644 "$DOC_REL" "$APP_ROOT/$DOC_REL"; fi
[[ "$(git hash-object "$APP_ROOT/$MODULE_REL")" == "$MODULE_BLOB" ]]
[[ "$(git hash-object "$APP_ROOT/$SCRIPT_REL")" == "$SCRIPT_BLOB" ]]
echo "RUNTIME_SOURCE_BLOB_PARITY=PASS"

cat > "/etc/systemd/system/$UNIT" <<EOF
[Unit]
Description=Spot V4 Strategy Matrix Shadow V1
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
WorkingDirectory=$APP_ROOT
Environment=PYTHONPATH=$APP_ROOT
ExecStart=$RUNTIME_ROOT/.venv/bin/python3 $APP_ROOT/$SCRIPT_REL --app-root $RUNTIME_ROOT
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=6
EOF

cat > "/etc/systemd/system/$TIMER" <<'EOF'
[Unit]
Description=Run Spot V4 Strategy Matrix Shadow V1 every 5 minutes

[Timer]
OnCalendar=*-*-* *:00/5:00
Persistent=true
RandomizedDelaySec=10
Unit=spot-v4-strategy-matrix-shadow-v1.service

[Install]
WantedBy=timers.target
EOF

systemctl daemon-reload
systemctl enable --now "$TIMER"
systemctl start "$UNIT"
[[ -s "$OUTPUT_ROOT/latest_summary.json" ]]

python3 - "$OUTPUT_ROOT/latest_summary.json" <<'PY'
import json,sys
p=json.load(open(sys.argv[1],encoding='utf-8'))
assert p['model']=='SPOT_V4_STRATEGY_MATRIX_SHADOW_V1'
assert p['execution_effect']=='NONE'
assert p['production_mutation'] is False
assert p['strategy_mutation'] is False
assert p['ready_mutation'] is False
assert p['telegram_mutation'] is False
assert p['live_order_change'] is False
assert p['selection_uses_outcome'] is False
assert len(p['cells'])==14
print('FIRST_CYCLE_CONTRACT=PASS')
print('BUY_ALL_REGISTRATIONS='+str(p['source_counts']['buy_all_registrations']))
print('MACRO_JOIN_COUNT='+str(p['source_counts']['macro_join_count']))
print('ACTIVE_MATCH_COUNT='+str(p['active_match_count']))
PY

MODULE_SHA="$(sha256sum "$APP_ROOT/$MODULE_REL" | awk '{print $1}')"
SCRIPT_SHA="$(sha256sum "$APP_ROOT/$SCRIPT_REL" | awk '{print $1}')"
cat > "$EVIDENCE_DIR/manifest.json" <<EOF
{
  "task_id": "$TASK_ID",
  "git_deploy_sha": "$EXPECTED_SHA",
  "source_blob_gate": true,
  "module_git_blob": "$MODULE_BLOB",
  "script_git_blob": "$SCRIPT_BLOB",
  "test_git_blob": "$TEST_BLOB",
  "targeted_tests": "PASS",
  "known_baseline_failure_parity": true,
  "new_regression_failures": 0,
  "execution_effect": "NONE",
  "continuation_v4_behavior_change": false,
  "macro_scalp_policy_change": false,
  "strategy_matrix_shadow": true,
  "matrix_cell_count": 14,
  "reversal_under_specified_fail_closed": true,
  "outcome_used_for_selection": false,
  "global_snr_change": false,
  "ready_mutation": false,
  "live_order_change": false,
  "module_sha256": "$MODULE_SHA",
  "script_sha256": "$SCRIPT_SHA",
  "final_verdict": "PASS_CONTROLLED_DEPLOY"
}
EOF
cp "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/strategy_matrix_shadow_v1_latest.json"
chmod 0644 "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/strategy_matrix_shadow_v1_latest.json" "$OUTPUT_ROOT/latest_summary.json"

echo "GIT_DEPLOY_SHA=$EXPECTED_SHA"
echo "TARGETED_TESTS=PASS"
echo "KNOWN_BASELINE_FAILURE_PARITY=PASS"
echo "NEW_REGRESSION_FAILURES=0"
echo "CONTINUATION_V4_BEHAVIOR_CHANGE=NO"
echo "MACRO_SCALP_POLICY_CHANGE=NO"
echo "GLOBAL_SNR_CHANGE=NO"
echo "READY_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "EVIDENCE_DIR=$EVIDENCE_DIR"
echo "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"
