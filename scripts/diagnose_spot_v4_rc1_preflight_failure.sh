#!/usr/bin/env bash
set -Eeuo pipefail

RUNTIME="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
APP="$RUNTIME/app"
PY="$RUNTIME/.venv/bin/python"
STAGE_BASE="/mnt/spot/ext/tmp"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DIAG="$STAGE_BASE/spot_v4_rc1_discovery_diag_$STAMP"

mkdir -p "$DIAG/state" "$DIAG/discovery" "$DIAG/paper" "$DIAG/logs"

[[ -x "$PY" ]] || { echo "DIAG_FATAL=PYTHON_MISSING:$PY" >&2; exit 2; }
[[ -f "$APP/scripts/spot_v4_discovery_cycle_rc1.py" ]] || { echo "DIAG_FATAL=DISCOVERY_SCRIPT_MISSING" >&2; exit 2; }
[[ -f "$RUNTIME/.env" ]] || { echo "DIAG_FATAL=ENV_MISSING:$RUNTIME/.env" >&2; exit 2; }

# Diagnostic cohort clock only. This is isolated under /mnt/spot/ext/tmp and
# never becomes the active V4 cohort CUTOVER_AT.
date -u +%Y-%m-%dT%H:%M:%SZ > "$DIAG/CUTOVER_AT"

set -a
# shellcheck disable=SC1090
source "$RUNTIME/.env"
set +a

set +e
SPOT_V4_SHADOW_TELEGRAM_ENABLED=false \
  "$PY" "$APP/scripts/spot_v4_discovery_cycle_rc1.py" \
    --git-root "$APP" \
    --runtime-root "$DIAG" \
    --python "$PY" \
    --max-symbols 400 \
    --workers 8 \
    --revalidation-workers 6
RC=$?
set -e

echo "SPOT_V4_RC1_DISCOVERY_DIAG_RC=$RC"
echo "DIAG_DIR=$DIAG"

if [[ -s "$DIAG/state/discovery_status.json" ]]; then
  echo "DISCOVERY_STATUS_BEGIN"
  cat "$DIAG/state/discovery_status.json"
  echo "DISCOVERY_STATUS_END"
fi

LOG="$(find "$DIAG/logs" -maxdepth 1 -type f -name 'discovery_*.log' -print | LC_ALL=C sort | tail -n 1 || true)"
if [[ -n "$LOG" && -s "$LOG" ]]; then
  echo "DISCOVERY_LOG=$LOG"
  echo "DISCOVERY_ERROR_LINES_BEGIN"
  grep -nE 'Traceback|ERROR|FATAL|RuntimeError|ModuleNotFoundError|ImportError|FileNotFoundError|KeyError|usage:|unrecognized arguments|Exception' "$LOG" | tail -n 120 || true
  echo "DISCOVERY_ERROR_LINES_END"
  echo "DISCOVERY_LOG_TAIL_BEGIN"
  tail -n 180 "$LOG"
  echo "DISCOVERY_LOG_TAIL_END"
else
  echo "DISCOVERY_LOG_MISSING=TRUE"
fi

# Keep evidence only inside the approved temporary area. Do not copy .env or
# secrets into diagnostic output directories.
exit "$RC"
