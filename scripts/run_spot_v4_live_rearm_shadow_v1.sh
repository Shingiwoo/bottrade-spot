#!/usr/bin/env bash
set -euo pipefail

# 5-minute challenger launcher. v3.3.35 stays production/control.
# Writable state is confined to the active Spot runtime research directory.

umask 077

GIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${SPOT_V4_TARGET:-/home/coin_screener_v3_3_35_package}"
PY="${SPOT_V4_PYTHON:-$TARGET/.venv/bin/python}"
TRACKER="${SPOT_V4_LIVE_TRACKER:-$TARGET/forward_runtime_v3335/forward_high_mover_v3335.json}"
STATE_DIR="${SPOT_V4_LIVE_STATE_DIR:-$TARGET/research/spot_v4_live_rearm_shadow_v1}"
CUTOVER_FILE="${SPOT_V4_LIVE_CUTOVER_FILE:-$STATE_DIR/CUTOVER_AT}"
LOG="${SPOT_V4_LIVE_LOG:-$STATE_DIR/stream.log}"
LOG_MAX_BYTES="${SPOT_V4_LIVE_LOG_MAX_BYTES:-5242880}"

mkdir -p "$STATE_DIR"

# Reuse the existing Spot Telegram/API environment when present.  The V4
# script has its own enable/thread overrides and never mutates v3 delivery state.
if [[ -f "$TARGET/.env" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$TARGET/.env"
  set +a
fi

if [[ ! -x "$PY" ]]; then
  echo "V4_LIVE_FATAL=PYTHON_NOT_EXECUTABLE:$PY" >&2
  exit 2
fi
if [[ ! -s "$TRACKER" ]]; then
  echo "V4_LIVE_FATAL=TRACKER_NOT_FOUND_OR_EMPTY:$TRACKER" >&2
  exit 2
fi
if [[ ! -s "$CUTOVER_FILE" ]]; then
  echo "V4_LIVE_FATAL=CUTOVER_FILE_REQUIRED:$CUTOVER_FILE" >&2
  exit 2
fi

if [[ -f "$LOG" ]]; then
  size="$(stat -c '%s' "$LOG" 2>/dev/null || echo 0)"
  if [[ "$size" =~ ^[0-9]+$ ]] && (( size >= LOG_MAX_BYTES )); then
    mv -f "$LOG" "$LOG.1"
  fi
fi

{
  echo "V4_LIVE_WRAPPER_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "V4_LIVE_TRACKER=$TRACKER"
  echo "V4_LIVE_STATE_DIR=$STATE_DIR"
  set +e
  "$PY" "$GIT_ROOT/scripts/spot_v4_live_rearm_shadow_v1.py" \
    --target "$TARGET" \
    --tracker "$TRACKER" \
    --state-dir "$STATE_DIR" \
    --cutover-file "$CUTOVER_FILE" \
    --active-hours "${SPOT_V4_LIVE_ACTIVE_HOURS:-8}" \
    --max-symbols "${SPOT_V4_LIVE_MAX_SYMBOLS:-60}" \
    --max-candidate-age-minutes "${SPOT_V4_LIVE_MAX_CANDIDATE_AGE_MINUTES:-12}" \
    --acceptance-window-minutes "${SPOT_V4_LIVE_ACCEPTANCE_WINDOW_MINUTES:-180}" \
    --settlement-interval-minutes "${SPOT_V4_LIVE_SETTLEMENT_INTERVAL_MINUTES:-15}" \
    --horizon-hours "${SPOT_V4_LIVE_HORIZON_HOURS:-168}"
  rc=$?
  set -e
  echo "V4_LIVE_WRAPPER_RC=$rc"
  exit "$rc"
} >>"$LOG" 2>&1
