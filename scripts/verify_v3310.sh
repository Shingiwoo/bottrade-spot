#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
from screener_v33.config import (
    EXCLUDED_BASE_ASSETS,
    VERSION,
)

print("VERSION=" + VERSION)
assert "WBTC" in EXCLUDED_BASE_ASSETS
print("WBTC_EXCLUSION=PASS")
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3310_WBTC_EXCLUSION_AND_PLAN_GEOMETRY"
