#!/usr/bin/env bash
set -euo pipefail
umask 0077
if [[ "$EUID" -ne 0 ]]; then echo 'ERROR: run with sudo/root' >&2; exit 2; fi
ROOT=${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}
ENV_FILE=/data/binance/account-intelligence.env
PY=$ROOT/.venv/bin/python
RUNNER=$ROOT/app/scripts/spot_v4_binance_account_reconciliation_root_cause_v1.py
[[ -f "$ENV_FILE" ]] || { echo 'ERROR: credential env missing' >&2; exit 3; }
[[ -x "$PY" && -f "$RUNNER" ]] || { echo 'ERROR: runtime source missing' >&2; exit 4; }
set -a
source "$ENV_FILE"
set +a
set +e
"$PY" "$RUNNER" "$@"
rc=$?
set -e
unset BINANCE_ACCOUNT_INTELLIGENCE_API_KEY BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME
if [[ "$rc" -eq 0 ]]; then echo FINAL_STATUS=PASS_P6_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC; else echo FINAL_STATUS=FAIL_P6_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC; fi
exit "$rc"
