#!/usr/bin/env bash
set -euo pipefail

ROOT="/home/coin_screener_v4_0_0_rc1_1"
PY="$ROOT/.venv/bin/python"
RUNNER="$ROOT/app/scripts/spot_v4_binance_account_accounting_reconciliation_gate_v1.py"

set +e
"$PY" "$RUNNER" "$@"
rc=$?
set -e

if [[ "$rc" -eq 0 ]]; then
  echo "FINAL_STATUS=PASS_P6_A4_0_RECONCILIATION_GATE"
else
  echo "FINAL_STATUS=FAIL_P6_A4_0_RECONCILIATION_GATE"
fi
exit "$rc"
