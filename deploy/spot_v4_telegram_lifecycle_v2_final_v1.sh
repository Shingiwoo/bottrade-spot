#!/usr/bin/env bash
set -Eeuo pipefail

TASK_ID="SPOT_V4_TELEGRAM_LIFECYCLE_V2_FINAL_V1"
DEPLOY_SHA="${1:-${DEPLOY_SHA:-}}"
BASE_SHA="ac3bfdb554ec20f5c507cfd9c5cc9e0ae0cc0ff4"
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
HEAD_WT=""
BASE_WT=""
TEST_DEPS_DIR=""
TEST_PYTHONPATH_PREFIX=""
MUTATION_STARTED=0
TIMER_WAS_ACTIVE=0
TIMER_WAS_ENABLED=0
CURRENT_STAGE="BOOTSTRAP"

ALLOWED_CHANGED_FILES=(
  "deploy/spot_v4_telegram_lifecycle_v2_final_v1.sh"
  "docs/SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V2.md"
  "screener_v33/spot_v4/telegram_presentation.py"
  "screener_v33/spot_v4/telegram_signal_lifecycle_v2.py"
  "scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py"
  "tests/test_spot_v4_multi_strategy_telegram_lifecycle_v2_retry.py"
  "tests/test_spot_v4_multi_strategy_telegram_lifecycle_v2_wrapper.py"
  "tests/test_spot_v4_telegram_presentation_contract.py"
  "tests/test_spot_v4_telegram_signal_lifecycle_v2.py"
)
RUNTIME_FILES=(
  "screener_v33/spot_v4/telegram_presentation.py"
  "screener_v33/spot_v4/telegram_signal_lifecycle_v2.py"
  "scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py"
)
STATE_FILES=(
  "telegram_lifecycle_v2_activation.json"
  "telegram_messages.json"
  "latest_summary.json"
)

if [[ ! "${DEPLOY_SHA}" =~ ^[0-9a-f]{40}$ ]]; then
  echo "ERROR=EXACT_40_HEX_DEPLOY_SHA_REQUIRED" >&2
  exit 2
fi
if [[ "$(id -u)" -ne 0 ]]; then
  echo "ERROR=ROOT_REQUIRED_FOR_CONTROLLED_DEPLOY" >&2
  exit 2
fi

mkdir -p "${EVIDENCE_DIR}" "${BACKUP_DIR}/runtime" "${BACKUP_DIR}/state"
# Preserve the operator stderr before any per-command redirections. Failure
# diagnostics must never write back into the log file currently being tailed.
exec 3>&2

cleanup() {
  set +e
  [[ -z "${HEAD_WT}" || ! -d "${HEAD_WT}" ]] || git -C "${SYNC_ROOT}" worktree remove --force "${HEAD_WT}" >/dev/null 2>&1
  [[ -z "${BASE_WT}" || ! -d "${BASE_WT}" ]] || git -C "${SYNC_ROOT}" worktree remove --force "${BASE_WT}" >/dev/null 2>&1
  [[ -z "${TEST_DEPS_DIR}" || ! -d "${TEST_DEPS_DIR}" ]] || rm -rf -- "${TEST_DEPS_DIR}"
}

restore_runtime() {
  local rel
  set +e
  for rel in "${RUNTIME_FILES[@]}"; do
    if [[ -f "${BACKUP_DIR}/runtime/${rel}" ]]; then
      install -D -m 0644 "${BACKUP_DIR}/runtime/${rel}" "${APP_ROOT}/${rel}"
      [[ "${rel}" == scripts/* ]] && chmod 0755 "${APP_ROOT}/${rel}"
    elif [[ -f "${BACKUP_DIR}/runtime/.absent/${rel}" ]]; then
      rm -f "${APP_ROOT}/${rel}"
    fi
  done
  if [[ -f "${BACKUP_DIR}/${SERVICE}" ]]; then
    install -m 0644 "${BACKUP_DIR}/${SERVICE}" "/etc/systemd/system/${SERVICE}"
  fi
  for rel in "${STATE_FILES[@]}"; do
    if [[ -f "${BACKUP_DIR}/state/${rel}" ]]; then
      cp -a "${BACKUP_DIR}/state/${rel}" "${STATE_ROOT}/${rel}"
    elif [[ -f "${BACKUP_DIR}/state/.absent/${rel}" ]]; then
      rm -f "${STATE_ROOT}/${rel}"
    fi
  done
  systemctl daemon-reload >/dev/null 2>&1 || true
  if [[ "${TIMER_WAS_ENABLED}" == "1" ]]; then
    systemctl enable "${TIMER}" >/dev/null 2>&1 || true
  fi
  if [[ "${TIMER_WAS_ACTIVE}" == "1" ]]; then
    systemctl start "${TIMER}" >/dev/null 2>&1 || true
  fi
}

failure() {
  local rc="$?"
  trap - ERR
  set +e
  if [[ "${MUTATION_STARTED}" == "1" ]]; then
    restore_runtime
  fi
  {
    echo "TASK_ID=${TASK_ID}"
    echo "DEPLOY_SHA=${DEPLOY_SHA}"
    echo "BASE_SHA=${BASE_SHA}"
    echo "FAILED_STAGE=${CURRENT_STAGE}"
    echo "EXIT_CODE=${rc}"
    echo "ROLLBACK_ATTEMPTED=$([[ "${MUTATION_STARTED}" == "1" ]] && echo YES || echo NO)"
    echo "FINAL_VERDICT=BLOCKED_CONTROLLED_DEPLOY"
    echo "EVIDENCE_DIR=${EVIDENCE_DIR}"
  } | tee "${EVIDENCE_DIR}/failure-summary.txt" >&3
  for f in scope.txt compile.txt targeted-tests.txt base-full-tests.txt head-full-tests.txt runtime-wib-smoke.txt first-cycle.txt postcheck.txt; do
    if [[ -s "${EVIDENCE_DIR}/${f}" ]]; then
      echo "===== ${f} (tail) =====" >&3
      tail -n 40 "${EVIDENCE_DIR}/${f}" >&3
    fi
  done
  cleanup
  exit "${rc}"
}
trap failure ERR
trap cleanup EXIT

choose_runtime_python() {
  local p
  for p in \
    "${SPOT_PYTHON_BIN:-}" \
    "${RUNTIME_ROOT}/.venv/bin/python" \
    "${RUNTIME_ROOT}/venv/bin/python" \
    "/home/bottrade-spot-venv/bin/python" \
    "/usr/bin/python3"; do
    [[ -n "${p}" && -x "${p}" ]] || continue
    printf '%s\n' "${p}"
    return 0
  done
  return 1
}

choose_test_python() {
  local p
  for p in \
    "${SPOT_TEST_PYTHON_BIN:-}" \
    "${SYNC_ROOT}/.venv/bin/python" \
    "${RUNTIME_ROOT}/.venv/bin/python" \
    "${RUNTIME_ROOT}/venv/bin/python" \
    "/home/bottrade-spot-venv/bin/python" \
    "/usr/local/bin/python3" \
    "/usr/bin/python3"; do
    [[ -n "${p}" && -x "${p}" ]] || continue
    if "${p}" -m pytest --version >/dev/null 2>&1; then
      printf '%s\n' "${p}"
      return 0
    fi
  done
  return 1
}

RUNTIME_PYTHON_BIN="$(choose_runtime_python)" || { echo "ERROR=PYTHON_RUNTIME_NOT_FOUND" >&2; exit 2; }
if TEST_PYTHON_BIN="$(choose_test_python)"; then
  TEST_PYTHON_MODE="EXISTING_PYTEST_INTERPRETER"
else
  CURRENT_STAGE="EPHEMERAL_PYTEST_BOOTSTRAP"
  TEST_DEPS_DIR="$(mktemp -d /tmp/spot-v4-telegram-v2-pytest.XXXXXX)"
  "${RUNTIME_PYTHON_BIN}" -m pip install --disable-pip-version-check --no-input --target "${TEST_DEPS_DIR}" "pytest==8.3.5" >"${EVIDENCE_DIR}/pytest-bootstrap.txt" 2>&1
  PYTHONPATH="${TEST_DEPS_DIR}" "${RUNTIME_PYTHON_BIN}" -m pytest --version >>"${EVIDENCE_DIR}/pytest-bootstrap.txt" 2>&1
  TEST_PYTHON_BIN="${RUNTIME_PYTHON_BIN}"
  TEST_PYTHONPATH_PREFIX="${TEST_DEPS_DIR}"
  TEST_PYTHON_MODE="EPHEMERAL_PINNED_PYTEST_TARGET"
fi

{
  echo "TASK_ID=${TASK_ID}"
  echo "DEPLOYMENT_ID=${DEPLOYMENT_ID}"
  echo "DEPLOY_SHA=${DEPLOY_SHA}"
  echo "BASE_SHA=${BASE_SHA}"
  echo "SYNC_ROOT=${SYNC_ROOT}"
  echo "APP_ROOT=${APP_ROOT}"
  echo "STATE_ROOT=${STATE_ROOT}"
  echo "RUNTIME_PYTHON_BIN=${RUNTIME_PYTHON_BIN}"
  echo "TEST_PYTHON_BIN=${TEST_PYTHON_BIN}"
  echo "TEST_PYTHON_MODE=${TEST_PYTHON_MODE}"
  echo "STRATEGY_MUTATION=NO"
  echo "READY_MUTATION=NO"
  echo "GEOMETRY_MUTATION=NO"
  echo "LIVE_ORDER_CHANGE=NO"
  echo "TELEGRAM_PRESENTATION_CHANGE=YES"
} >"${EVIDENCE_DIR}/precheck.txt"

CURRENT_STAGE="EXACT_SHA_FETCH"
git -C "${SYNC_ROOT}" fetch --no-tags origin "${DEPLOY_SHA}"
RESOLVED_SHA="$(git -C "${SYNC_ROOT}" rev-parse FETCH_HEAD^{commit})"
[[ "${RESOLVED_SHA}" == "${DEPLOY_SHA}" ]]
PARENT_SHA="$(git -C "${SYNC_ROOT}" rev-parse "${DEPLOY_SHA}^")"
[[ "${PARENT_SHA}" == "${BASE_SHA}" ]]

CURRENT_STAGE="ISOLATED_WORKTREES"
HEAD_WT="$(mktemp -d /tmp/spot-v4-telegram-v2-head.XXXXXX)"
BASE_WT="$(mktemp -d /tmp/spot-v4-telegram-v2-base.XXXXXX)"
git -C "${SYNC_ROOT}" worktree add --detach "${HEAD_WT}" "${DEPLOY_SHA}" >/dev/null
git -C "${SYNC_ROOT}" worktree add --detach "${BASE_WT}" "${BASE_SHA}" >/dev/null

CURRENT_STAGE="SCOPE_GATE"
printf '%s\n' "${ALLOWED_CHANGED_FILES[@]}" | sort >"${EVIDENCE_DIR}/allowed-files.txt"
git -C "${HEAD_WT}" diff --name-only "${BASE_SHA}" "${DEPLOY_SHA}" | sort >"${EVIDENCE_DIR}/actual-files.txt"
diff -u "${EVIDENCE_DIR}/allowed-files.txt" "${EVIDENCE_DIR}/actual-files.txt" >"${EVIDENCE_DIR}/scope.txt"
[[ "$(git -C "${HEAD_WT}" rev-list --count "${BASE_SHA}..${DEPLOY_SHA}")" == "1" ]]

for rel in "${RUNTIME_FILES[@]}"; do
  [[ -f "${HEAD_WT}/${rel}" ]]
done
for rel in \
  tests/test_spot_v4_telegram_signal_lifecycle_v2.py \
  tests/test_spot_v4_multi_strategy_telegram_lifecycle_v2_wrapper.py \
  tests/test_spot_v4_multi_strategy_telegram_lifecycle_v2_retry.py \
  tests/test_spot_v4_telegram_presentation_contract.py; do
  [[ -f "${HEAD_WT}/${rel}" ]]
done

CURRENT_STAGE="COMPILE"
"${RUNTIME_PYTHON_BIN}" -m compileall -q \
  "${HEAD_WT}/screener_v33/spot_v4/telegram_presentation.py" \
  "${HEAD_WT}/screener_v33/spot_v4/telegram_signal_lifecycle_v2.py" \
  "${HEAD_WT}/scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py" \
  >"${EVIDENCE_DIR}/compile.txt" 2>&1

HEAD_PYTHONPATH="${HEAD_WT}"
BASE_PYTHONPATH="${BASE_WT}"
if [[ -n "${TEST_PYTHONPATH_PREFIX}" ]]; then
  HEAD_PYTHONPATH="${TEST_PYTHONPATH_PREFIX}:${HEAD_WT}"
  BASE_PYTHONPATH="${TEST_PYTHONPATH_PREFIX}:${BASE_WT}"
fi

CURRENT_STAGE="TARGETED_TESTS"
(
  cd "${HEAD_WT}"
  PYTHONPATH="${HEAD_PYTHONPATH}" "${TEST_PYTHON_BIN}" -m pytest -q \
    tests/test_spot_v4_telegram_signal_lifecycle_v2.py \
    tests/test_spot_v4_multi_strategy_telegram_lifecycle_v2_wrapper.py \
    tests/test_spot_v4_multi_strategy_telegram_lifecycle_v2_retry.py \
    tests/test_spot_v4_telegram_presentation_contract.py \
    tests/test_spot_v4_multi_strategy_paper_lifecycle_v1.py \
    tests/test_high_mover_continuation_delivery_v2.py \
    tests/test_high_mover_telegram_presentation_v4.py
) >"${EVIDENCE_DIR}/targeted-tests.txt" 2>&1

CURRENT_STAGE="BASE_FULL_REGRESSION"
set +e
(
  cd "${BASE_WT}"
  PYTHONPATH="${BASE_PYTHONPATH}" "${TEST_PYTHON_BIN}" -m pytest -q tests
) >"${EVIDENCE_DIR}/base-full-tests.txt" 2>&1
BASE_TEST_RC=$?
set -e
[[ "${BASE_TEST_RC}" == "0" ]]

CURRENT_STAGE="HEAD_FULL_REGRESSION"
set +e
(
  cd "${HEAD_WT}"
  PYTHONPATH="${HEAD_PYTHONPATH}" "${TEST_PYTHON_BIN}" -m pytest -q tests
) >"${EVIDENCE_DIR}/head-full-tests.txt" 2>&1
HEAD_TEST_RC=$?
set -e
[[ "${HEAD_TEST_RC}" == "0" ]]

CURRENT_STAGE="BACKUP"
if systemctl is-active --quiet "${TIMER}"; then TIMER_WAS_ACTIVE=1; fi
if systemctl is-enabled --quiet "${TIMER}"; then TIMER_WAS_ENABLED=1; fi
cp -a "/etc/systemd/system/${SERVICE}" "${BACKUP_DIR}/${SERVICE}"
for rel in "${RUNTIME_FILES[@]}"; do
  if [[ -f "${APP_ROOT}/${rel}" ]]; then
    mkdir -p "${BACKUP_DIR}/runtime/$(dirname "${rel}")"
    cp -a "${APP_ROOT}/${rel}" "${BACKUP_DIR}/runtime/${rel}"
  else
    mkdir -p "${BACKUP_DIR}/runtime/.absent/$(dirname "${rel}")"
    : >"${BACKUP_DIR}/runtime/.absent/${rel}"
  fi
done
for rel in "${STATE_FILES[@]}"; do
  if [[ -f "${STATE_ROOT}/${rel}" ]]; then
    cp -a "${STATE_ROOT}/${rel}" "${BACKUP_DIR}/state/${rel}"
  else
    mkdir -p "${BACKUP_DIR}/state/.absent"
    : >"${BACKUP_DIR}/state/.absent/${rel}"
  fi
done

CURRENT_STAGE="QUIESCE_TIMER"
MUTATION_STARTED=1
systemctl stop "${TIMER}"

CURRENT_STAGE="RUNTIME_INSTALL"
install -D -m 0644 "${HEAD_WT}/screener_v33/spot_v4/telegram_presentation.py" "${APP_ROOT}/screener_v33/spot_v4/telegram_presentation.py"
install -D -m 0644 "${HEAD_WT}/screener_v33/spot_v4/telegram_signal_lifecycle_v2.py" "${APP_ROOT}/screener_v33/spot_v4/telegram_signal_lifecycle_v2.py"
install -D -m 0755 "${HEAD_WT}/scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py" "${APP_ROOT}/scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py"

CURRENT_STAGE="SERVICE_UNIT_INSTALL"
SERVICE_TMP="$(mktemp /tmp/spot-v4-multi-strategy-telegram-v2-service.XXXXXX)"
cat >"${SERVICE_TMP}" <<UNIT
[Unit]
Description=Spot V4 Multi-Strategy Paper Lifecycle V1 + Telegram Lifecycle V2
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=root
WorkingDirectory=${APP_ROOT}
Environment=PYTHONPATH=${APP_ROOT}
EnvironmentFile=-${APP_ROOT}/.env
EnvironmentFile=-/etc/spot-v4-major-mover-telegram-v1.env
ExecStart=${RUNTIME_PYTHON_BIN} ${APP_ROOT}/scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py --app-root ${APP_ROOT} --state-root ${STATE_ROOT}
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=6
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT
install -m 0644 "${SERVICE_TMP}" "/etc/systemd/system/${SERVICE}"
rm -f "${SERVICE_TMP}"
systemctl daemon-reload

CURRENT_STAGE="RUNTIME_WIB_SMOKE"
PYTHONPATH="${APP_ROOT}" "${RUNTIME_PYTHON_BIN}" - <<'PY' >"${EVIDENCE_DIR}/runtime-wib-smoke.txt"
from screener_v33.spot_v4 import telegram_presentation as p

event = {
    "state": "V4_SHADOW_READY",
    "symbol": "TUTUSDT",
    "generation_id": "GEN-WIB-ACCEPTANCE",
    "trigger_at": "2026-09-04T20:49:59.999000+00:00",
    "entry_reference": 0.03000,
    "entry_zone": [0.0299, 0.0301],
    "invalid_below": 0.0290,
    "tp1": 0.0322,
    "targets": [{"price": 0.0322}],
    "blockers": [],
}
obs = {
    "TUTUSDT": {
        "symbol": "TUTUSDT",
        "checkpoint_price": 0.02879,
        "last_price": 0.02931,
        "last_forward_return_pct": 1.8062,
        "checkpoint_change_24h_pct": 4.2,
        "checkpoint_quote_volume_usdt": 2_000_000,
        "first_discovered_at": "2026-08-13T08:10:00+00:00",
        "last_observed_at": "2026-08-13T08:15:00+00:00",
    }
}
rendered = p.build_presentation_event(event, observations=obs, signal_id_factory=lambda *_: "V4R1-WIB-ACCEPTANCE")
expected = "Trigger closed: 2026-09-05 03:49:59.999 WIB"
assert event["trigger_at"] == "2026-09-04T20:49:59.999000+00:00"
assert expected in rendered.text
assert "+00:00" not in rendered.text
assert p.TELEGRAM_TIMEZONE == "Asia/Jakarta"
print("WIB_PRESENTATION_SMOKE=PASS")
print(expected)
print("SOURCE_TIMESTAMP_UNCHANGED=YES")
PY

CURRENT_STAGE="RUNTIME_SHA_VERIFY"
for rel in "${RUNTIME_FILES[@]}"; do
  EXPECTED="$(sha256sum "${HEAD_WT}/${rel}" | awk '{print $1}')"
  ACTUAL="$(sha256sum "${APP_ROOT}/${rel}" | awk '{print $1}')"
  echo "${rel}|${EXPECTED}|${ACTUAL}" >>"${EVIDENCE_DIR}/runtime-sha.txt"
  [[ "${EXPECTED}" == "${ACTUAL}" ]]
done

CURRENT_STAGE="ACTIVATION_CUTOVER"
CUTOVER_AT="$(${RUNTIME_PYTHON_BIN} - <<'PY'
from datetime import UTC, datetime
print(datetime.now(UTC).isoformat().replace('+00:00','Z'))
PY
)"
cat >"${STATE_ROOT}/telegram_lifecycle_v2_activation.json" <<JSON
{
  "model": "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V2",
  "runtime_patch": "SPOT_V4_TELEGRAM_LIFECYCLE_V2_FINAL_V1",
  "cutover_at": "${CUTOVER_AT}",
  "git_sha": "${DEPLOY_SHA}",
  "historical_backfill": false,
  "telegram_timezone": "Asia/Jakarta",
  "log_timezone_changed": false
}
JSON
chmod 0640 "${STATE_ROOT}/telegram_lifecycle_v2_activation.json"

CURRENT_STAGE="FIRST_FORWARD_CYCLE"
if [[ "${TIMER_WAS_ENABLED}" == "1" ]]; then systemctl enable "${TIMER}" >/dev/null; fi
systemctl start "${TIMER}"
systemctl start "${SERVICE}" >"${EVIDENCE_DIR}/first-cycle.txt" 2>&1

CURRENT_STAGE="POSTCHECK"
systemctl is-active "${TIMER}" >"${EVIDENCE_DIR}/timer-active.txt"
systemctl status "${SERVICE}" --no-pager -l >"${EVIDENCE_DIR}/service-status.txt" 2>&1 || true
systemctl cat "${SERVICE}" >"${EVIDENCE_DIR}/service-unit.txt"
[[ "$(systemctl show "${SERVICE}" -p Result --value)" == "success" ]]
[[ "$(systemctl show "${SERVICE}" -p ExecMainStatus --value)" == "0" ]]
[[ "$(systemctl is-active "${TIMER}")" == "active" ]]
[[ -f "${STATE_ROOT}/latest_summary.json" ]]

jq -e '
  .continuation_v4_behavior_change == false and
  .live_order_change == false and
  .telegram_same_message_edit == false and
  .telegram_two_message_lifecycle == true and
  .error_count == 0 and
  .telegram_signal_lifecycle_v2.telegram_timezone == "Asia/Jakarta" and
  .telegram_signal_lifecycle_v2.log_timezone_changed == false and
  .telegram_signal_lifecycle_v2.entry_message_normal_tp_edit == false and
  .telegram_signal_lifecycle_v2.tp1_creates_update_message == true and
  .telegram_signal_lifecycle_v2.tp2_tp10_edit_update_only == true and
  .telegram_signal_lifecycle_v2.invalid_edits_entry == true and
  .telegram_signal_lifecycle_v2.invalid_before_tp1_creates_update == false and
  .telegram_signal_lifecycle_v2.continuation_adopts_canonical_entry == true
' "${STATE_ROOT}/latest_summary.json" >"${EVIDENCE_DIR}/postcheck.txt"

grep -Fq 'EnvironmentFile=-/etc/spot-v4-major-mover-telegram-v1.env' "${EVIDENCE_DIR}/service-unit.txt"
grep -Fq 'spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py' "${EVIDENCE_DIR}/service-unit.txt"

TARGETED_RESULT="$(tail -n 1 "${EVIDENCE_DIR}/targeted-tests.txt")"
BASE_FULL_RESULT="$(tail -n 1 "${EVIDENCE_DIR}/base-full-tests.txt")"
HEAD_FULL_RESULT="$(tail -n 1 "${EVIDENCE_DIR}/head-full-tests.txt")"

CURRENT_STAGE="FINAL_MANIFEST"
cat >"${EVIDENCE_DIR}/manifest.json" <<JSON
{
  "task_id": "${TASK_ID}",
  "deployment_id": "${DEPLOYMENT_ID}",
  "git_deploy_sha": "${DEPLOY_SHA}",
  "base_sha": "${BASE_SHA}",
  "direct_child_of_base": true,
  "changed_file_count": ${#ALLOWED_CHANGED_FILES[@]},
  "targeted_tests": "${TARGETED_RESULT}",
  "base_full_regression": "${BASE_FULL_RESULT}",
  "head_full_regression": "${HEAD_FULL_RESULT}",
  "runtime_sha_match": true,
  "runtime_wib_smoke": true,
  "telegram_timezone": "Asia/Jakarta",
  "internal_log_timezone_changed": false,
  "continuation_v4_behavior_change": false,
  "strategy_mutation": false,
  "ready_mutation": false,
  "geometry_mutation": false,
  "live_order_change": false,
  "historical_backfill": false,
  "timer_active": true,
  "service_result": "success",
  "cutover_at": "${CUTOVER_AT}",
  "final_verdict": "PASS_CONTROLLED_DEPLOY"
}
JSON
cp -f "${EVIDENCE_DIR}/manifest.json" "${FRIX_ROOT}/telegram_lifecycle_v2_latest.json"
chmod 0644 "${FRIX_ROOT}/telegram_lifecycle_v2_latest.json"

MUTATION_STARTED=0

echo "======================================================================"
echo "${TASK_ID} — FINAL SUMMARY"
echo "======================================================================"
echo "DEPLOY_SHA=${DEPLOY_SHA}"
echo "BASE_SHA=${BASE_SHA}"
echo "ATOMIC_DIRECT_CHILD_OF_BASE=PASS"
echo "CHANGED_FILE_COUNT=${#ALLOWED_CHANGED_FILES[@]}"
echo "TARGETED_TESTS=${TARGETED_RESULT}"
echo "BASE_FULL_REGRESSION=${BASE_FULL_RESULT}"
echo "HEAD_FULL_REGRESSION=${HEAD_FULL_RESULT}"
echo "RUNTIME_SHA_MATCH=PASS"
echo "WIB_PRESENTATION_SMOKE=PASS"
echo "TELEGRAM_TIMEZONE=Asia/Jakarta"
echo "LOG_TIMEZONE_CHANGED=NO"
echo "TELEGRAM_EDIT_SAME_MESSAGE=NO"
echo "TELEGRAM_TWO_MESSAGE_LIFECYCLE=YES"
echo "CONTINUATION_V4_BEHAVIOR_CHANGE=NO"
echo "STRATEGY_MUTATION=NO"
echo "READY_MUTATION=NO"
echo "GEOMETRY_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "HISTORICAL_BACKFILL=NO"
echo "SERVICE_RESULT=success"
echo "TIMER_ACTIVE=active"
echo "CUTOVER_AT=${CUTOVER_AT}"
echo "EVIDENCE_DIR=${EVIDENCE_DIR}"
echo "FINAL_VERDICT=PASS_CONTROLLED_DEPLOY"
