#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

OUT="acceptance_v3323_ZKC_ZAMA"
rm -rf "$OUT"
mkdir -p "$OUT"

python scripts/replay_discovery_sweep_v3323.py \
  --output "$OUT/discovery_sweep_v3323.json"

python scripts/validate_zkc_zama_v3323.py \
  "$OUT/discovery_sweep_v3323.json"
