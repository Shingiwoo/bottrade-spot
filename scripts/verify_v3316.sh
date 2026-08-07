#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
import numpy
import pandas

from screener_v33.config import VERSION
from screener_v33.signals import trigger_interval_for_record

print("VERSION=" + VERSION)
print("PANDAS=" + pandas.__version__)
print("NUMPY=" + numpy.__version__)

assert VERSION == "3.3.16"
assert trigger_interval_for_record(
    {"best_mode": "CONTINUATION_RECLAIM"},
    "MAIN",
) == "5m"
print("CONTINUATION_TRIGGER_MAPPING=PASS")
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3316_STRUCTURAL_INVALIDATION_CONTINUATION"
