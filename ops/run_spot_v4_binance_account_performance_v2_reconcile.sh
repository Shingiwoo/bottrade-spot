#!/usr/bin/env bash
set -euo pipefail
umask 0077
ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
PY="${ROOT}/.venv/bin/python"
APP="${ROOT}/app"
export PYTHONPATH="${APP}${PYTHONPATH:+:${PYTHONPATH}}"
STATE="${ROOT}/research/spot_v4_binance_account_performance_v2"
DB="${STATE}/account_performance_v2.sqlite3"
OUT="${STATE}/health.json"
[[ -s "${DB}" ]] || { echo "ERROR=V2_DB_MISSING" >&2; exit 4; }
mkdir -p "${STATE}/receipts"
ASOF_MS=$("${PY}" -c 'import time; print(int(time.time()*1000))')
"${PY}" "${APP}/scripts/spot_v4_binance_account_performance_v2_reconciliation.py"   --db "${DB}" --output "${OUT}" --as-of-ms "${ASOF_MS}"
echo "FINAL_STATUS=PASS_P7_NIGHTLY_RECONCILIATION"
echo "FULL_REPLAY_EXECUTED=NO"
