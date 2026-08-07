#!/usr/bin/env bash
set -euo pipefail

OUT="${1:-output_mira_pre_pump_acceptance}"
rm -rf "$OUT"

python coin_screener_v3_3.py \
  --symbol MIRAUSDT \
  --as-of 2026-07-21T22:47:40Z \
  --pump-only \
  --output-dir "$OUT" \
  --log-level INFO

python - "$OUT" <<'PY'
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
path = out / "hasil_pump_watch_v3_3.json"
if not path.exists():
    print("FAIL_MIRA_PRE_PUMP_NOT_DETECTED")
    raise SystemExit(1)

rows = json.loads(path.read_text(encoding="utf-8"))
row = next((item for item in rows if item.get("symbol") == "MIRAUSDT"), None)
if row is None:
    print("FAIL_MIRA_PRE_PUMP_NOT_DETECTED")
    raise SystemExit(1)

checks = {
    "lane": row.get("watch_lane") == "FAST_RELOAD",
    "status": row.get("status") in {"WAIT_TRIGGER", "READY_CANDIDATE"},
    "sendable": row.get("sendable") is True,
    "entry_zone": isinstance(row.get("entry_zone"), list) and len(row["entry_zone"]) == 2,
    "invalid_below": row.get("invalid_below") is not None,
    "targets": isinstance(row.get("targets"), list) and len(row["targets"]) >= 1,
    "anti_chase": "SEVERE_CHASE" not in row.get("risk_flags", []),
}
failed = [name for name, passed in checks.items() if not passed]
print(json.dumps({
    "symbol": row.get("symbol"),
    "watch_lane": row.get("watch_lane"),
    "status": row.get("status"),
    "sendable": row.get("sendable"),
    "entry_zone": row.get("entry_zone"),
    "invalid_below": row.get("invalid_below"),
    "targets": row.get("targets"),
    "warning_flags": row.get("warning_flags", []),
    "failed_checks": failed,
}, indent=2))
if failed:
    print("FAIL_MIRA_PRE_PUMP_ACCEPTANCE")
    raise SystemExit(1)
print("PASS_MIRA_PRE_PUMP_DETECTED")
PY
