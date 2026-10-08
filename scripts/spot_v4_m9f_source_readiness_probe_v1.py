#!/usr/bin/env python3
"""Read-only M9F evidence preflight. Does not call any market API or mutate VPS.

Example:
PYTHONPATH=. python scripts/spot_v4_m9f_source_readiness_probe_v1.py \
  --event-state /path/to/immutable_M2.json \
  --btc-packet /path/to/BTCUSDT.json \
  --btc-capture /path/to/sidecar.json \
  --cross-market /path/to/cross_market_intraday.json \
  --checkpoint T+5M --as-of 2026-10-09T14:05:10+00:00
"""
from __future__ import annotations
import argparse
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from screener_v33.spot_v4.macro_reaction_evidence_v1 import assemble_m9f_evidence


def _read(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"EXPECTED_JSON_OBJECT:{path}")
    return value


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--event-state", type=Path)
    ap.add_argument("--event-id", default="UNSET")
    ap.add_argument("--btc-packet", type=Path)
    ap.add_argument("--btc-capture", type=Path)
    ap.add_argument("--cross-market", type=Path)
    ap.add_argument("--checkpoint", required=True, choices=("T0", "T+5M", "T+15M", "T+1H", "T+4H"))
    ap.add_argument("--as-of", required=True, help="Explicit ISO8601 timestamp with UTC offset")
    args=ap.parse_args()
    event = _read(args.event_state) or {
        "schema":"SPOT_V4_MACRO_EVENT_STATE_V1",
        "event_id":args.event_id,
        "lifecycle":"WAIT_OFFICIAL",
        "actual_status":"WAIT_OFFICIAL",
    }
    audit = assemble_m9f_evidence(
        event, checkpoint=args.checkpoint,
        as_of=datetime.fromisoformat(args.as_of.replace("Z","+00:00")),
        btc_packet=_read(args.btc_packet),
        btc_capture_manifest=_read(args.btc_capture),
        cross_observations=_read(args.cross_market),
    )
    # Do not dump large financial packets or private source credentials.
    print(json.dumps({
        k:audit.get(k) for k in (
            "schema","event_id","checkpoint","as_of_utc","status","blockers",
            "network_call_count","file_mutation","m3_snapshot_published",
            "decision_authority","ready_effect","execution_effect",
        )
    },ensure_ascii=False,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())