#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
import numpy
import pandas

from screener_v33.config import VERSION
from screener_v33.observability import (
    METRICS_SCHEMA_VERSION,
)
from scripts.classify_cohort_verdict_v3319 import (
    classify_cohort_verdict,
)

print("VERSION=" + VERSION)
print("PANDAS=" + pandas.__version__)
print("NUMPY=" + numpy.__version__)
print("METRICS_SCHEMA_VERSION=" + METRICS_SCHEMA_VERSION)

assert VERSION == "3.3.19"
assert METRICS_SCHEMA_VERSION == "1.1.0"

lines, code = classify_cohort_verdict(
    total=8,
    structural_pass=2,
    target_first_pass=2,
    confirmed_fail=4,
    pending=2,
)
assert code == 4
assert "FAIL_FULL_COHORT_ACCEPTANCE" in lines
assert "PENDING_WINDOW_MATURITY_REMAINS" in lines
print("COHORT_VERDICT_PRECEDENCE=PASS")
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3319_ACCOUNTING_CONSISTENCY"
