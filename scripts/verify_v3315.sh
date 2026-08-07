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

assert VERSION == "3.3.15"
assert trigger_interval_for_record(
    {"watch_lane": "FAST_RELOAD"}, "PUMP"
) == "1m"
assert trigger_interval_for_record(
    {"watch_lane": "PUMP_SQUEEZE"}, "PUMP"
) == "5m"
assert trigger_interval_for_record(
    {"best_mode": "PULLBACK"}, "MAIN"
) == "15m"
print("MODE_TRIGGER_MAPPING=PASS")
PY

python - <<'PY'
from pathlib import Path

root = Path("screener_v33")
offenders = [
    str(path)
    for path in root.glob("*.py")
    if "pd.Timedelta(" in path.read_text(encoding="utf-8")
]
assert not offenders, f"GENERIC_TIMEDELTA_FOUND={offenders}"
print("EXPLICIT_TIMEDELTA_UNITS=PASS")
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

if [[ "${SKIP_NETWORK_ACCEPTANCE:-0}" == "1" ]]; then
  echo "MIRA_NETWORK_ACCEPTANCE=SKIPPED_EXPLICITLY"
else
  bash scripts/verify_mira_pre_pump.sh
fi

echo "PASS_V3315_PANDAS_TIMDELTA_COMPATIBILITY"
