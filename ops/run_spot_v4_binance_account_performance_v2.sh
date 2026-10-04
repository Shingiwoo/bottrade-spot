#!/usr/bin/env bash
set -euo pipefail
umask 0077

ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
PY="${ROOT}/.venv/bin/python"
APP="${ROOT}/app"
export PYTHONPATH="${APP}${PYTHONPATH:+:${PYTHONPATH}}"
STATE="${ROOT}/research/spot_v4_binance_account_performance_v2"
DB="${STATE}/account_performance_v2.sqlite3"
NAV_TMP="${STATE}/nav-current.json"
OUT="${STATE}/latest.json"

if [[ ! -s "${DB}" ]]; then
  echo "ERROR=V2_BOOTSTRAP_DB_MISSING" >&2
  exit 4
fi

mkdir -p "${STATE}"
chmod 700 "${STATE}"

"${PY}" "${APP}/scripts/spot_v4_binance_account_current_snapshot_v1.py" --output "${NAV_TMP}"
ASOF_MS=$("${PY}" -c 'import time; print(int(time.time()*1000))')
"${PY}" "${APP}/scripts/spot_v4_binance_account_performance_v2_opening_basis_guard.py" \
  --db "${DB}" --nav-file "${NAV_TMP}"
"${PY}" "${APP}/scripts/spot_v4_binance_account_performance_v2_incremental_rest.py"   --db "${DB}" --cashflow-end-ms "${ASOF_MS}"
"${PY}" "${APP}/scripts/spot_v4_binance_account_performance_v2_accounting.py"   --db "${DB}"
"${PY}" "${APP}/scripts/spot_v4_binance_account_performance_v2_read_model.py"   --db "${DB}" --nav-file "${NAV_TMP}" --output "${OUT}" --as-of-ms "${ASOF_MS}"

echo "FINAL_STATUS=PASS_P7_ACCOUNT_PERFORMANCE_V2_PRODUCTION"
echo "OUTPUT=${OUT}"
