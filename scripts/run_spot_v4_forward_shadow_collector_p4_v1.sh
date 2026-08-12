#!/usr/bin/env bash
set -euo pipefail

# Research-only launcher for the P4 forward collector.
# Safe for cron: absolute defaults, explicit venv, internal single-instance lock.

umask 077

GIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${SPOT_V4_TARGET:-/home/coin_screener_v3_3_35_package}"
STATE_DIR="${SPOT_V4_P4_STATE_DIR:-$TARGET/research/spot_v4_forward_shadow_p4_v2}"
SHADOW_ROOT_POINTER="${SPOT_V4_SHADOW_ROOT_POINTER:-$STATE_DIR/SHADOW_ROOT}"
SHADOW_ROOT="${SPOT_V4_SHADOW_ROOT:-}"
if [[ -z "$SHADOW_ROOT" && -s "$SHADOW_ROOT_POINTER" ]]; then
  IFS= read -r SHADOW_ROOT <"$SHADOW_ROOT_POINTER" || true
fi
if [[ -z "$SHADOW_ROOT" ]]; then
  SHADOW_ROOT="$TARGET/shadow_acceptance_v3335"
fi
CUTOVER_FILE="${SPOT_V4_P4_CUTOVER_FILE:-$STATE_DIR/CUTOVER_AT}"
PY="${SPOT_V4_PYTHON:-$TARGET/.venv/bin/python}"
LOG="${SPOT_V4_P4_COLLECTOR_LOG:-$STATE_DIR/collector.log}"
LOG_MAX_BYTES="${SPOT_V4_P4_LOG_MAX_BYTES:-5242880}"

mkdir -p "$STATE_DIR"

if [[ ! -x "$PY" ]]; then
  echo "P4_COLLECTOR_FATAL=PYTHON_NOT_EXECUTABLE:$PY" >&2
  exit 2
fi
if [[ ! -d "$SHADOW_ROOT" ]]; then
  echo "P4_COLLECTOR_FATAL=SHADOW_ROOT_NOT_FOUND:$SHADOW_ROOT" >&2
  exit 2
fi
if [[ ! -s "$CUTOVER_FILE" ]]; then
  echo "P4_COLLECTOR_FATAL=CUTOVER_FILE_REQUIRED:$CUTOVER_FILE" >&2
  exit 2
fi

if [[ -f "$LOG" ]]; then
  size="$(stat -c '%s' "$LOG" 2>/dev/null || echo 0)"
  if [[ "$size" =~ ^[0-9]+$ ]] && (( size >= LOG_MAX_BYTES )); then
    mv -f "$LOG" "$LOG.1"
  fi
fi

{
  echo "P4_COLLECTOR_WRAPPER_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "P4_COLLECTOR_SHADOW_ROOT=$SHADOW_ROOT"
  set +e
  "$PY" "$GIT_ROOT/scripts/spot_v4_forward_shadow_collector_p4_v1.py" \
    --target "$TARGET" \
    --shadow-root "$SHADOW_ROOT" \
    --state-dir "$STATE_DIR" \
    --cutover-file "$CUTOVER_FILE" \
    --max-ready-file-age-minutes 5 \
    --max-ready-age-minutes 10 \
    --settlement-interval-minutes 15 \
    --horizon-hours 168 \
    --tp1-fraction 0.50 \
    --fee-rate 0.001 \
    --extension-cap-pct 150
  rc=$?
  set -e
  echo "P4_COLLECTOR_WRAPPER_RC=$rc"
  exit "$rc"
} >>"$LOG" 2>&1
