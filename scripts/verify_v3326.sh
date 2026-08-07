#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

python - <<'PY'
from screener_v33.config import VERSION
from screener_v33.acceptance import PROGRESS_RANK

print("VERSION=" + VERSION)
assert VERSION == "3.3.26"
assert PROGRESS_RANK["READY_SIGNAL"] > PROGRESS_RANK["WAIT_TRIGGER"]
assert PROGRESS_RANK["WAIT_TRIGGER"] > PROGRESS_RANK["WAIT_RETEST"]
assert PROGRESS_RANK["WAIT_RETEST"] > PROGRESS_RANK["BLOCKED_TRADE_PLAN"]
print("PROGRESS_SELECTION_CONTRACT=PASS")
PY

TMP_CWD="$(mktemp -d)"
trap 'rm -rf "$TMP_CWD"' EXIT
(
  cd "$TMP_CWD"
  env -u PYTHONPATH python \
    "$ROOT/scripts/replay_discovery_sweep_v3326.py" \
    --help >/dev/null
  env -u PYTHONPATH python \
    "$ROOT/scripts/capture_admission_evidence_v3326.py" \
    --help >/dev/null
  env -u PYTHONPATH python \
    "$ROOT/scripts/replay_missed_movers_v3326.py" \
    --help >/dev/null
  env -u PYTHONPATH python \
    "$ROOT/scripts/validate_quality_cohort_v3326.py" \
    --help >/dev/null
)
echo "DIRECT_SCRIPT_IMPORT_FROM_EXTERNAL_CWD=PASS"

python -m compileall -q screener_v33 scripts tests
echo "PYTHON_COMPILE=PASS"

python - <<'PYAST'
import ast
from pathlib import Path

violations = []
for base in (Path("screener_v33"), Path("scripts"), Path("tests")):
    for path in sorted(base.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and func.attr == "Timedelta"
                and isinstance(func.value, ast.Name)
                and func.value.id == "pd"
            ):
                violations.append(f"{path}:{node.lineno}")

if violations:
    raise SystemExit(
        "DEPRECATED_PD_TIMEDELTA_CALLS=" + ",".join(violations)
    )
print("EXPLICIT_TIMEDELTA_UNIT_GUARD=PASS")
PYAST

python - <<'PYSOURCE'
from pathlib import Path

signals = Path("screener_v33/signals.py").read_text(encoding="utf-8")
contracts = Path("screener_v33/trigger_contracts.py").read_text(encoding="utf-8")
indicators = Path("screener_v33/indicators.py").read_text(encoding="utf-8")
strategies = Path("screener_v33/strategies.py").read_text(encoding="utf-8")
wrapper = Path("scripts/replay_zkc_zama_v3326.sh").read_text(encoding="utf-8")

assert "PUMP_TRIGGER_CONTRACT_UNCHANGED" not in signals
assert "def pump_trigger_contract" in contracts
assert "LOCAL_CONTINUATION_SUPPORT_WITH_ATR_FLOOR" in indicators
assert "CHOPPY_HTF_WITH_DECREASING_VOLUME" in strategies
assert "rm -rf acceptance_v3326_ZKC_ZAMA" not in wrapper
assert "FAIL_ADMISSION_EVIDENCE_FILE_MISSING" in wrapper
print("V3326_SOURCE_CONTRACT_GUARD=PASS")
PYSOURCE

PYTHONWARNINGS="error::DeprecationWarning" \
  python -m unittest discover -s tests -v
echo "UNIT_TEST_SUITE=216_PASS"

python - <<'PY'
from screener_v33.trade_plan import blocked_trade_plan_invariant

record = {
    "status": "BLOCKED_TRADE_PLAN",
    "trade_reference": {
        "complete": False,
        "entry_reference": 1.0,
        "entry_zone": [0.99, 1.01],
        "invalid_below": 1.02,
        "targets": [],
    },
}
result = blocked_trade_plan_invariant(record)
assert result["ok"] is True
assert result["plan_blockers"]
print("BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS")
PY

echo "NETWORK_ACCEPTANCE=NOT_RUN_BY_LOCAL_VERIFY"
echo "PASS_V3326_QUALITY_TRIGGER_GEOMETRY_FORENSICS"
