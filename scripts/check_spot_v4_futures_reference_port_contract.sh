#!/usr/bin/env bash
set -Eeuo pipefail

BASE="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
PYTHON="${SPOT_V4_CONTRACT_PYTHON:-${BASE}/.venv/bin/python}"
[[ -x "$PYTHON" ]] || PYTHON="$(command -v python3)"

required=(
  screener_v33/spot_v4/__init__.py
  screener_v33/spot_v4/contracts.py
  screener_v33/spot_v4/calibration.py
  screener_v33/spot_v4/targets.py
  screener_v33/spot_v4/lifecycle.py
  tests/test_spot_v4_futures_reference_port_v1.py
)
for rel in "${required[@]}"; do
  [[ -f "$BASE/$rel" ]] || { echo "MISSING=$rel"; exit 1; }
done

grep -q 'DEV_VERSION = "4.0.0-dev.1"' "$BASE/screener_v33/spot_v4/__init__.py"
grep -q 'SPOT_V4_POST_TERMINAL_REARM_V1' "$BASE/screener_v33/spot_v4/contracts.py"
grep -q 'SPOT_V4_FORWARD_MOVER_DENOMINATOR_V1' "$BASE/screener_v33/spot_v4/calibration.py"
grep -q 'SPOT_V4_ADAPTIVE_TARGET_MODEL_V1' "$BASE/screener_v33/spot_v4/targets.py"
grep -q 'SPOT_V4_MULTI_STAGE_PROFIT_LOCK_SHADOW_V1' "$BASE/screener_v33/spot_v4/lifecycle.py"

PYTHONPATH="$BASE" "$PYTHON" -m py_compile \
  "$BASE/screener_v33/spot_v4/__init__.py" \
  "$BASE/screener_v33/spot_v4/contracts.py" \
  "$BASE/screener_v33/spot_v4/calibration.py" \
  "$BASE/screener_v33/spot_v4/targets.py" \
  "$BASE/screener_v33/spot_v4/lifecycle.py"

PYTHONPATH="$BASE" "$PYTHON" -W error::DeprecationWarning -m pytest -q \
  "$BASE/tests/test_spot_v4_futures_reference_port_v1.py"

# V4 phase-1 must remain shadow-only.  No direct exchange order implementation
# is permitted in the new package.
! grep -R -E 'create_order\(|new_order\(|api/v3/order|order_market_buy|order_limit_buy' \
  "$BASE/screener_v33/spot_v4" || {
  echo "SPOT_V4_LIVE_ORDER_ENDPOINT_DETECTED"; exit 1;
}

# Final semantic version is intentionally not promoted during shadow validation.
if [[ -f "$BASE/VERSION" ]] && grep -qx '4\.0\.0' "$BASE/VERSION"; then
  echo "SPOT_V4_FINAL_VERSION_PROMOTED_TOO_EARLY"; exit 1
fi

echo "SPOT_V4_FUTURES_REFERENCE_PORT_CONTRACT=PASS"
echo "SPOT_V4_EXECUTION_EFFECT=NONE"
echo "SPOT_V4_FINAL_VERSION_PROMOTION=HOLD"
