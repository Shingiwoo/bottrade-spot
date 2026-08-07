#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

# Rebuild the two established real-market controls first.
bash scripts/replay_acceptance_cohort_v3328.sh
COHORT_RC=$?
python scripts/validate_positive_mode_controls_v3328.py --root "$ROOT"
CONTROL_RC=$?

echo "QUALITY_COHORT_RC=${COHORT_RC}"
echo "POSITIVE_MODE_CONTROL_RC=${CONTROL_RC}"
exit "$CONTROL_RC"
