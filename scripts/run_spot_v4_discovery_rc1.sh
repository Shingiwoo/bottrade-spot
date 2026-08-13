#!/usr/bin/env bash
set -euo pipefail

RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
APP_ROOT="${SPOT_V4_APP_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
PY="${SPOT_V4_PYTHON:-$RUNTIME_ROOT/.venv/bin/python}"
ENV_FILE="$RUNTIME_ROOT/.env"
LOG_DIR="$RUNTIME_ROOT/logs"
LOCK_FILE="$RUNTIME_ROOT/state/.discovery_launcher.lock"
TRACKER="$RUNTIME_ROOT/state/forward_high_mover_v4.json"
TRACKER_JOURNAL="$RUNTIME_ROOT/state/forward_high_mover_v4.jsonl"

mkdir -p "$LOG_DIR" "$RUNTIME_ROOT/state"
[[ -x "$PY" ]] || { echo "SPOT_V4_RC1_DISCOVERY_FATAL=PYTHON_NOT_EXECUTABLE:$PY" >&2; exit 2; }
[[ -f "$APP_ROOT/scripts/spot_v4_discovery_cycle_rc1.py" ]] || { echo "SPOT_V4_RC1_DISCOVERY_FATAL=APP_SNAPSHOT_INVALID:$APP_ROOT" >&2; exit 2; }

if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

# A presentation-only runtime relocation may carry forward the same V4 cohort
# state.  Keep the tracker journal pointer local to the selected runtime before
# any reader/writer runs.  This changes storage location only; observation IDs,
# cohort timestamps and decision semantics are preserved.
if [[ -s "$TRACKER" ]]; then
  "$PY" - "$TRACKER" "$TRACKER_JOURNAL" <<'PY'
from pathlib import Path
import json,os,sys
path=Path(sys.argv[1]); journal=sys.argv[2]
try:
    payload=json.loads(path.read_text(encoding='utf-8'))
except (OSError,json.JSONDecodeError):
    payload={}
if isinstance(payload,dict) and payload.get('journal_path') != journal:
    payload['journal_path']=journal
    tmp=path.with_name(f'.{path.name}.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(payload,ensure_ascii=False,sort_keys=True,indent=2,default=str)+'\n',encoding='utf-8')
    os.replace(tmp,path)
PY
fi

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "SPOT_V4_RC1_NATIVE_DISCOVERY_V1"
  echo "CYCLE_SKIPPED=LOCK_HELD"
  exit 0
fi

"$PY" "$APP_ROOT/scripts/spot_v4_discovery_cycle_rc1.py" \
  --git-root "$APP_ROOT" \
  --runtime-root "$RUNTIME_ROOT" \
  --python "$PY" \
  >>"$LOG_DIR/discovery_stream.log" 2>&1
