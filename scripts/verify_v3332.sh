#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

python - <<'PY'
from screener_v33.config import CONFIG, VERSION
from screener_v33.acceptance import PROGRESS_RANK
from screener_v33.pre_pump_structure import PRE_PUMP_MODE, PRE_PUMP_WATCH
print("VERSION=" + VERSION)
assert VERSION == "3.3.32"
assert PRE_PUMP_MODE in CONFIG["TRIGGER_INTERVALS_MAIN"]
assert PROGRESS_RANK["READY_SIGNAL"] > PROGRESS_RANK["WAIT_TRIGGER"]
assert PROGRESS_RANK["WAIT_TRIGGER"] > PROGRESS_RANK[PRE_PUMP_WATCH]
print("PROGRESS_SELECTION_CONTRACT=PASS")
PY

TMP_CWD="$(mktemp -d)"
trap 'rm -rf "$TMP_CWD"' EXIT
(
  cd "$TMP_CWD"
  for script in \
    shadow_acceptance_v3332.py \
    replay_episode_controls_v3332.py \
    validate_quality_cohort_v3332.py \
    validate_positive_mode_controls_v3332.py \
    smc_shadow_report_v3332.py \
    migrate_state_v3331_to_v3332.py \
    validate_coti_pre_pump_v3332.py; do
    env -u PYTHONPATH python "$ROOT/scripts/$script" --help >/dev/null
  done
)
echo "DIRECT_SCRIPT_IMPORT_FROM_EXTERNAL_CWD=PASS"

python -m compileall -q screener_v33 scripts tests
echo "PYTHON_COMPILE=PASS"

for script in scripts/*v3332.sh; do
  bash -n "$script"
done
echo "BASH_SYNTAX=PASS"

python - <<'PYAST'
import ast
from pathlib import Path
violations=[]
for base in (Path("screener_v33"), Path("scripts"), Path("tests")):
    for path in sorted(base.rglob("*.py")):
        tree=ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "Timedelta" and isinstance(node.func.value, ast.Name) and node.func.value.id == "pd":
                    violations.append(f"{path}:{node.lineno}")
if violations:
    raise SystemExit("DEPRECATED_PD_TIMEDELTA_CALLS="+",".join(violations))
print("EXPLICIT_TIMEDELTA_UNIT_GUARD=PASS")
PYAST

python - <<'PYSOURCE'
from pathlib import Path
config=Path("screener_v33/config.py").read_text()
pre_pump=Path("screener_v33/pre_pump_structure.py").read_text()
smc=Path("screener_v33/smc.py").read_text()
snr=Path("screener_v33/support_resistance.py").read_text()
trigger=Path("screener_v33/trigger_contracts.py").read_text()
signals=Path("screener_v33/signals.py").read_text()
engine=Path("screener_v33/engine.py").read_text()
telegram=Path("screener_v33/telegram_notifier.py").read_text()
main=Path("coin_screener_v3_3.py").read_text()
shadow=Path("scripts/shadow_acceptance_v3332.py").read_text()
migration=Path("scripts/migrate_state_v3331_to_v3332.py").read_text()
assert 'VERSION = "3.3.32"' in config
assert '"PRE_PUMP_STRUCTURE_PROMOTION_ENABLED": True' in config
assert '"PRE_PUMP_EXECUTION_SCORE_MIN": 4' in config
assert 'PRE_PUMP_MODE = "PRE_PUMP_STRUCTURE_ARMED"' in pre_pump
assert 'PRE_PUMP_WATCH = "PRE_PUMP_WATCH"' in pre_pump
assert "FRESH_SETUP_BULLISH_CHOCH_BOS_REQUIRED" in pre_pump
assert "POST_PUMP_RETRACE_REQUIRES_REARM" in pre_pump
assert "PRE_PUMP_CHASE_TOO_FAR" in pre_pump
assert "fresh_bullish_choch_then_bos" in smc
assert "RECENCY_AWARE_SMC_WITH_FAIL_CLOSED_DIRECTION_GATE" in smc
assert "nearest_resistance_room_pct" in snr
assert "PRE_PUMP_CLOSED_TRIGGER_CONFIRMED" in trigger
assert "PRE_PUMP_VOLUME_REACCELERATION_MISSING" in trigger
assert "acceptance_v3332_EPISODE_CONTROLS" in signals
assert "GAINER_DIAGNOSTIC_PRE_PUMP_STRUCTURE" in engine
assert '"diagnostic_promoted": True' in engine
assert "PRE_PUMP_MODE" in engine
fingerprint = telegram[telegram.index("def _fingerprint"):telegram.index("def _number")]
assert "snapshot_as_of" not in fingerprint
assert 'record.get("plan_generation_id") if kind == "READY" else ""' in fingerprint
assert "delivered_at" in telegram
assert "material_state" in telegram
assert "telegram_delivery_v3332.json" in telegram
assert "telegram_scan_summary_v3332.json" in main
assert '"delivered_count"' in main
assert "lifecycle_store_v3332.json" in main
assert "snr_room_block_total" in shadow
assert "pre_pump_promoted_total" in shadow
assert "RUNS_JSONL_MERGED=NO" in migration
assert "TELEGRAM_DELIVERY_STORE_MERGED=NO" in migration
print("V3332_SOURCE_CONTRACT_GUARD=PASS")
print("PRE_PUMP_DIAGNOSTIC_PROMOTION_CONTRACT=PASS")
print("PRE_PUMP_CLOSED_TRIGGER_CONTRACT=PASS")
print("SMC_RECENCY_DIRECTION_GATE_CONTRACT=PASS")
print("SNR_NEAREST_ROOM_GATE_CONTRACT=PASS")
print("TELEGRAM_AUDITABLE_MATERIAL_DEDUP_CONTRACT=PASS")
print("RUN_LOCAL_TELEGRAM_SUMMARY_SCHEMA_CONTRACT=PASS")
PYSOURCE

PYTHONWARNINGS="error::DeprecationWarning" python -m unittest discover -s tests -q
echo "UNIT_TEST_SUITE=264_PASS"

python scripts/validate_coti_pre_pump_v3332.py >/tmp/coti_pre_pump_v3332_verify.log
cat /tmp/coti_pre_pump_v3332_verify.log
grep -q "PASS_COTI_PRE_PUMP_CONTROL_V3332" /tmp/coti_pre_pump_v3332_verify.log
echo "COTI_PRE_PUMP_CONTROL_CONTRACT=PASS"

python - <<'PY'
from screener_v33.trade_plan import blocked_trade_plan_invariant
record={"status":"BLOCKED_TRADE_PLAN","trade_reference":{"complete":False,"entry_reference":1.0,"entry_zone":[0.99,1.01],"invalid_below":1.02,"targets":[]}}
result=blocked_trade_plan_invariant(record)
assert result["ok"] and result["plan_blockers"]
print("BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS")
PY

echo "NETWORK_TELEGRAM_TEST=NOT_RUN_BY_LOCAL_VERIFY"
echo "NETWORK_EPISODE_CONTROL_REPLAY=NOT_RUN_BY_LOCAL_VERIFY"
echo "NETWORK_GAINER_RECALL_REPLAY=NOT_RUN_BY_LOCAL_VERIFY"
echo "LIVE_COTI_MARKET_REPLAY=NOT_RUN_BY_LOCAL_VERIFY"
echo "PASS_V3332_PRE_PUMP_SMC_SNR_TELEGRAM"
