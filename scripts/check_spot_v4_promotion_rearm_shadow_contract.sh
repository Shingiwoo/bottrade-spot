#!/usr/bin/env bash
set -Eeuo pipefail

BASE="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
PYTHON="${SPOT_V4_CONTRACT_PYTHON:-${BASE}/.venv/bin/python}"
[[ -x "$PYTHON" ]] || PYTHON="$(command -v python3)"

required=(
  scripts/spot_v4_promotion_rearm_shadow_v1.py
  tests/test_spot_v4_promotion_rearm_shadow_v1.py
  screener_v33/spot_v4/contracts.py
)
for rel in "${required[@]}"; do
  [[ -f "$BASE/$rel" ]] || { echo "MISSING=$rel"; exit 1; }
done

grep -q 'SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1' "$BASE/scripts/spot_v4_promotion_rearm_shadow_v1.py"
grep -q 'ema13_min_hold_bars' "$BASE/scripts/spot_v4_promotion_rearm_shadow_v1.py"
grep -q 'opposing_volume_contracting_required' "$BASE/scripts/spot_v4_promotion_rearm_shadow_v1.py"
grep -q 'PRODUCTION_GATE_CHANGE=NO' "$BASE/scripts/spot_v4_promotion_rearm_shadow_v1.py"

PYTHONPATH="$BASE" "$PYTHON" -m py_compile \
  "$BASE/scripts/spot_v4_promotion_rearm_shadow_v1.py"

PYTHONPATH="$BASE" "$PYTHON" -W error::DeprecationWarning -m pytest -q \
  "$BASE/tests/test_spot_v4_promotion_rearm_shadow_v1.py"

! grep -E 'create_order\(|new_order\(|api/v3/order|order_market_buy|order_limit_buy' \
  "$BASE/scripts/spot_v4_promotion_rearm_shadow_v1.py" || {
  echo "SPOT_V4_PROMOTION_SHADOW_ORDER_ENDPOINT_DETECTED"; exit 1;
}

echo "SPOT_V4_PROMOTION_REARM_SHADOW_CONTRACT=PASS"
echo "SPOT_V4_PROMOTION_REARM_EXECUTION_EFFECT=NONE"
