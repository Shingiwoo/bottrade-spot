#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 - <<'PY'
from screener_v33.config import CONFIG, VERSION
assert VERSION == "3.3.33", VERSION
assert CONFIG["SNR_READY_REQUIRE_MATURE_SUPPORT"] is True
assert CONFIG["PRE_PUMP_PREMIUM_REQUIRES_RETEST"] is True
assert CONFIG["PRE_PUMP_GAINER_PERSISTENCE_MIN_SCANS"] >= 2
assert CONFIG["PRE_PUMP_REARM_COOLDOWN_MINUTES"] > 0
print(f"VERSION={VERSION}")
print("V3333_CONFIG_CONTRACT=PASS")
PY

python3 -m compileall -q coin_screener_v3_3.py screener_v33 scripts
bash -n scripts/run_shadow_v3333.sh

grep -q 'telegram_delivery_v3333.json' screener_v33/telegram_notifier.py
grep -q 'TELEGRAM_THREAD_OUTCOME' .env.example
grep -q 'WAIT_REARM_STRUCTURE' screener_v33/signals.py
grep -q 'ROLE_REVERSAL_SUPPORT_NOT_MATURE' screener_v33/signals.py
grep -q 'CURRENT_WINDOW_ONLY' scripts/smc_shadow_report_v3333.py
grep -q 'SOURCE_STATE_DELETED=NO' scripts/migrate_state_v3332_to_v3333.py
echo "V3333_SOURCE_CONTRACT=PASS"

python3 scripts/validate_quality_rearm_v3333.py

pytest_output="$(python3 -m pytest -q)"
echo "$pytest_output"
passed="$(printf '%s\n' "$pytest_output" | grep -Eo '[0-9]+ passed' | tail -n1 | awk '{print $1}')"
[[ "$passed" == "274" ]]
echo "UNIT_TEST_SUITE=${passed}_PASS"

python3 - <<'PY'
import json
import tempfile
from pathlib import Path
from screener_v33.lifecycle_store import claim_ready_plan, update_outcome
from screener_v33.support_resistance import Zone

zone = Zone(
    direction="SUPPORT", top=1.01, bottom=1.0, base_price=1.0,
    timeframe="1h", method="ROLE_REVERSAL", origin_index=1,
    available_index=2, origin_at=None, available_at=None,
    duration_bars=0, touch_episodes=0,
)
assert zone.as_dict()["maturity_pass"] is False
zone.duration_bars = 1
zone.touch_episodes = 1
assert zone.as_dict()["maturity_pass"] is True

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / "lifecycle.json"
    first = {"symbol": "FFUSDT", "plan_generation_id": "PG-1", "best_mode": "PRE_PUMP_STRUCTURE_ARMED"}
    assert claim_ready_plan(first, "2026-07-29T00:00:00Z", path=path)["claimed"]
    update_outcome("PG-1", "STOP_FIRST", "2026-07-29T00:05:00Z", path=path)
    assert claim_ready_plan(dict(first), "2026-07-29T01:00:00Z", path=path)["reason"] == "TERMINAL_PLAN_RESURRECTION_BLOCKED"
    second = {"symbol": "FFUSDT", "plan_generation_id": "PG-2", "best_mode": "PRE_PUMP_STRUCTURE_ARMED"}
    result = claim_ready_plan(second, "2026-07-29T01:00:00Z", path=path)
    assert result["claimed"] and result["plan_generation_number"] == 2
print("V3333_DOMAIN_CONTROLS=PASS")
PY

if [[ -f MANIFEST.json ]]; then
  python3 scripts/verify_manifest_v3333.py
fi

echo "PASS_V3333_READY_QUALITY_REARM_TELEGRAM"
