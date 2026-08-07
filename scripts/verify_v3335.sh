#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 - <<'PY'
from screener_v33.config import CONFIG, VERSION
assert VERSION == "3.3.35", VERSION
assert CONFIG["LEADER_ROTATION_DISCOVERY_ENABLED"] is True
assert CONFIG["LEADER_ROTATION_MAX_CANDIDATES"] > 0
assert CONFIG["FORWARD_HIGH_MOVER_AUDIT_ENABLED"] is True
assert CONFIG["FORWARD_AUDIT_HORIZON_HOURS"] >= 24
assert CONFIG["PRE_PUMP_PREMIUM_REQUIRES_RETEST"] is True
assert CONFIG["PRE_PUMP_RETEST_EMA_HOLD_MIN_BARS"] >= 2
assert CONFIG["SNR_READY_REQUIRE_MATURE_SUPPORT"] is True
assert CONFIG["LIVE_TICKER_MAX_AGE_SECONDS"] > 0
assert CONFIG["LIVE_KLINE_MAX_AGE_SECONDS"]["5m"] <= 600
print(f"VERSION={VERSION}")
print("V3335_CONFIG_CONTRACT=PASS")
PY

python3 -m compileall -q coin_screener_v3_3.py screener_v33 scripts
bash -n scripts/run_shadow_v3335.sh
bash -n scripts/verify_v3335.sh

grep -q 'telegram_delivery_v3335.json' screener_v33/telegram_notifier.py
grep -q 'lifecycle_store_v3335.json' coin_screener_v3_3.py
grep -q 'gainer_persistence_v3335.json' screener_v33/gainer_persistence.py
grep -q 'telegram_scan_summary_v3335.json' coin_screener_v3_3.py
grep -q 'forward_high_mover_v3335.json' .env.example
grep -q 'SPOT_LEADER_ROTATION_DISCOVERY_V3335' screener_v33/leader_rotation.py
grep -q 'PREMIUM_RETEST_TWO_STAGE_CONFIRMED' screener_v33/premium_retest.py
grep -q 'WAIT_ROOM_REVALIDATION' screener_v33/signals.py
grep -q 'CANONICAL_ROOM_UNAVAILABLE' screener_v33/signals.py
grep -q 'FORWARD_HIGH_MOVER_AUDIT_V3335' screener_v33/forward_high_mover.py
grep -q 'compact_run_record' scripts/shadow_acceptance_v3335.py
grep -q 'LIFECYCLE_ACTIVE_IMPORTED=0' scripts/migrate_state_v3334_to_v3335.py
grep -q 'FORWARD_TRACKER_INITIALIZED=YES' scripts/migrate_state_v3334_to_v3335.py
grep -q 'SOURCE_STATE_DELETED=NO' scripts/migrate_state_v3334_to_v3335.py
grep -q 'CURRENT_WINDOW_ONLY' scripts/smc_shadow_report_v3335.py
grep -q 'EXECUTOR_ENABLED=NO' scripts/validate_discovery_retest_audit_v3335.py
echo "V3335_SOURCE_CONTRACT=PASS"

# Preserve the v3.3.34 market guard as a mandatory regression contract.
python3 scripts/validate_market_guard_v3334.py
python3 scripts/validate_discovery_retest_audit_v3335.py

# Non-destructive migration smoke test.
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/source/.screener_state" "$tmp/target"
cat > "$tmp/source/.screener_state/telegram_delivery_v3334.json" <<'JSON'
{"schema_version":"1.2.0","delivered":{"fp-old":{"delivered_at":"2026-08-01T00:00:00Z"}}}
JSON
cat > "$tmp/source/.screener_state/lifecycle_store_v3334.json" <<'JSON'
{"schema_version":"1.1.0","active_by_symbol":{"TESTUSDT":"PG-OLD"},"plans":{"PG-OLD":{"symbol":"TESTUSDT","outcome":"READY_SIGNAL"}}}
JSON
cat > "$tmp/source/.screener_state/gainer_persistence_v3334.json" <<'JSON'
{"schema_version":"1.0.0","symbols":{"TESTUSDT":{"consecutive_scans":2}}}
JSON
migration_output="$(python3 scripts/migrate_state_v3334_to_v3335.py --source-package "$tmp/source" --target-package "$tmp/target")"
printf '%s\n' "$migration_output"
grep -q 'STATE_MIGRATION_V3334_TO_V3335=PASS' <<<"$migration_output"
grep -q 'TELEGRAM_DELIVERED_COUNT=1' <<<"$migration_output"
grep -q 'LIFECYCLE_PLAN_COUNT=0' <<<"$migration_output"
grep -q 'SOURCE_STATE_DELETED=NO' <<<"$migration_output"
python3 - "$tmp/target" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1]) / ".screener_state"
telegram = json.loads((root / "telegram_delivery_v3335.json").read_text())
lifecycle = json.loads((root / "lifecycle_store_v3335.json").read_text())
forward = json.loads((root / "forward_high_mover_v3335.json").read_text())
assert len(telegram["delivered"]) == 1
assert lifecycle["plans"] == {} and lifecycle["active_by_symbol"] == {}
assert forward["active"] == {} and forward["summary"]["registered"] == 0
print("V3335_MIGRATION_CONTRACT=PASS")
PY

pytest_output="$(python3 -m pytest -q)"
printf '%s\n' "$pytest_output"
passed="$(printf '%s\n' "$pytest_output" | grep -Eo '[0-9]+ passed' | tail -n1 | awk '{print $1}')"
[[ "$passed" == "288" ]]
echo "UNIT_TEST_SUITE=${passed}_PASS"

python3 - <<'PY'
from pathlib import Path
from screener_v33.client import BinancePublicClient
from screener_v33.signals import _execution_price

assert BinancePublicClient._spot_symbol_is_active({
    "status": "BREAK", "quoteAsset": "USDT",
    "isSpotTradingAllowed": True, "orderTypes": ["LIMIT", "MARKET"],
}, "USDT") is False
last, bid, ask = _execution_price({"lastPrice": "1", "bidPrice": "0", "askPrice": "0"})
assert (last, bid, ask) == (1.0, 0.0, 0.0)
for path in (
    Path("scripts/run_shadow_v3335.sh"),
    Path("scripts/shadow_acceptance_v3335.py"),
    Path("scripts/compact_shadow_runs_v3335.py"),
    Path("scripts/migrate_state_v3334_to_v3335.py"),
    Path("scripts/spot_outcome_cohort_audit_v3335.py"),
    Path("scripts/continuous_coverage_monitor_v3335.py"),
):
    assert path.exists(), path
print("V3335_DOMAIN_CONTROLS=PASS")
print("LIVE_EXECUTOR_INCLUDED=NO")
PY

if [[ -f MANIFEST.json ]]; then
  python3 scripts/verify_manifest_v3335.py
fi

echo "PASS_V3335_LEADER_ROTATION_FORWARD_AUDIT_PREMIUM_RETEST"
