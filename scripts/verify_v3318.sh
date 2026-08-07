#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
import numpy
import pandas

from screener_v33.config import VERSION
from screener_v33.historical import (
    _outcome_is_pending,
    _outcome_is_terminal,
)

print("VERSION=" + VERSION)
print("PANDAS=" + pandas.__version__)
print("NUMPY=" + numpy.__version__)

assert VERSION == "3.3.18"
assert _outcome_is_terminal({"outcome": "TARGET_FIRST"})
assert _outcome_is_terminal({"outcome": "STOP_FIRST"})
assert not _outcome_is_pending({"outcome": "TARGET_FIRST"})
assert not _outcome_is_pending({"outcome": "STOP_FIRST"})
assert _outcome_is_pending({
    "outcome": "PENDING_INCOMPLETE_WINDOW"
})
print("TERMINAL_PENDING_CLASSIFICATION=PASS")
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3318_TERMINAL_PENDING_ACCOUNTING"
