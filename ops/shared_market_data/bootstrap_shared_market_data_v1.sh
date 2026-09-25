#!/usr/bin/env bash
set -Eeuo pipefail

CONTRACT_ID="SHARED_MARKET_DATA_CONTRACT_V1"
ROOT="/mnt/bottrade-data"
GROUP="bottrade-data"
BUDGET_BYTES=64424509440
MIN_FREE_BYTES=128849018880
READERS=(bottrade-dev bottrade-execute alpha-coin sentinelx)

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERROR=ROOT_REQUIRED" >&2
  exit 77
fi

for cmd in groupadd usermod install setfacl getent stat df du; do
  command -v "$cmd" >/dev/null 2>&1 || {
    echo "ERROR=MISSING_COMMAND:$cmd" >&2
    exit 78
  }
done

avail_before="$(df -B1 --output=avail / | tail -1 | xargs)"
if [[ "$avail_before" -lt "$MIN_FREE_BYTES" ]]; then
  echo "ERROR=MIN_FREE_GUARD_BEFORE_CREATE"
  echo "AVAILABLE_BYTES=$avail_before"
  echo "MIN_FREE_BYTES=$MIN_FREE_BYTES"
  exit 79
fi

groupadd -f "$GROUP"

for user in "${READERS[@]}"; do
  if getent passwd "$user" >/dev/null; then
    usermod -a -G "$GROUP" "$user"
  else
    echo "ERROR=READER_ACCOUNT_MISSING:$user" >&2
    exit 80
  fi
done

dirs=(
  "$ROOT"
  "$ROOT/market/binance/spot/raw/klines/1m/2024"
  "$ROOT/market/binance/spot/raw/klines/1m/2025"
  "$ROOT/market/binance/spot/raw/klines/1m/2026"
  "$ROOT/market/binance/spot/normalized/parquet"
  "$ROOT/market/binance/spot/derived/5m"
  "$ROOT/market/binance/spot/derived/15m"
  "$ROOT/market/binance/spot/derived/1h"
  "$ROOT/market/binance/spot/derived/4h"
  "$ROOT/market/binance/spot/derived/1d"
  "$ROOT/market/binance/spot/derived/W1"
  "$ROOT/universe/spot-usdt"
  "$ROOT/replay/anchors"
  "$ROOT/replay/features"
  "$ROOT/replay/outcomes"
  "$ROOT/metadata/checksums"
  "$ROOT/metadata/manifests"
  "$ROOT/metadata/provenance"
)
for d in "${dirs[@]}"; do
  install -d -o root -g "$GROUP" -m 2750 "$d"
done

# Temporary extraction/work area is intentionally producer-only.
install -d -o root -g "$GROUP" -m 2700 "$ROOT/tmp"

# Inherit root ownership and read-only group access on child data.
for d in "${dirs[@]}"; do
  setfacl -m u::rwx,g::r-x,m::r-x,o::--- "$d"
  setfacl -d -m u::rwx,g::r-x,m::r-x,o::--- "$d"
done

used="$(du -sb "$ROOT" | awk '{print $1}')"
avail_after="$(df -B1 --output=avail "$ROOT" | tail -1 | xargs)"

if [[ "$used" -gt "$BUDGET_BYTES" ]]; then
  echo "ERROR=SHARED_DATA_BUDGET_EXCEEDED"
  exit 81
fi
if [[ "$avail_after" -lt "$MIN_FREE_BYTES" ]]; then
  echo "ERROR=MIN_FREE_GUARD_AFTER_CREATE"
  exit 82
fi

cat > "$ROOT/metadata/provenance/H1_RUNTIME_STATE.txt" <<EOF
CONTRACT_ID=$CONTRACT_ID
CREATED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
ROOT=$ROOT
OWNER=root
READER_GROUP=$GROUP
DATASET_BUDGET_BYTES=$BUDGET_BYTES
MIN_FILESYSTEM_FREE_BYTES=$MIN_FREE_BYTES
READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EOF
chown root:"$GROUP" "$ROOT/metadata/provenance/H1_RUNTIME_STATE.txt"
chmod 0640 "$ROOT/metadata/provenance/H1_RUNTIME_STATE.txt"

echo "CONTRACT_ID=$CONTRACT_ID"
echo "SHARED_ROOT=$ROOT"
echo "READER_GROUP=$GROUP"
echo "USED_BYTES=$used"
echo "AVAILABLE_BYTES=$avail_after"
echo "DATASET_BUDGET_BYTES=$BUDGET_BYTES"
echo "MIN_FILESYSTEM_FREE_BYTES=$MIN_FREE_BYTES"
echo "SERVICE_RESTART=NO"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "FINAL_STATUS=PASS_H1_SHARED_MARKET_DATA_FOUNDATION"
