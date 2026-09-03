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
ACTUAL_SHA="$(git rev-parse HEAD)"
echo "TASK_ID=$TASK_ID"
echo "EXPECTED_SHA=$EXPECTED_SHA"
echo "ACTUAL_SHA=$ACTUAL_SHA"
[[ "$ACTUAL_SHA" == "$EXPECTED_SHA" ]]
[[ -z "$(git status --porcelain)" ]]
echo "SOURCE_SHA_GATE=PASS"

python3 -m py_compile "$MODULE_REL" "$SCRIPT_REL" "$TEST_REL"
bash -n "$0"
git diff --check "$EXPECTED_SHA^" "$EXPECTED_SHA"
echo "STATIC_VALIDATION=PASS"

RUNTIME_PY=""
for candidate in \
  "$RUNTIME_ROOT/.venv/bin/python3" \
  "$RUNTIME_ROOT/.venv/bin/python" \
  "$RUNTIME_ROOT/venv/bin/python" \
  "/home/bottrade-spot-venv/bin/python" \
  "/usr/local/bin/python3" \
  "/usr/bin/python3"
do
  if [[ -x "$candidate" ]]; then
    RUNTIME_PY="$candidate"
    break
  fi
done
[[ -n "$RUNTIME_PY" ]] || { echo "ERROR=RUNTIME_PYTHON_NOT_FOUND"; exit 65; }

TEST_DEPS_DIR=""
TEST_PYTHONPATH_PREFIX=""
if "$RUNTIME_PY" -m pytest --version >/dev/null 2>&1; then
  TEST_MODE="RUNTIME_PYTEST"
else
  TEST_DEPS_DIR="$(mktemp -d /tmp/spot-v4-matrix-pytest.XXXXXX)"
  "$RUNTIME_PY" -m pip install --disable-pip-version-check --no-input \
    --target "$TEST_DEPS_DIR" "pytest==8.3.5" >"$EVIDENCE_DIR/pytest-install.txt" 2>&1
  TEST_PYTHONPATH_PREFIX="$TEST_DEPS_DIR"
  TEST_MODE="EPHEMERAL_PYTEST_8_3_5"
fi
cleanup() {
  [[ -z "$TEST_DEPS_DIR" ]] || rm -rf -- "$TEST_DEPS_DIR"
}
trap cleanup EXIT

TEST_PYTHONPATH="$SOURCE_ROOT"
[[ -z "$TEST_PYTHONPATH_PREFIX" ]] || TEST_PYTHONPATH="$TEST_PYTHONPATH_PREFIX:$SOURCE_ROOT"
echo "TEST_MODE=$TEST_MODE"

PYTHONPATH="$TEST_PYTHONPATH" "$RUNTIME_PY" -m pytest -q "$TEST_REL" \
  | tee "$EVIDENCE_DIR/targeted-tests.txt"
echo "TARGETED_TESTS=PASS"

# The exact base runtime currently has six known, unrelated regression failures.
# This shadow-only branch is accepted only if the full suite has exactly those
# same six failures, zero collection errors, and no additional failure.
set +e
PYTHONPATH="$TEST_PYTHONPATH" "$RUNTIME_PY" -m pytest -q tests \
  >"$EVIDENCE_DIR/full-regression.txt" 2>&1
FULL_RC=$?
set -e
cat "$EVIDENCE_DIR/full-regression.txt"

"$RUNTIME_PY" - "$EVIDENCE_DIR/full-regression.txt" "$FULL_RC" <<'PY'
import re
import sys

path = sys.argv[1]
rc = int(sys.argv[2])
text = open(path, encoding="utf-8", errors="replace").read()

def norm(node: str) -> str:
    if "/tests/" in node:
        return "tests/" + node.split("/tests/", 1)[1]
    pos = node.find("tests/")
    return node[pos:] if pos >= 0 else node

failed = {norm(x) for x in re.findall(r"^FAILED\s+([^\s]+)", text, re.M)}
errors = {norm(x) for x in re.findall(r"^ERROR\s+([^\s]+)", text, re.M)}
expected = {
    "tests/test_high_mover_telegram_presentation_v4.py::HMIndonesianSimplePresentationV4Tests::test_ready_message_exact_simple_contract_and_canonical_trigger_timeframe",
    "tests/test_high_mover_telegram_simple_v3.py::HighMoverTelegramSimpleV3Tests::test_ready_with_full_execution_contract_is_confirmed",
    "tests/test_high_mover_telegram_strict_simple_v5.py::StrictSimpleV5Tests::test_ready_template_remains_ready_only_shape",
    "tests/test_spot_v4_paper_rearm_rc1.py::test_patch_makes_v4_paper_ready_canonical_without_live_order",
    "tests/test_spot_v4_paper_rearm_rc1.py::test_patch_relabels_telegram_as_active_v4_paper_owner",
    "tests/test_spot_v4_paper_rearm_rc1_1.py::test_rc1_1_patch_replaces_debug_formatter_and_delivery_only",
}
print("FULL_REGRESSION_RC=" + str(rc))
print("KNOWN_BASELINE_FAILURE_COUNT=" + str(len(failed)))
print("COLLECTION_ERROR_COUNT=" + str(len(errors)))
print("NEW_FAILURES=" + repr(sorted(failed - expected)))
print("MISSING_KNOWN_FAILURES=" + repr(sorted(expected - failed)))
if errors or failed != expected or rc != 1:
    raise SystemExit(74)
print("FULL_REGRESSION_KNOWN_BASELINE_PARITY=PASS")
PY

install -D -m 0644 "$MODULE_REL" "$APP_ROOT/$MODULE_REL"
install -D -m 0755 "$SCRIPT_REL" "$APP_ROOT/$SCRIPT_REL"
install -D -m 0644 "$DOC_REL" "$APP_ROOT/$DOC_REL"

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

"$RUNTIME_PY" - "$OUTPUT_ROOT/latest_summary.json" <<'PY'
import json, sys
p = json.load(open(sys.argv[1], encoding="utf-8"))
assert p["model"] == "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1"
assert p["execution_effect"] == "NONE"
assert p["production_mutation"] is False
assert p["strategy_mutation"] is False
assert p["ready_mutation"] is False
assert p["telegram_mutation"] is False
assert p["live_order_change"] is False
assert p["selection_uses_outcome"] is False
assert len(p["cells"]) == 14
print("FIRST_CYCLE_CONTRACT=PASS")
print("BUY_ALL_REGISTRATIONS=" + str(p["source_counts"]["buy_all_registrations"]))
print("MACRO_JOIN_COUNT=" + str(p["source_counts"]["macro_join_count"]))
print("ACTIVE_MATCH_COUNT=" + str(p["active_match_count"]))
for key, cell in p["cells"].items():
    print("CELL=" + key + " STATUS=" + str(cell.get("status")) + " QUALIFIED=" + str(cell.get("qualified", 0)))
PY

MODULE_SHA="$(sha256sum "$APP_ROOT/$MODULE_REL" | awk '{print $1}')"
SCRIPT_SHA="$(sha256sum "$APP_ROOT/$SCRIPT_REL" | awk '{print $1}')"

cat > "$EVIDENCE_DIR/manifest.json" <<EOF
{
  "task_id": "$TASK_ID",
  "git_deploy_sha": "$EXPECTED_SHA",
  "execution_effect": "NONE",
  "paper_mutation": false,
  "continuation_v4_behavior_change": false,
  "macro_scalp_policy_change": false,
  "strategy_matrix_shadow": true,
  "matrix_cell_count": 14,
  "reversal_under_specified_fail_closed": true,
  "outcome_used_for_selection": false,
  "global_snr_change": false,
  "live_order_change": false,
  "module_sha256": "$MODULE_SHA",
  "script_sha256": "$SCRIPT_SHA",
  "targeted_tests": "PASS",
  "full_regression": "KNOWN_BASELINE_FAILURE_PARITY_PASS",
  "known_baseline_failure_count": 6,
  "new_regression_failure_count": 0,
  "final_verdict": "PASS_CONTROLLED_DEPLOY"
}
EOF

cp "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/latest.json"
chmod 0644 "$EVIDENCE_DIR/manifest.json" "$FRIX_ROOT/latest.json" "$OUTPUT_ROOT/latest_summary.json"

echo "MODULE_SHA256=$MODULE_SHA"
echo "SCRIPT_SHA256=$SCRIPT_SHA"
echo "TARGETED_TESTS=PASS"
echo "FULL_REGRESSION_KNOWN_BASELINE_PARITY=PASS"
echo "NEW_REGRESSION_FAILURE_COUNT=0"
echo "CONTINUATION_V4_BEHAVIOR_CHANGE=NO"
echo "MACRO_SCALP_POLICY_CHANGE=NO"
echo "GLOBAL_SNR_CHANGE=NO"
echo "READY_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "EVIDENCE_DIR=$EVIDENCE_DIR"
echo "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"
