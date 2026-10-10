#!/usr/bin/env python3
"""One-off M9F checkpoint dry-run from an operator-supplied JSON bundle.

Never calls market APIs, writes pointers, publishes snapshots or sends orders.
The final JSON intentionally excludes BTC prices / vendor quote values.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_m9f_checkpoint_dryrun_v1 import evaluate_m9f_checkpoint_dryrun


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True,type=Path,help="JSON object with event_state, checkpoint, as_of, btc_5m_source, cross_observations")
    args=parser.parse_args()
    payload=json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(payload,dict):
        raise ValueError("M9F_EXPECTED_JSON_OBJECT")
    as_of=datetime.fromisoformat(str(payload["as_of"]).replace("Z","+00:00"))
    result=evaluate_m9f_checkpoint_dryrun(
        payload.get("event_state") or {},
        checkpoint=payload["checkpoint"],
        as_of=as_of,
        btc_5m_source=payload.get("btc_5m_source"),
        cross_observations=payload.get("cross_observations"),
    )
    snap=result.get("dryrun_m3_snapshot") or {}
    print(json.dumps({
        "schema":result["schema"],"status":result["status"],
        "event_id":result["event_id"],
        "checkpoint":result["checkpoint"],
        "as_of_utc":result["as_of_utc"],
        "blockers":result["blockers"],
        "dryrun_m3_snapshot_id":snap.get("reaction_snapshot_id"),
        "dryrun_source_manifest_count":len(snap.get("source_manifest") or []),
        "m3_snapshot_published":False,
        "pointer_mutation":False,
        "network_call_count":0,
        "decision_authority":"NONE",
        "ready_effect":"NONE",
        "execution_effect":"NONE",
    },sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())