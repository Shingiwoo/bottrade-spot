#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERROR: run with sudo/root" >&2
  exit 2
fi

RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
APP_ROOT="${RUNTIME_ROOT}/app"
PY="${RUNTIME_ROOT}/.venv/bin/python"
VERIFY="${APP_ROOT}/scripts/spot_v4_binance_account_intelligence_security_v1.py"
ENV_DIR="/etc/bottrade-spot"
ENV_FILE="${ENV_DIR}/spot-v4-account-intelligence.env"
OUTPUT="${RUNTIME_ROOT}/research/spot_v4_binance_account_intelligence_security_v1/latest.json"

if [[ ! -x "${PY}" || ! -f "${VERIFY}" ]]; then
  echo "ERROR: runtime verifier is not installed" >&2
  exit 3
fi

read -r -s -p "Binance Account Intelligence API key: " API_KEY
echo
read -r -s -p "Binance Account Intelligence secret key: " SECRET_KEY
echo

if [[ -z "${API_KEY}" || -z "${SECRET_KEY}" ]]; then
  echo "ERROR: API key and secret must both be non-empty" >&2
  exit 4
fi
if [[ "${API_KEY}" == *$'\n'* || "${API_KEY}" == *$'\r'* || "${SECRET_KEY}" == *$'\n'* || "${SECRET_KEY}" == *$'\r'* ]]; then
  echo "ERROR: newline in credential is forbidden" >&2
  exit 5
fi

if [[ ! -d "${ENV_DIR}" ]]; then
  echo "ERROR: canonical Binance secret directory is missing: ${ENV_DIR}" >&2
  exit 6
fi

tmp="$(mktemp "${ENV_DIR}/.account-intelligence.env.XXXXXX")"
trap 'rm -f "${tmp}"' EXIT
chmod 0600 "${tmp}"
{
  printf 'BINANCE_ACCOUNT_INTELLIGENCE_API_KEY=%s\n' "${API_KEY}"
  printf 'BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY=%s\n' "${SECRET_KEY}"
  printf 'BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME=HMAC_SHA256\n'
} > "${tmp}"
chown root:root "${tmp}"
install -o root -g root -m 0600 "${tmp}" "${ENV_FILE}"

unset API_KEY SECRET_KEY
set -a
# shellcheck disable=SC1090
source "${ENV_FILE}"
set +a

set +e
"${PY}" "${VERIFY}" --output "${OUTPUT}"
rc=$?
set -e

unset BINANCE_ACCOUNT_INTELLIGENCE_API_KEY
unset BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY
unset BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME

if [[ "${rc}" -ne 0 ]]; then
  echo "FINAL_STATUS=FAIL_BINANCE_ACCOUNT_INTELLIGENCE_READ_ONLY_PERMISSION_VERIFICATION"
  echo "Credential file remains root-owned 0600 for operator correction/retry."
  exit "${rc}"
fi

echo "SECRET_FILE=${ENV_FILE}"
echo "SECRET_MODE=0600"
echo "SECRET_OWNER=root:root"
echo "SECRET_VALUE_LOGGED=NO"
echo "FINAL_STATUS=PASS_BINANCE_ACCOUNT_INTELLIGENCE_A1_READ_ONLY_CONNECTION"
