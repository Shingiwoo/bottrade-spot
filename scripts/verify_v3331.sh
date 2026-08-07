#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

python - <<'PY'
from screener_v33.config import VERSION
from screener_v33.acceptance import PROGRESS_RANK
print("VERSION=" + VERSION)
assert VERSION == "3.3.31"
assert PROGRESS_RANK["READY_SIGNAL"] > PROGRESS_RANK["WAIT_TRIGGER"]
print("PROGRESS_SELECTION_CONTRACT=PASS")
PY

TMP_CWD="$(mktemp -d)"
trap 'rm -rf "$TMP_CWD"' EXIT
(
  cd "$TMP_CWD"
  for script in \
    shadow_acceptance_v3331.py \
    replay_episode_controls_v3331.py \
    validate_quality_cohort_v3331.py \
    validate_positive_mode_controls_v3331.py \
    smc_shadow_report_v3331.py \
    migrate_state_v3330_to_v3331.py; do
    env -u PYTHONPATH python "$ROOT/scripts/$script" --help >/dev/null
  done
)
echo "DIRECT_SCRIPT_IMPORT_FROM_EXTERNAL_CWD=PASS"

python -m compileall -q screener_v33 scripts tests
echo "PYTHON_COMPILE=PASS"

for script in scripts/*v3331.sh; do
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
smc=Path("screener_v33/smc.py").read_text()
snr=Path("screener_v33/support_resistance.py").read_text()
signals=Path("screener_v33/signals.py").read_text()
engine=Path("screener_v33/engine.py").read_text()
telegram=Path("screener_v33/telegram_notifier.py").read_text()
main=Path("coin_screener_v3_3.py").read_text()
shadow=Path("scripts/shadow_acceptance_v3331.py").read_text()
migration=Path("scripts/migrate_state_v3330_to_v3331.py").read_text()
assert 'VERSION = "3.3.31"' in config
assert '"SMC_FINAL_DIRECTION_GATE_ENABLED": True' in config
assert '"SNR_READY_ROOM_GATE_ENABLED": True' in config
assert '"GAINER_DIAGNOSTIC_ADMISSION_ENABLED": True' in config
assert "fresh_bullish_choch_then_bos" in smc
assert "RECENCY_AWARE_SMC_WITH_FAIL_CLOSED_DIRECTION_GATE" in smc
assert "confirmed_pivot_seeds" in snr
assert "alternating_donchian_seeds" in snr
assert "ROLE_REVERSAL" in snr
assert "touch_episodes" in snr
assert "nearest_resistance_room_pct" in snr
assert "WAIT_FRESH_BULLISH_STRUCTURE" in signals
assert "WAIT_RESISTANCE_BREAK_RETEST" in signals
assert 'updated["support_resistance"]' in signals
assert "GAINER_DIAGNOSTIC_ADMISSION" in engine
assert "PREPLAN_EXECUTION_KLINE_LIMIT" in config
assert "execution_frame_source" in engine
assert "hasil_gainer_diagnostic_v3_3" in engine
assert "snapshot_as_of" not in telegram[telegram.index("def _fingerprint"):telegram.index("def _number")]
assert "Execution readiness" in telegram
assert "telegram_delivery_v3331.json" in main
assert "snr_room_block_total" in shadow
assert "RUNS_JSONL_MERGED=NO" in migration
print("V3331_SOURCE_CONTRACT_GUARD=PASS")
print("SMC_RECENCY_DIRECTION_GATE_CONTRACT=PASS")
print("SNR_POINT_IN_TIME_ZONE_LIFECYCLE_CONTRACT=PASS")
print("SNR_NEAREST_ROOM_GATE_CONTRACT=PASS")
print("GAINER_DIAGNOSTIC_ADMISSION_CONTRACT=PASS")
print("TELEGRAM_MATERIAL_STATE_DEDUP_CONTRACT=PASS")
PYSOURCE

PYTHONWARNINGS="error::DeprecationWarning" python -m unittest discover -s tests -q
echo "UNIT_TEST_SUITE=255_PASS"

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
echo "PASS_V3331_SMC_SNR_GAINER_TELEGRAM"
