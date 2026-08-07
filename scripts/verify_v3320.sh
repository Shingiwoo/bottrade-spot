#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
import numpy
import pandas

from screener_v33.admission import nearest_rank_quantile
from screener_v33.config import VERSION
from screener_v33.observability import METRICS_SCHEMA_VERSION

print("VERSION=" + VERSION)
print("PANDAS=" + pandas.__version__)
print("NUMPY=" + numpy.__version__)
print("METRICS_SCHEMA_VERSION=" + METRICS_SCHEMA_VERSION)

assert VERSION == "3.3.20"
assert METRICS_SCHEMA_VERSION == "1.2.0"
assert nearest_rank_quantile([10, 20, 30, 40, 50], 0.60) == 30
print("DYNAMIC_MAIN_ADMISSION_FORMULA=PASS")
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3320_DYNAMIC_MAIN_AND_PUMP_PROMOTION"
