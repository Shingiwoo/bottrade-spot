#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_MACRO_SCALP_OBSERVER_REJECTION_V1"
DEPLOY_SHA="${1:-}"
BRANCH="fix/spot-v4-macro-scalp-observer-rejection-v1"
SYNC_ROOT="${SPOT_SYNC_ROOT:-/home/bottrade-spot-sync}"
RUNTIME_ROOT="${SPOT_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
APP_ROOT="${RUNTIME_ROOT}/app"
STATE_ROOT="${RUNTIME_ROOT}/research/spot_v4_multi_strategy_paper_v1"
FRIX_ROOT="${RUNTIME_ROOT}/research/frix_ops"
SERVICE="spot-v4-multi-strategy-paper-v1.service"
TIMER="spot-v4-multi-strategy-paper-v1.timer"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEPLOYMENT_ID="${TASK_ID}-${STAMP}"
EVIDENCE_DIR="${FRIX_ROOT}/deployments/${DEPLOYMENT_ID}"
BACKUP_DIR="${EVIDENCE_DIR}/backup"
WORKTREE=""
TEST_DEPS_DIR=""
TEST_PYTHONPATH_PREFIX=""
TEST_PYTHON_MODE=""
CURRENT_STAGE="BOOTSTRAP"

if [[ ! "${DEPLOY_SHA}" =~ ^[0-9a-f]{40}$ ]]; then
  echo "ERROR=EXACT_40_HEX_DEPLOY_SHA_REQUIRED" >&2
  exit 2
fi

if [[ "$(id -u)" -ne 0 ]]; then
  echo "ERROR=ROOT_REQUIRED_FOR_CONTROLLED_INSTALL" >&2
  exit 2
fi

mkdir -p "${EVIDENCE_DIR}" "${BACKUP_DIR}" "${STATE_ROOT}"

cleanup() {
  if [[ -n "${WORKTREE}" && -d "${WORKTREE}" ]]; then
    git -C "${SYNC_ROOT}" worktree remove --force "${WORKTREE}" >/dev/null 2>&1 || true
  fi
  if [[ "${TEST_DEPS_DIR}" == /tmp/spot-v4-pytest.* && -d "${TEST_DEPS_DIR}" ]]; then
    rm -rf -- "${TEST_DEPS_DIR}"
  fi
}
trap cleanup EXIT

failure_summary() {
  local exit_code="$?"
  local evidence
  trap - ERR
  set +e
  echo "======================================================================" >&2
  echo "${TASK_ID} — BLOCKED" >&2
  echo "======================================================================" >&2
  echo "GIT_DEPLOY_SHA=${DEPLOY_SHA}" >&2
  echo "FAILED_STAGE=${CURRENT_STAGE}" >&2
  echo "EXIT_CODE=${exit_code}" >&2
  for evidence in \
    test-python-probe.txt \
    pytest-bootstrap.txt \
    compile.txt \
    targeted-tests.txt \
    full-tests.txt \
    timer-enable.txt \
    first-cycle.txt; do
    if [[ -s "${EVIDENCE_DIR}/${evidence}" ]]; then
      echo "===== ${evidence} (tail) =====" >&2
      tail -n 30 "${EVIDENCE_DIR}/${evidence}" >&2
    fi
  done
  echo "EVIDENCE_DIR=${EVIDENCE_DIR}" >&2
  echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY" >&2
  exit "${exit_code}"
}
trap failure_summary ERR

choose_runtime_python() {
  local candidate
  for candidate in \
    "${SPOT_PYTHON_BIN:-}" \
    "${RUNTIME_ROOT}/venv/bin/python" \
    "${RUNTIME_ROOT}/.venv/bin/python" \
    "/home/bottrade-spot-venv/bin/python" \
    "/usr/bin/python3"; do
    if [[ -n "${candidate}" && -x "${candidate}" ]]; then
      printf '%s\n' "${candidate}"
      return 0
    fi
  done
  return 1
}

RUNTIME_PYTHON_BIN="$(choose_runtime_python)" || {
  echo "ERROR=PYTHON_RUNTIME_NOT_FOUND" >&2
  exit 2
}

test_python_candidates() {
  printf '%s\n' \
    "${SPOT_TEST_PYTHON_BIN:-}" \
    "${SYNC_ROOT}/.venv/bin/python" \
    "/home/bottrade-spot-venv/bin/python" \
    "${RUNTIME_ROOT}/venv/bin/python" \
    "${RUNTIME_ROOT}/.venv/bin/python" \
    "/usr/local/bin/python3" \
    "/usr/bin/python3"
}

probe_test_pythons() {
  local candidate
  while IFS= read -r candidate; do
    [[ -n "${candidate}" ]] || continue
    if [[ ! -x "${candidate}" ]]; then
      printf '%s\tNOT_EXECUTABLE\n' "${candidate}"
    elif "${candidate}" -m pytest --version >/dev/null 2>&1; then
      printf '%s\tPYTEST_AVAILABLE\n' "${candidate}"
    else
      printf '%s\tPYTEST_MISSING\n' "${candidate}"
    fi
  done < <(test_python_candidates)
}

choose_test_python() {
  local candidate
  while IFS= read -r candidate; do
    [[ -n "${candidate}" ]] || continue
    if [[ -x "${candidate}" ]] \
      && "${candidate}" -m pytest --version >/dev/null 2>&1; then
      printf '%s\n' "${candidate}"
      return 0
    fi
  done < <(test_python_candidates)
  return 1
}

probe_test_pythons >"${EVIDENCE_DIR}/test-python-probe.txt"
if TEST_PYTHON_BIN="$(choose_test_python)"; then
  TEST_PYTHON_MODE="EXISTING_PYTEST_INTERPRETER"
else
  CURRENT_STAGE="EPHEMERAL_PYTEST_BOOTSTRAP"
  TEST_DEPS_DIR="$(mktemp -d /tmp/spot-v4-pytest.XXXXXX)"
  if ! "${RUNTIME_PYTHON_BIN}" -m pip install \
    --disable-pip-version-check \
    --no-input \
    --target "${TEST_DEPS_DIR}" \
    "pytest==8.3.5" \
    >"${EVIDENCE_DIR}/pytest-bootstrap.txt" 2>&1; then
    cat "${EVIDENCE_DIR}/test-python-probe.txt" >&2
    tail -n 30 "${EVIDENCE_DIR}/pytest-bootstrap.txt" >&2
    echo "ERROR=EPHEMERAL_PYTEST_BOOTSTRAP_FAILED" >&2
    echo "FAILED_STAGE=${CURRENT_STAGE}" >&2
    echo "EVIDENCE_DIR=${EVIDENCE_DIR}" >&2
    echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY" >&2
    exit 2
  fi
  if ! PYTHONPATH="${TEST_DEPS_DIR}" \
    "${RUNTIME_PYTHON_BIN}" -m pytest --version \
    >>"${EVIDENCE_DIR}/pytest-bootstrap.txt" 2>&1; then
    tail -n 30 "${EVIDENCE_DIR}/pytest-bootstrap.txt" >&2
    echo "ERROR=EPHEMERAL_PYTEST_VALIDATION_FAILED" >&2
    echo "FAILED_STAGE=${CURRENT_STAGE}" >&2
    echo "EVIDENCE_DIR=${EVIDENCE_DIR}" >&2
    echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY" >&2
    exit 2
  fi
  TEST_PYTHON_BIN="${RUNTIME_PYTHON_BIN}"
  TEST_PYTHONPATH_PREFIX="${TEST_DEPS_DIR}"
  TEST_PYTHON_MODE="EPHEMERAL_PINNED_PYTEST_TARGET"
fi

{
  echo "TASK_ID=${TASK_ID}"
  echo "DEPLOYMENT_ID=${DEPLOYMENT_ID}"
  echo "BRANCH=${BRANCH}"
  echo "GIT_DEPLOY_SHA=${DEPLOY_SHA}"
  echo "SYNC_ROOT=${SYNC_ROOT}"
  echo "RUNTIME_ROOT=${RUNTIME_ROOT}"
  echo "RUNTIME_PYTHON_BIN=${RUNTIME_PYTHON_BIN}"
  echo "TEST_PYTHON_BIN=${TEST_PYTHON_BIN}"
  echo "TEST_PYTHON_MODE=${TEST_PYTHON_MODE}"
  echo "PYTEST_PIN=8.3.5"
  echo "CONTINUATION_V4_BEHAVIOR_CHANGE=NO"
  echo "LIVE_ORDER_CHANGE=NO"
} >"${EVIDENCE_DIR}/precheck.txt"

CURRENT_STAGE="SOURCE_PRECHECK"
test -d "${SYNC_ROOT}/.git"
test -d "${APP_ROOT}"
CURRENT_STAGE="EXACT_SHA_FETCH"
git -C "${SYNC_ROOT}" fetch --no-tags origin "${DEPLOY_SHA}"
RESOLVED_SHA="$(git -C "${SYNC_ROOT}" rev-parse FETCH_HEAD^{commit})"
if [[ "${RESOLVED_SHA}" != "${DEPLOY_SHA}" ]]; then
  echo "ERROR=FETCHED_SHA_MISMATCH" >&2
  exit 3
fi

CURRENT_STAGE="ISOLATED_WORKTREE"
WORKTREE="$(mktemp -d /tmp/spot-v4-multi-strategy-v1.XXXXXX)"
git -C "${SYNC_ROOT}" worktree add --detach "${WORKTREE}" "${DEPLOY_SHA}"

for required in \
  screener_v33/spot_v4/multi_strategy_paper.py \
  scripts/spot_v4_multi_strategy_paper_v1.py \
  tests/test_spot_v4_multi_strategy_paper_lifecycle_v1.py \
  docs/SPOT_V4_MULTI_STRATEGY_PAPER_LIFECYCLE_V1.md; do
  test -f "${WORKTREE}/${required}"
done

CURRENT_STAGE="RUNTIME_COMPILE"
"${RUNTIME_PYTHON_BIN}" -m compileall -q \
  "${WORKTREE}/screener_v33/spot_v4/multi_strategy_paper.py" \
  "${WORKTREE}/scripts/spot_v4_multi_strategy_paper_v1.py" \
  >"${EVIDENCE_DIR}/compile.txt" 2>&1

CURRENT_STAGE="TARGETED_TESTS"
TEST_PYTHONPATH="${WORKTREE}"
if [[ -n "${TEST_PYTHONPATH_PREFIX}" ]]; then
  TEST_PYTHONPATH="${TEST_PYTHONPATH_PREFIX}:${WORKTREE}"
fi
(
  cd "${WORKTREE}"
  PYTHONPATH="${TEST_PYTHONPATH}" "${TEST_PYTHON_BIN}" -m pytest -q \
    tests/test_spot_v4_multi_strategy_paper_lifecycle_v1.py
) >"${EVIDENCE_DIR}/targeted-tests.txt" 2>&1

CURRENT_STAGE="FULL_REGRESSION"
(
  cd "${WORKTREE}"
  PYTHONPATH="${TEST_PYTHONPATH}" "${TEST_PYTHON_BIN}" -m pytest -q tests
) >"${EVIDENCE_DIR}/full-tests.txt" 2>&1

CURRENT_STAGE="RUNTIME_DIFF_AND_BACKUP"
git -C "${WORKTREE}" diff --no-index -- \
  "${APP_ROOT}/screener_v33/spot_v4/multi_strategy_paper.py" \
  "${WORKTREE}/screener_v33/spot_v4/multi_strategy_paper.py" \
  >"${EVIDENCE_DIR}/module.diff" 2>&1 || true
git -C "${WORKTREE}" diff --no-index -- \
  "${APP_ROOT}/scripts/spot_v4_multi_strategy_paper_v1.py" \
  "${WORKTREE}/scripts/spot_v4_multi_strategy_paper_v1.py" \
  >"${EVIDENCE_DIR}/script.diff" 2>&1 || true

for relative in \
  screener_v33/spot_v4/multi_strategy_paper.py \
  scripts/spot_v4_multi_strategy_paper_v1.py; do
  if [[ -f "${APP_ROOT}/${relative}" ]]; then
    mkdir -p "${BACKUP_DIR}/$(dirname "${relative}")"
    cp -a "${APP_ROOT}/${relative}" "${BACKUP_DIR}/${relative}"
  fi
done

if [[ -f "/etc/systemd/system/${SERVICE}" ]]; then
  cp -a "/etc/systemd/system/${SERVICE}" "${BACKUP_DIR}/${SERVICE}"
fi
if [[ -f "/etc/systemd/system/${TIMER}" ]]; then
  cp -a "/etc/systemd/system/${TIMER}" "${BACKUP_DIR}/${TIMER}"
fi

CURRENT_STAGE="RUNTIME_INSTALL"
install -D -m 0644 \
  "${WORKTREE}/screener_v33/spot_v4/multi_strategy_paper.py" \
  "${APP_ROOT}/screener_v33/spot_v4/multi_strategy_paper.py"
install -D -m 0755 \
  "${WORKTREE}/scripts/spot_v4_multi_strategy_paper_v1.py" \
  "${APP_ROOT}/scripts/spot_v4_multi_strategy_paper_v1.py"

CURRENT_STAGE="SYSTEMD_UNIT_INSTALL"
SERVICE_TMP="$(mktemp /tmp/spot-v4-multi-strategy-service.XXXXXX)"
TIMER_TMP="$(mktemp /tmp/spot-v4-multi-strategy-timer.XXXXXX)"
cat >"${SERVICE_TMP}" <<UNIT
[Unit]
Description=Spot V4 Multi-Strategy Paper Lifecycle V1
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=root
WorkingDirectory=${APP_ROOT}
Environment=PYTHONPATH=${APP_ROOT}
EnvironmentFile=-${APP_ROOT}/.env
ExecStart=${RUNTIME_PYTHON_BIN} ${APP_ROOT}/scripts/spot_v4_multi_strategy_paper_v1.py --app-root ${APP_ROOT} --state-root ${STATE_ROOT}
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=6
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT

cat >"${TIMER_TMP}" <<UNIT
[Unit]
Description=Run Spot V4 Multi-Strategy Paper Lifecycle V1 every minute

[Timer]
OnCalendar=*-*-* *:*:20
Persistent=true
RandomizedDelaySec=5
Unit=${SERVICE}

[Install]
WantedBy=timers.target
UNIT

install -m 0644 "${SERVICE_TMP}" "/etc/systemd/system/${SERVICE}"
install -m 0644 "${TIMER_TMP}" "/etc/systemd/system/${TIMER}"
rm -f "${SERVICE_TMP}" "${TIMER_TMP}"

CURRENT_STAGE="TIMER_ENABLE"
systemctl daemon-reload
systemctl enable --now "${TIMER}" >"${EVIDENCE_DIR}/timer-enable.txt" 2>&1
CURRENT_STAGE="FIRST_FORWARD_CYCLE"
systemctl start "${SERVICE}" >"${EVIDENCE_DIR}/first-cycle.txt" 2>&1
systemctl is-active "${TIMER}" >"${EVIDENCE_DIR}/timer-active.txt"
systemctl status "${SERVICE}" --no-pager -l >"${EVIDENCE_DIR}/service-status.txt" 2>&1 || true

CURRENT_STAGE="RUNTIME_SHA_VERIFICATION"
MODULE_SHA="$(sha256sum "${APP_ROOT}/screener_v33/spot_v4/multi_strategy_paper.py" | awk '{print $1}')"
SCRIPT_SHA="$(sha256sum "${APP_ROOT}/scripts/spot_v4_multi_strategy_paper_v1.py" | awk '{print $1}')"
EXPECTED_MODULE_SHA="$(sha256sum "${WORKTREE}/screener_v33/spot_v4/multi_strategy_paper.py" | awk '{print $1}')"
EXPECTED_SCRIPT_SHA="$(sha256sum "${WORKTREE}/scripts/spot_v4_multi_strategy_paper_v1.py" | awk '{print $1}')"

if [[ "${MODULE_SHA}" != "${EXPECTED_MODULE_SHA}" || "${SCRIPT_SHA}" != "${EXPECTED_SCRIPT_SHA}" ]]; then
  echo "ERROR=RUNTIME_SHA_MISMATCH" >&2
  exit 4
fi

CURRENT_STAGE="RUNTIME_STATE_VERIFICATION"
test -f "${STATE_ROOT}/activation_manifest.json"
test -f "${STATE_ROOT}/latest_summary.json"

TARGETED_RESULT="$(tail -n 1 "${EVIDENCE_DIR}/targeted-tests.txt")"
FULL_RESULT="$(tail -n 1 "${EVIDENCE_DIR}/full-tests.txt")"

CURRENT_STAGE="FINAL_MANIFEST"
cat >"${EVIDENCE_DIR}/manifest.json" <<JSON
{
  "task_id": "${TASK_ID}",
  "deployment_id": "${DEPLOYMENT_ID}",
  "branch": "${BRANCH}",
  "git_deploy_sha": "${DEPLOY_SHA}",
  "runtime_module_sha256": "${MODULE_SHA}",
  "runtime_script_sha256": "${SCRIPT_SHA}",
  "runtime_sha_match": true,
  "targeted_tests": "${TARGETED_RESULT}",
  "full_regression": "${FULL_RESULT}",
  "service_restart": "NO_EXISTING_SERVICE_RESTART_NEW_TIMER_ONLY",
  "continuation_v4_behavior_change": false,
  "macro_scalp_timestamp_compatibility": true,
  "counterfactual_observability": true,
  "counterfactual_not_ready_is_runtime_error": false,
  "macro_scalp_behavior_change": false,
  "macro_scalp_execution_policy_preserved": true,
  "observer_stale_is_expected_rejection": true,
  "macro_scalp_execution_policy": "MACRO_SCALP_EXECUTION_POLICY_V1",
  "macro_scalp_strategy_version": "1.1.0-paper",
  "macro_scalp_min_tp1_edge_pct": 2.0,
  "macro_scalp_min_rr": 2.0,
  "macro_scalp_max_tp1_edge_pct": 4.0,
  "macro_scalp_max_risk_pct": 2.0,
  "macro_scalp_max_chase_pct": 1.5,
  "macro_scalp_room_model": "DYNAMIC_REQUIRED_TP1",
  "macro_scalp_smc_role": "QUALITY_OVERLAY_NOT_HARD_GATE",
  "strategy_threshold_change": false,
  "accepted_current_schema": "current_price+last_settled_at",
  "observer_price_max_age_seconds": 300,
  "macro_scalp_v1": "DEPLOYED_PAPER_FORWARD_ONLY",
  "multi_strategy_paper": true,
  "strategy_aware_dedup": true,
  "tp_leader_reused": true,
  "tp_first_hit_at": true,
  "invalid_at": true,
  "telegram_edit_same_message": true,
  "historical_backfill": false,
  "live_order_change": false,
  "rollback_available": true,
  "final_verdict": "PASS_CONTROLLED_DEPLOY"
}
JSON

cp -f "${EVIDENCE_DIR}/manifest.json" "${FRIX_ROOT}/latest.json"
CURRENT_STAGE="COMPLETE"

cat <<SUMMARY
======================================================================
${TASK_ID}
======================================================================
GIT_BASE_SHA=36f8048953123832fd62a7938ac4fab774787d45
GIT_DEPLOY_SHA=${DEPLOY_SHA}
BRANCH=${BRANCH}
TARGETED_TESTS=${TARGETED_RESULT}
FULL_REGRESSION=${FULL_RESULT}
RUNTIME_SHA_MATCH=YES
SERVICE_RESTART=NO_EXISTING_SERVICE_RESTART_NEW_TIMER_ONLY
CONTINUATION_V4_BEHAVIOR_CHANGE=NO
MACRO_SCALP_TIMESTAMP_COMPATIBILITY=YES
MACRO_SCALP_COUNTERFACTUAL_OBSERVABILITY=YES
COUNTERFACTUAL_NOT_READY_IS_RUNTIME_ERROR=NO
STRATEGY_THRESHOLD_CHANGE=NO
MACRO_SCALP_BEHAVIOR_CHANGE=NO
MACRO_SCALP_EXECUTION_POLICY_PRESERVED=YES
OBSERVER_STALE_IS_EXPECTED_REJECTION=YES
MACRO_SCALP_EXECUTION_POLICY=MACRO_SCALP_EXECUTION_POLICY_V1
MACRO_SCALP_STRATEGY_VERSION=1.1.0-paper
MACRO_SCALP_MIN_TP1_EDGE_PCT=2.0
MACRO_SCALP_MIN_RR=2.0
MACRO_SCALP_MAX_TP1_EDGE_PCT=4.0
MACRO_SCALP_MAX_RISK_PCT=2.0
MACRO_SCALP_MAX_CHASE_PCT=1.5
MACRO_SCALP_ROOM_MODEL=DYNAMIC_REQUIRED_TP1
MACRO_SCALP_SMC_ROLE=QUALITY_OVERLAY_NOT_HARD_GATE
OBSERVER_PRICE_MAX_AGE_SECONDS=300
MACRO_SCALP_V1=DEPLOYED_PAPER_FORWARD_ONLY
MULTI_STRATEGY_PAPER=YES
STRATEGY_AWARE_DEDUP=YES
TP_LEADER_REUSED=YES
TP_FIRST_HIT_AT=YES
INVALID_AT=YES
TELEGRAM_EDIT_SAME_MESSAGE=YES
HISTORICAL_BACKFILL=NO
LIVE_ORDER_CHANGE=NO
ROLLBACK_AVAILABLE=YES
FRIX_SUMMARY=${FRIX_ROOT}/latest.json
FINAL_VERDICT=PASS_CONTROLLED_DEPLOY
SUMMARY
