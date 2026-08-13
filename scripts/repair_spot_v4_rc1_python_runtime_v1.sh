#!/usr/bin/env bash
set -Eeuo pipefail

RUNTIME="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
APP="${SPOT_V4_APP_ROOT:-$RUNTIME/app}"
VENV="$RUNTIME/.venv"
PY="$VENV/bin/python"
REQ="$APP/requirements.txt"
MANIFEST="$RUNTIME/PYTHON_RUNTIME_FREEZE.txt"
STATUS="$RUNTIME/PYTHON_RUNTIME_STATUS.json"
SYSTEM_PYTHON="${SPOT_V4_SYSTEM_PYTHON:-/usr/bin/python3}"

[[ ! -s "$RUNTIME/CUTOVER_AT" ]] || { echo "V4_FATAL=ACTIVE_COHORT_IMMUTABLE_RUNTIME_REPAIR_REFUSED" >&2; exit 2; }
[[ ! -s "$RUNTIME/ACTIVE_OWNER.json" ]] || { echo "V4_FATAL=ACTIVE_OWNER_RUNTIME_REPAIR_REFUSED" >&2; exit 2; }
[[ -f "$REQ" ]] || { echo "V4_FATAL=REQUIREMENTS_MISSING:$REQ" >&2; exit 2; }
[[ -x "$SYSTEM_PYTHON" ]] || { echo "V4_FATAL=SYSTEM_PYTHON_MISSING:$SYSTEM_PYTHON" >&2; exit 2; }

# RC1 is not active yet, so the runtime venv may be rebuilt deterministically.
# Use /usr/bin/python3 and pip isolated mode so an activated legacy venv, pip
# environment variables, user pip config, PYTHONPATH or PYTHONHOME cannot redirect
# dependency installation into another prefix.
rm -rf "$VENV"
"$SYSTEM_PYTHON" -m venv "$VENV"

env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV -u PIP_PREFIX -u PIP_TARGET \
  "$PY" -m pip --isolated install --disable-pip-version-check -q --upgrade pip

env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV -u PIP_PREFIX -u PIP_TARGET \
  "$PY" -m pip --isolated install --disable-pip-version-check -q -r "$REQ"

env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV -u PIP_PREFIX -u PIP_TARGET \
  "$PY" -m pip --isolated check

# Pass the fixed runtime-owned STATUS path explicitly. Do not infer it from
# Path(sys.executable).resolve(): a venv interpreter is commonly a symlink to
# /usr/bin/python*, and resolving that symlink would escape the approved V4 root.
"$PY" - "$STATUS" <<'PY'
import importlib
import json
from datetime import UTC, datetime
from pathlib import Path
import sys

required = ("pandas", "numpy", "requests", "tabulate")
versions = {}
for name in required:
    module = importlib.import_module(name)
    versions[name] = str(getattr(module, "__version__", "unknown"))

status = Path(sys.argv[1])
status.write_text(json.dumps({
    "verified_at": datetime.now(UTC).isoformat(),
    "python": sys.executable,
    "python_version": sys.version.split()[0],
    "required_imports": versions,
    "dependency_check": "PASS",
    "active_cohort": False,
}, sort_keys=True, indent=2) + "\n", encoding="utf-8")
print("PYTHON_IMPORT_PROBE=PASS")
print("REQUIRED_IMPORTS=" + ",".join(required))
PY

"$PY" -m pip --isolated freeze | LC_ALL=C sort > "$MANIFEST"
chmod 600 "$MANIFEST" "$STATUS"

echo "SPOT_V4_RC1_PYTHON_RUNTIME_REPAIR=PASS"
echo "RUNTIME=$RUNTIME"
echo "PYTHON=$PY"
echo "PIP_CHECK=PASS"
echo "PYTHON_IMPORT_PROBE=PASS"
echo "STATUS_PATH=$STATUS"
echo "LIVE_ORDER_CHANGE=NO"
