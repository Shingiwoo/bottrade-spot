#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
import numpy
import pandas
from screener_v33.config import VERSION

print("VERSION=" + VERSION)
print("PANDAS=" + pandas.__version__)
print("NUMPY=" + numpy.__version__)
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V338_STATIC_SNAPSHOT_SIGNAL_PIPELINE"
