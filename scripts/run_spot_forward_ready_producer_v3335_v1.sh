#!/usr/bin/env bash
set -euo pipefail

umask 077

GIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${SPOT_FORWARD_TARGET:-/home/coin_screener_v3_3_35_package}"
PRODUCER_ROOT="${SPOT_FORWARD_PRODUCER_ROOT:-$TARGET/forward_runtime_v3335}"
PY="${SPOT_FORWARD_PYTHON:-$TARGET/.venv/bin/python}"
LOG="${SPOT_FORWARD_PRODUCER_LOG:-$PRODUCER_ROOT/producer.log}"
LOCK="${SPOT_FORWARD_PRODUCER_LOCK:-$PRODUCER_ROOT/producer.lock}"
LOG_MAX_BYTES="${SPOT_FORWARD_PRODUCER_LOG_MAX_BYTES:-5242880}"

mkdir -p "$PRODUCER_ROOT"

if [[ ! -x "$PY" ]]; then
  echo "SPOT_FORWARD_PRODUCER_FATAL=PYTHON_NOT_EXECUTABLE:$PY" >&2
  exit 2
fi
if [[ ! -f "$TARGET/coin_screener_v3_3.py" ]]; then
  echo "SPOT_FORWARD_PRODUCER_FATAL=SCANNER_NOT_FOUND:$TARGET/coin_screener_v3_3.py" >&2
  exit 2
fi

exec 9>>"$LOCK"
if ! flock -n 9; then
  echo "SPOT_FORWARD_READY_PRODUCER_V3335_V1"
  echo "PRODUCER_LOCK=BUSY_SKIP"
  echo "PRODUCTION_GATE_CHANGE=NO"
  exit 0
fi

if [[ -f "$LOG" ]]; then
  size="$(stat -c '%s' "$LOG" 2>/dev/null || echo 0)"
  if [[ "$size" =~ ^[0-9]+$ ]] && (( size >= LOG_MAX_BYTES )); then
    mv -f "$LOG" "$LOG.1"
  fi
fi

{
  echo "PRODUCER_WRAPPER_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  set +e
  "$PY" "$GIT_ROOT/scripts/spot_forward_ready_producer_v3335_v1.py" \
    --target "$TARGET" \
    --producer-root "$PRODUCER_ROOT" \
    --max-symbols "${SPOT_FORWARD_MAX_SYMBOLS:-400}" \
    --workers "${SPOT_FORWARD_WORKERS:-8}" \
    --revalidation-workers "${SPOT_FORWARD_REVALIDATION_WORKERS:-6}"
  rc=$?
  set -e
  echo "PRODUCER_WRAPPER_RC=$rc"
  exit "$rc"
} >>"$LOG" 2>&1
