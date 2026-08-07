#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 - <<'PY'
from screener_v33.config import CONFIG, VERSION
assert VERSION == "3.3.34", VERSION
assert CONFIG["LIVE_TICKER_MAX_AGE_SECONDS"] > 0
assert CONFIG["LIVE_EXCHANGE_INFO_CACHE_SECONDS"] > 0
assert CONFIG["LIVE_KLINE_MAX_AGE_SECONDS"]["5m"] <= 600
assert CONFIG["SNR_READY_REQUIRE_MATURE_SUPPORT"] is True
assert CONFIG["PRE_PUMP_PREMIUM_REQUIRES_RETEST"] is True
print(f"VERSION={VERSION}")
print("V3334_CONFIG_CONTRACT=PASS")
PY

python3 -m compileall -q coin_screener_v3_3.py screener_v33 scripts
bash -n scripts/run_shadow_v3334.sh

grep -q 'telegram_delivery_v3334.json' screener_v33/telegram_notifier.py
grep -q 'lifecycle_store_v3334.json' coin_screener_v3_3.py
grep -q 'gainer_persistence_v3334.json' screener_v33/gainer_persistence.py
grep -q 'telegram_scan_summary_v3334.json' coin_screener_v3_3.py
grep -q 'exchangeInfo' screener_v33/client.py
grep -q 'NON_TRADING_SPOT_MARKET' screener_v33/market_guard.py
grep -q 'LIVE_ORDERBOOK_UNAVAILABLE' screener_v33/market_guard.py
grep -q 'STALE_TRIGGER_CANDLE' screener_v33/signals.py
grep -q 'inside_active_resistance' screener_v33/support_resistance.py
grep -q 'LIFECYCLE_ACTIVE_IMPORTED=0' scripts/migrate_state_v3333_to_v3334.py
grep -q 'SOURCE_STATE_DELETED=NO' scripts/migrate_state_v3333_to_v3334.py
grep -q 'CURRENT_WINDOW_ONLY' scripts/smc_shadow_report_v3334.py
echo "V3334_SOURCE_CONTRACT=PASS"

python3 scripts/validate_market_guard_v3334.py

pytest_output="$(python3 -m pytest -q)"
echo "$pytest_output"
passed="$(printf '%s\n' "$pytest_output" | grep -Eo '[0-9]+ passed' | tail -n1 | awk '{print $1}')"
[[ "$passed" == "281" ]]
echo "UNIT_TEST_SUITE=${passed}_PASS"

python3 - <<'PY'
from pathlib import Path
from screener_v33.client import BinancePublicClient
from screener_v33.signals import _execution_price

break_info = {
    "status": "BREAK",
    "quoteAsset": "USDT",
    "isSpotTradingAllowed": True,
    "orderTypes": ["LIMIT", "MARKET"],
}
assert BinancePublicClient._spot_symbol_is_active(break_info, "USDT") is False
last, bid, ask = _execution_price({"lastPrice": "1", "bidPrice": "0", "askPrice": "0"})
assert last == 1 and bid == 0 and ask == 0
for path in (
    Path("scripts/run_shadow_v3334.sh"),
    Path("scripts/shadow_acceptance_v3334.py"),
    Path("scripts/migrate_state_v3333_to_v3334.py"),
):
    assert path.exists(), path
print("V3334_DOMAIN_CONTROLS=PASS")
PY

if [[ -f MANIFEST.json ]]; then
  python3 scripts/verify_manifest_v3334.py
fi

echo "PASS_V3334_ACTIVE_SPOT_FRESHNESS_HTF_PARITY"
