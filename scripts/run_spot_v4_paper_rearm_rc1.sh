#!/usr/bin/env bash
set -euo pipefail

GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
PY="${SPOT_V4_PYTHON:-$RUNTIME_ROOT/.venv/bin/python}"
ENV_FILE="$RUNTIME_ROOT/.env"
LOG_DIR="$RUNTIME_ROOT/logs"

mkdir -p "$LOG_DIR" "$RUNTIME_ROOT/paper"
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

"$PY" "$GIT_ROOT/scripts/spot_v4_paper_rearm_rc1.py" \
  --git-root "$GIT_ROOT" \
  --runtime-root "$RUNTIME_ROOT" \
  >>"$LOG_DIR/paper_rearm_stream.log" 2>&1
