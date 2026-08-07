#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
cd "$ROOT"
OUT="acceptance_v3325_MISSED_MOVERS"
rm -rf "$OUT"
mkdir -p "$OUT"
python scripts/replay_missed_movers_v3325.py \
  --output "$OUT/missed_movers_v3325.json"
python scripts/validate_missed_movers_v3325.py \
  "$OUT/missed_movers_v3325.json"
