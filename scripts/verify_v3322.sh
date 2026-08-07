#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
from screener_v33.config import CONFIG, VERSION

print("VERSION=" + VERSION)
assert VERSION == "3.3.22"
assert CONFIG["TRIGGER_INTERVALS_MAIN"]["PULLBACK"] == "5m"
assert CONFIG["IMPULSE_EPISODE_PERSIST_BARS_15M"] == 96
print("PULLBACK_DUAL_TRIGGER_CONFIG=PASS")
print("PERSISTENT_IMPULSE_EPISODE_CONFIG=PASS")
PY

python -m compileall -q .

PYTHONWARNINGS="error::DeprecationWarning"       python -m unittest discover -s tests -v

bash scripts/verify_mira_pre_pump.sh

echo "PASS_V3322_REPLAY_DISCOVERY_AND_EARLY_TRIGGER"
