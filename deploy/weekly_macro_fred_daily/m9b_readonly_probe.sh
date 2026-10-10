#!/usr/bin/env bash
set -euo pipefail
# Read-only FRED daily cache -> M9B historical series canary. No key/network,
# macro baseline/revision mutation, M9B publication or trading changes.
if (( EUID != 0 ));then echo ROOT_REQUIRED=YES;exit 77;fi
if [[ $# -ne 2 || ! "$1" =~ ^[0-9a-f]{40}$ || ! "$2" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}/[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]];then
  echo "USAGE: sudo bash m9b_fred_cache_probe.sh <exact-merge-SHA> <YYYY-MM-DD/YYYY-MM-DD>"
  exit 64
fi
SHA="$1"
WEEK="$2"
REPO=/home/bottrade-spot-sync
PY=/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python
CACHE=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fred_daily_history_v1
STATE=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1
ENV=/etc/bottrade-spot/spot-v4-unified-bs.env
TEMP=$(mktemp -d /tmp/m9b-fred-history-probe.XXXXXXXX)
trap 'rm -rf "$TEMP"' EXIT

echo SPOT_V4_M9B_FRED_DAILY_READ_ONLY_PROBE
echo "SOURCE_SHA=$SHA"
git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"
grep -Fxq SPOT_V4_MACRO_REACTION_AUTO=0 "$ENV"
grep -Fxq SPOT_V4_MACRO_WEEKLY_AUTO=0 "$ENV"
grep -q '^FINAL_STATUS=PASS_FRED_DAILY_ISOLATED_REFRESH_TIMER$' "$CACHE/deploy.receipt.txt"
test "$(systemctl is-active spot-v4-fred-daily-v1.timer)" = active
test "$(systemctl show spot-v4-fred-daily-v1.service -p Result --value)" = success

FILES=(
  screener_v33/spot_v4/macro_reaction_snapshot_v1.py
  screener_v33/spot_v4/macro_weekly_source_packet_v1.py
  screener_v33/spot_v4/macro_fred_daily_history_v1.py
  screener_v33/spot_v4/macro_fred_daily_cache_v1.py
  screener_v33/spot_v4/macro_fred_daily_momentum_v1.py
  screener_v33/spot_v4/macro_baseline_v1.py
  screener_v33/spot_v4/macro_revision_v1.py
  screener_v33/spot_v4/macro_calendar_overlay_v1.py
  screener_v33/spot_v4/macro_m9b_calendar_overlay_bridge_v1.py
  screener_v33/spot_v4/macro_m9b_btc_quality_v1.py
  screener_v33/spot_v4/macro_m9b_btc_closed_bars_v1.py
  screener_v33/spot_v4/macro_m9b_btc_closed_15m_flow_v1.py
  screener_v33/spot_v4/macro_m9b_btc_causal_swing_v1.py
  screener_v33/spot_v4/macro_m9b_btc_visible_spot_depth_v1.py
  screener_v33/spot_v4/macro_m9b_btc_participant_positioning_v1.py
  screener_v33/spot_v4/macro_m9b_treasury_fred_daily_crosscheck_v1.py
  screener_v33/spot_v4/macro_m9b_bea_week_discovery_v1.py
  screener_v33/spot_v4/macro_m9b_census_calendar_v1.py
  screener_v33/spot_v4/macro_m9b_census_fed_week_audit_v1.py
  screener_v33/spot_v4/macro_m9b_official_calendar_reconciliation_v1.py
  scripts/spot_v4_macro_weekly_source_packet_v1.py
)
for file in "${FILES[@]}";do
  mkdir -p "$TEMP/$(dirname "$file")"
  git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$file" > "$TEMP/$file"
done
# Strictly isolated namespace; no imports from active trading runtime.
printf '\n' > "$TEMP/screener_v33/__init__.py"
printf '\n' > "$TEMP/screener_v33/spot_v4/__init__.py"
PYTHONDONTWRITEBYTECODE=1 "$PY" - "$TEMP" <<'PYCODE'
import ast,sys
from pathlib import Path
root=Path(sys.argv[1])
for file in root.rglob("*.py"):ast.parse(file.read_text(),filename=str(file))
print("SOURCE_SYNTAX_EXACT_SHA=PASS")
PYCODE

BEFORE_BASE=$(sha256sum "$STATE/macro_baseline_active.json" | cut -d' ' -f1)
BEFORE_REV=$(sha256sum "$STATE/macro_revision_active.json" | cut -d' ' -f1)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TEMP" "$PY" \
  "$TEMP/scripts/spot_v4_macro_weekly_source_packet_v1.py" \
  --week-id "$WEEK" \
  --fred-cache-root "$CACHE" \
  --calendar-overlay-root "$STATE" > "$TEMP/preview.json"
PYTHONDONTWRITEBYTECODE=1 "$PY" - "$TEMP/preview.json" <<'PYRECEIPT'
import json,sys
from pathlib import Path
data=json.loads(Path(sys.argv[1]).read_text())
assert data["status"]=="M9B_FRED_CALENDAR_PREVIEW_READY"
assert set(data["historical_sources"])=={"DGS2","DGS10","DTWEXBGS","DCOILWTICO"}
assert data["calendar_inventory_verified"] is False
assert data["calendar_overlay_event_count"]>=1
assert data["calendar_status"]=="PARTIAL"
assert data["fred_daily_curve_status"]=="FRED_DAILY_RATE_CURVE_CONTEXT_AVAILABLE"
assert data["fred_daily_curve_observation_date"] is not None
assert isinstance(data["fred_daily_2s10s_spread_bp"],(int,float))
assert data["dxy_true_index_status"]=="UNAVAILABLE"
assert data["m9b_gate_status"]!="READY_FOR_REASONING"
assert data["weekly_source_packet_published"] is False
assert data["canonical_macro_pointer_mutation"] is False
assert data["m9f_reaction_eligible"] is False
assert data["network_call_count"]==0
print(json.dumps(data,sort_keys=True,ensure_ascii=False))
print("CALENDAR_WEEK_INVENTORY=UNVERIFIED")
print("FRED_AND_M9E_SCHEDULE_SUBSET=PASS")
PYRECEIPT
test "$(sha256sum "$STATE/macro_baseline_active.json" | cut -d' ' -f1)" = "$BEFORE_BASE"
test "$(sha256sum "$STATE/macro_revision_active.json" | cut -d' ' -f1)" = "$BEFORE_REV"
echo "BASELINE_AND_ACTIVE_REVISION=UNCHANGED"
echo "M9B_CANONICAL_POINTER_MUTATION=NO"
echo "M9F_REACTION_AUTO=OFF"
echo "FRED_NETWORK_REQUESTS=0"
echo "READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO"
echo "FINAL_STATUS=PASS_M9B_FRED_M9E_CALENDAR_READ_ONLY_PREVIEW"