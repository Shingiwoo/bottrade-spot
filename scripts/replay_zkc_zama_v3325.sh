#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
cd "$ROOT"
OUT="acceptance_v3325_ZKC_ZAMA"
rm -rf "$OUT"
mkdir -p "$OUT"
ARGS=(--output "$OUT/discovery_sweep_v3325.json")
if [[ -n "${ADMISSION_EVIDENCE_V3325:-}" ]]; then
  ARGS+=(--admission-evidence "$ADMISSION_EVIDENCE_V3325")
fi
python scripts/replay_discovery_sweep_v3325.py "${ARGS[@]}"
python scripts/validate_zkc_zama_v3325.py "$OUT/discovery_sweep_v3325.json"
