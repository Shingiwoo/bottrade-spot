#!/usr/bin/env bash
set -Eeuo pipefail

GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
RUNTIME="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
MANAGER="$GIT_ROOT/scripts/manage_spot_v4_rc1_paper_cutover.sh"

[[ -x /usr/bin/python3 ]] || { echo "V4_FATAL=SYSTEM_PYTHON_MISSING:/usr/bin/python3" >&2; exit 2; }
[[ -f "$MANAGER" ]] || { echo "V4_FATAL=CUTOVER_MANAGER_MISSING:$MANAGER" >&2; exit 2; }
[[ ! -s "$RUNTIME/CUTOVER_AT" ]] || { echo "V4_FATAL=ACTIVE_COHORT_IMMUTABLE_PREPARE_REFUSED" >&2; exit 2; }
[[ ! -s "$RUNTIME/ACTIVE_OWNER.json" ]] || { echo "V4_FATAL=ACTIVE_OWNER_PREPARE_REFUSED" >&2; exit 2; }

# First freeze the exact Git HEAD into runtime/app using the reviewed manager.
/usr/bin/bash "$MANAGER" prepare

APP="$RUNTIME/app"
PY="$RUNTIME/.venv/bin/python"
REPAIR="$APP/scripts/repair_spot_v4_rc1_python_runtime_v1.sh"
STATUS="$RUNTIME/PYTHON_RUNTIME_STATUS.json"
FREEZE="$RUNTIME/PYTHON_RUNTIME_FREEZE.txt"
APP_MANIFEST="$RUNTIME/APP_MANIFEST.sha256"
SOURCE_SHA="$RUNTIME/SOURCE_GIT_SHA"

[[ -f "$REPAIR" ]] || { echo "V4_FATAL=FROZEN_RUNTIME_REPAIR_MISSING:$REPAIR" >&2; exit 2; }

# Rebuild the venv after the app snapshot is frozen. This intentionally happens
# even if the manager's pip step returned success: the previous preflight proved
# that an inherited shell/pip environment can make a successful install command
# leave the V4 interpreter without required packages.
SPOT_V4_RUNTIME_ROOT="$RUNTIME" \
SPOT_V4_APP_ROOT="$APP" \
SPOT_V4_SYSTEM_PYTHON=/usr/bin/python3 \
  /usr/bin/bash "$REPAIR"

[[ -x "$PY" ]] || { echo "V4_FATAL=V4_PYTHON_MISSING_AFTER_REPAIR" >&2; exit 2; }
[[ -s "$STATUS" ]] || { echo "V4_FATAL=PYTHON_RUNTIME_STATUS_MISSING:$STATUS" >&2; exit 2; }
[[ -s "$FREEZE" ]] || { echo "V4_FATAL=PYTHON_RUNTIME_FREEZE_MISSING:$FREEZE" >&2; exit 2; }
[[ -s "$SOURCE_SHA" ]] || { echo "V4_FATAL=SOURCE_GIT_SHA_MISSING" >&2; exit 2; }
[[ -s "$APP_MANIFEST" ]] || { echo "V4_FATAL=APP_MANIFEST_MISSING" >&2; exit 2; }

(cd "$APP" && sha256sum -c "$APP_MANIFEST" >/dev/null)

env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV -u PIP_PREFIX -u PIP_TARGET \
  "$PY" - <<'PY'
import importlib
required = ("pandas", "numpy", "requests", "tabulate")
for name in required:
    importlib.import_module(name)
print("FROZEN_RUNTIME_IMPORT_PROBE=PASS")
PY

GIT_SHA="$(git -C "$GIT_ROOT" rev-parse HEAD)"
FROZEN_SHA="$(cat "$SOURCE_SHA")"
[[ "$GIT_SHA" == "$FROZEN_SHA" ]] || {
  echo "V4_FATAL=FROZEN_SOURCE_SHA_MISMATCH" >&2
  echo "GIT_SHA=$GIT_SHA" >&2
  echo "FROZEN_SHA=$FROZEN_SHA" >&2
  exit 2
}

echo "SPOT_V4_RC1_PREPARE_V2=PASS"
echo "SOURCE_GIT_SHA=$FROZEN_SHA"
echo "APP_MANIFEST=PASS"
echo "PYTHON_RUNTIME_STATUS=PASS"
echo "FROZEN_RUNTIME_DEPS=PASS"
echo "CUTOVER_NOT_STARTED=TRUE"
echo "LIVE_ORDER_CHANGE=NO"
