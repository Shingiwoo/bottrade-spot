#!/usr/bin/env bash
set -euo pipefail

GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
PY="${SPOT_V4_PYTHON:-$RUNTIME_ROOT/.venv/bin/python}"
ENV_FILE="$RUNTIME_ROOT/.env"
LOG_DIR="$RUNTIME_ROOT/logs"
LOCK_FILE="$RUNTIME_ROOT/state/.discovery_launcher.lock"

mkdir -p "$LOG_DIR" "$RUNTIME_ROOT/state"
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "SPOT_V4_RC1_NATIVE_DISCOVERY_V1"
  echo "CYCLE_SKIPPED=LOCK_HELD"
  exit 0
fi

"$PY" "$GIT_ROOT/scripts/spot_v4_discovery_cycle_rc1.py" \
  --git-root "$GIT_ROOT" \
  --runtime-root "$RUNTIME_ROOT" \
  --python "$PY" \
  >>"$LOG_DIR/discovery_stream.log" 2>&1
