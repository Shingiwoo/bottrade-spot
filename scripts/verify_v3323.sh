#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

python - <<'PY'
from screener_v33.config import VERSION

print("VERSION=" + VERSION)
assert VERSION == "3.3.23"
print("ACCEPTANCE_HARNESS_ROOT_BOOTSTRAP=PASS")
PY

TMP_CWD="$(mktemp -d)"
trap 'rm -rf "$TMP_CWD"' EXIT
(
  cd "$TMP_CWD"
  env -u PYTHONPATH python         "$ROOT/scripts/replay_discovery_sweep_v3323.py"         --help >/dev/null
)
echo "DIRECT_SCRIPT_IMPORT_FROM_EXTERNAL_CWD=PASS"

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3323_ACCEPTANCE_HARNESS_BOOTSTRAP"
