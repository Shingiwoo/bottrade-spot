#!/usr/bin/env bash
set -Eeuo pipefail

ENV_DIR="/etc/bottrade-spot"
ENV_FILE="${ENV_DIR}/spot-v4-unified-bs.env"
UNIT="spot-v4-unified-bs-v1.service"
SUMMARY="/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_market_context_v1/latest_summary.json"

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERROR: run as root (sudo)." >&2
  exit 1
fi

if ! systemctl cat "${UNIT}" | grep -Fq 'EnvironmentFile=-/etc/bottrade-spot/spot-v4-unified-bs.env'; then
  echo "ERROR: deployed unit does not yet include the canonical optional EnvironmentFile." >&2
  exit 2
fi

read -r -s -p "CoinGecko Demo API key: " COINGECKO_KEY
printf '\n'
if [[ -z "${COINGECKO_KEY}" ]]; then
  echo "ERROR: empty key; nothing changed." >&2
  exit 3
fi
if [[ "${COINGECKO_KEY}" == *$'\n'* || "${COINGECKO_KEY}" == *$'\r'* ]]; then
  echo "ERROR: invalid newline in key; nothing changed." >&2
  exit 4
fi

umask 077
install -d -m 0700 -o root -g root "${ENV_DIR}"
TMP="$(mktemp "${ENV_DIR}/.spot-v4-unified-bs.env.XXXXXX")"
cleanup() {
  rm -f "${TMP:-}" 2>/dev/null || true
}
trap cleanup EXIT

printf 'COINGECKO_DEMO_API_KEY=%s\n' "${COINGECKO_KEY}" > "${TMP}"
unset COINGECKO_KEY
chown root:root "${TMP}"
chmod 0600 "${TMP}"
mv -f "${TMP}" "${ENV_FILE}"
trap - EXIT

systemctl daemon-reload
systemctl start "${UNIT}"

python3 - "${SUMMARY}" <<'PY'
import json, sys
p=sys.argv[1]
d=json.load(open(p))
r=d.get("usdt_d_refresh") or {}
mode=r.get("credential_mode")
configured=r.get("coingecko_key_configured")
provider=r.get("provider")
fresh=r.get("sample_age_sec")
print(f"provider={provider}")
print(f"credential_mode={mode}")
print(f"coingecko_key_configured={configured}")
print(f"sample_age_sec={fresh}")
if mode != "DEMO_KEY" or configured is not True:
    raise SystemExit("ERROR: Demo key was not observed by Unified Market Context.")
PY

echo "FINAL_STATUS=PASS_COINGECKO_DEMO_KEY_INSTALLED"
echo "SECRET_FILE=${ENV_FILE}"
echo "NOTE=key value was never printed"
