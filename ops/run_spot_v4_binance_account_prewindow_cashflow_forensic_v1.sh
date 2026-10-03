#!/usr/bin/env bash
set -euo pipefail
umask 0077
if [[ "$EUID" -ne 0 ]]; then echo 'ERROR: run with sudo/root' >&2; exit 2; fi
ROOT=${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}
ENV_FILE=/data/binance/account-intelligence.env
PY=$ROOT/.venv/bin/python
RUN=$ROOT/app/scripts/spot_v4_binance_account_prewindow_cashflow_forensic_v1.py
[[ -f "$ENV_FILE" ]] || { echo 'ERROR: credential env missing' >&2; exit 3; }
[[ -x "$PY" && -f "$RUN" ]] || { echo 'ERROR: runtime source missing' >&2; exit 4; }
set -a; source "$ENV_FILE"; set +a
set +e; "$PY" "$RUN" "$@"; rc=$?; set -e
unset BINANCE_ACCOUNT_INTELLIGENCE_API_KEY BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME
if [[ "$rc" -eq 0 ]]; then echo FINAL_STATUS=PASS_P6_A4_2_1_PREWINDOW_CASHFLOW_FORENSIC; else echo FINAL_STATUS=FAIL_P6_A4_2_1_PREWINDOW_CASHFLOW_FORENSIC; fi
exit "$rc"
