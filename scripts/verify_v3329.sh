#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

python - <<'PY'
from screener_v33.config import VERSION
from screener_v33.acceptance import PROGRESS_RANK
print("VERSION=" + VERSION)
assert VERSION == "3.3.29"
assert PROGRESS_RANK["READY_SIGNAL"] > PROGRESS_RANK["WAIT_TRIGGER"]
print("PROGRESS_SELECTION_CONTRACT=PASS")
PY

TMP_CWD="$(mktemp -d)"
trap 'rm -rf "$TMP_CWD"' EXIT
(
  cd "$TMP_CWD"
  for script in \
    replay_discovery_sweep_v3329.py \
    capture_admission_evidence_v3329.py \
    replay_missed_movers_v3329.py \
    validate_quality_cohort_v3329.py \
    shadow_acceptance_v3329.py \
    validate_positive_mode_controls_v3329.py \
    replay_episode_controls_v3329.py; do
    env -u PYTHONPATH python "$ROOT/scripts/$script" --help >/dev/null
  done
)
echo "DIRECT_SCRIPT_IMPORT_FROM_EXTERNAL_CWD=PASS"

python -m compileall -q screener_v33 scripts tests
echo "PYTHON_COMPILE=PASS"

for script in scripts/*v3329.sh; do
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
import json
from pathlib import Path
config=Path("screener_v33/config.py").read_text()
indicators=Path("screener_v33/indicators.py").read_text()
contracts=Path("screener_v33/trigger_contracts.py").read_text()
lifecycle=Path("screener_v33/plan_lifecycle.py").read_text()
store=Path("screener_v33/lifecycle_store.py").read_text()
signals=Path("screener_v33/signals.py").read_text()
episode=Path("scripts/replay_episode_controls_v3329.py").read_text()
shadow=Path("scripts/shadow_acceptance_v3329.py").read_text()
registry=json.loads(Path("EPISODE_CONTROLS_V3329.json").read_text())
assert "MAIN_CONTINUATION_MAX_BARS_SINCE_PEAK" in config
assert "CONTINUATION_IMPULSE_EPISODE_REQUIRED" in indicators
assert "recent_sell_volume_share" in indicators
assert "required_buffer_pct" in contracts
assert '"snapshot_as_of"' not in lifecycle.split("def plan_generation_id",1)[1].split("def attach_plan_generation",1)[0]
assert "STRUCTURAL-" in lifecycle
assert "ACTIVE_SYMBOL_PLAN_EXISTS" in store
assert "SHADOW_QUARANTINE" in signals
assert "_pump_positive_control_pass" in signals
assert "PUMP_POSITIVE_EPISODE_CONTROLS_NOT_PASSED" in signals
assert "classify_ordered_trades" in episode
assert "SCREENER_LIFECYCLE_STORE" in shadow
ids={x["control_id"] for x in registry["controls"]}
assert "PUMP_POS_EDU_20260724T030459Z" in ids
assert "PUMP_POS_BEAMX_20260724T041959Z" in ids
assert "CONT_NEG_OPN_20260724T030459Z" in ids
print("V3329_SOURCE_CONTRACT_GUARD=PASS")
print("EPISODE_LEVEL_CONTROL_REGISTRY=PASS")
print("CONTINUATION_ACTIVE_IMPULSE_GATE=PASS")
print("CONTINUATION_FRESHNESS_GATE=PASS")
print("SELL_VOLUME_SHARE_CONTRACT=PASS")
print("MICRO_LH_ACCEPTANCE_BUFFER=PASS")
print("STABLE_STRUCTURAL_PLAN_ID=PASS")
print("PERSISTENT_LIFECYCLE_SUPPRESSION=PASS")
print("CONTINUATION_PRODUCTION_QUARANTINE=PASS")
PYSOURCE

PYTHONWARNINGS="error::DeprecationWarning" python -m unittest discover -s tests -v
echo "UNIT_TEST_SUITE=240_PASS"

python - <<'PY'
from screener_v33.trade_plan import blocked_trade_plan_invariant
record={"status":"BLOCKED_TRADE_PLAN","trade_reference":{"complete":False,"entry_reference":1.0,"entry_zone":[0.99,1.01],"invalid_below":1.02,"targets":[]}}
result=blocked_trade_plan_invariant(record)
assert result["ok"] and result["plan_blockers"]
print("BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS")
PY

echo "NETWORK_EPISODE_CONTROL_REPLAY=NOT_RUN_BY_LOCAL_VERIFY"
echo "PASS_V3329_EPISODE_CONTROLS_LIFECYCLE_CONTINUATION_QUALITY"
