#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
cd "$ROOT"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="acceptance_v3326_MISSED_MOVERS/run_${STAMP}"
mkdir -p "$OUT"
ARTIFACT="$OUT/missed_movers_adaptive_v3326.json"
echo "MISSED_MOVERS_OUTPUT_DIR=$OUT"
python scripts/replay_missed_movers_v3326.py --output "$ARTIFACT"
python scripts/validate_missed_movers_v3326.py "$ARTIFACT"
