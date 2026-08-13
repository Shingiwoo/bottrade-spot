#!/usr/bin/env bash
set -euo pipefail

RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
APP_ROOT="${SPOT_V4_APP_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
PY="${SPOT_V4_PYTHON:-$RUNTIME_ROOT/.venv/bin/python}"
ENV_FILE="$RUNTIME_ROOT/.env"
LOG_DIR="$RUNTIME_ROOT/logs"

mkdir -p "$LOG_DIR" "$RUNTIME_ROOT/paper"
[[ -x "$PY" ]] || { echo "SPOT_V4_RC1_1_REARM_FATAL=PYTHON_NOT_EXECUTABLE:$PY" >&2; exit 2; }
[[ -f "$APP_ROOT/scripts/spot_v4_paper_rearm_rc1_1.py" ]] || { echo "SPOT_V4_RC1_1_REARM_FATAL=APP_SNAPSHOT_INVALID:$APP_ROOT" >&2; exit 2; }

if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

export SPOT_V4_RUNTIME_ROOT="$RUNTIME_ROOT"
export SPOT_V4_APP_ROOT="$APP_ROOT"

"$PY" "$APP_ROOT/scripts/spot_v4_paper_rearm_rc1_1.py" \
  --git-root "$APP_ROOT" \
  --runtime-root "$RUNTIME_ROOT" \
  >>"$LOG_DIR/paper_rearm_stream.log" 2>&1
