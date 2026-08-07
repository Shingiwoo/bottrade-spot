#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

OUT="acceptance_v3324_ZKC_ZAMA"
rm -rf "$OUT"
mkdir -p "$OUT"

ARGS=(--output "$OUT/discovery_sweep_v3324.json")
if [[ -n "${ADMISSION_EVIDENCE_V3324:-}" ]]; then
  ARGS+=(--admission-evidence "$ADMISSION_EVIDENCE_V3324")
fi

python scripts/replay_discovery_sweep_v3324.py "${ARGS[@]}"
python scripts/validate_zkc_zama_v3324.py "$OUT/discovery_sweep_v3324.json"
