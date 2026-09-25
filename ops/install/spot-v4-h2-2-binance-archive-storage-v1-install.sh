#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "ROOT_REQUIRED"
  exit 77
fi

ROOT="/mnt/bottrade-data"
BASE="$ROOT/market/binance/spot"
RAW="$BASE/raw/klines/1m"
STATE="$BASE/manifests/h2_2_archive_v1"
RUNTIME="/home/coin_screener_v4_0_0_rc1_1/app"
USER_NAME="sentinelx"
GROUP_NAME="bottrade-data"

getent group "$GROUP_NAME" >/dev/null

mkdir -p "$RAW/2024" "$RAW/2025" "$RAW/2026" "$STATE"
chown -R root:"$GROUP_NAME" "$BASE"
find "$BASE" -type d -exec chmod 2770 {} +
find "$BASE" -type f -exec chmod 0660 {} +

if command -v setfacl >/dev/null 2>&1; then
  # Traversal only on project root; full rwx is restricted to Binance subtree.
  setfacl -m "u:$USER_NAME:--x" "$ROOT"
  mkdir -p "$ROOT/market"
  setfacl -m "u:$USER_NAME:--x" "$ROOT/market"
  setfacl -R -m "u:$USER_NAME:rwx" "$BASE"
  find "$BASE" -type d -exec setfacl -m "d:u:$USER_NAME:rwx" {} +
else
  echo "ERROR=setfacl_required_for_bounded_sentinelx_access"
  exit 78
fi

test -x "$RUNTIME/scripts/spot_v4_h2_2_binance_spot_1m_archive_v1.py"

echo "H2_2_STORAGE_ROOT=$ROOT"
echo "H2_2_RAW=$RAW"
echo "H2_2_STATE=$STATE"
echo "H2_2_SENTINELX_ACCESS=PASS"
echo "H2_2_SCHEDULER=NONE"
echo "FINAL_STATUS=PASS_H2_2_STORAGE_INITIALIZED"
