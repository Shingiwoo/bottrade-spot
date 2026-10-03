#!/usr/bin/env bash
set -euo pipefail
umask 0077

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERROR: run with sudo/root" >&2
  exit 2
fi

RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
ENV_FILE="/data/binance/account-intelligence.env"
PY="${RUNTIME_ROOT}/.venv/bin/python"
RUNNER="${RUNTIME_ROOT}/app/scripts/spot_v4_binance_account_opening_basis_evidence_v1.py"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "ERROR: canonical Account Intelligence credential is missing" >&2
  exit 3
fi
if [[ ! -x "${PY}" || ! -f "${RUNNER}" ]]; then
  echo "ERROR: P6 A4.1 runtime source is not installed" >&2
  exit 4
fi

set -a
# shellcheck disable=SC1090
source "${ENV_FILE}"
set +a

set +e
"${PY}" "${RUNNER}" "$@"
rc=$?
set -e

unset BINANCE_ACCOUNT_INTELLIGENCE_API_KEY
unset BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY
unset BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME

if [[ "${rc}" -eq 0 ]]; then
  echo "FINAL_STATUS=PASS_P6_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE"
else
  echo "FINAL_STATUS=FAIL_P6_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE"
fi
exit "${rc}"
