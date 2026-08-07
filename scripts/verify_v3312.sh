#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
from screener_v33.config import VERSION

print("VERSION=" + VERSION)
assert VERSION == "3.3.12"
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3312_RESPONSIVE_PUMP_TABLE"
