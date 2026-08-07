#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
cd "$ROOT"

MODE="diagnostic"
EVIDENCE="${ADMISSION_EVIDENCE_V3326:-}"
if [[ -n "$EVIDENCE" ]]; then
  MODE="exact"
  if [[ ! -f "$EVIDENCE" ]]; then
    echo "FAIL_ADMISSION_EVIDENCE_FILE_MISSING=$EVIDENCE" >&2
    exit 10
  fi
  python - "$EVIDENCE" <<'PY'
import json
import sys
from pathlib import Path
path = Path(sys.argv[1])
try:
    payload = json.loads(path.read_text(encoding="utf-8"))
except Exception as exc:
    print(f"FAIL_ADMISSION_EVIDENCE_PARSE={type(exc).__name__}:{exc}", file=sys.stderr)
    raise SystemExit(10)
if not isinstance(payload, dict) or not isinstance(payload.get("checkpoints"), list):
    print("FAIL_ADMISSION_EVIDENCE_SCHEMA=CHECKPOINTS_LIST_REQUIRED", file=sys.stderr)
    raise SystemExit(10)
PY
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_ROOT="acceptance_v3326_ZKC_ZAMA"
OUT="$OUT_ROOT/${MODE}_${STAMP}"
mkdir -p "$OUT"
ARTIFACT="$OUT/discovery_sweep_v3326.json"
ARGS=(--output "$ARTIFACT")
if [[ -n "$EVIDENCE" ]]; then
  ARGS+=(--admission-evidence "$EVIDENCE")
fi

echo "ZKC_ZAMA_MODE=$MODE"
echo "ZKC_ZAMA_OUTPUT_DIR=$OUT"
python scripts/replay_discovery_sweep_v3326.py "${ARGS[@]}"
python scripts/validate_zkc_zama_v3326.py "$ARTIFACT"
