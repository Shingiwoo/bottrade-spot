#!/usr/bin/env python3
"""Read-only M9F provider-approval audit; defaults to NO approved providers."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_m9f_provider_approval_v1 import assess_m9f_provider_approval


def _load(path: Path | None) -> dict:
    if path is None:
        return {}
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,dict):
        raise ValueError("EXPECTED_JSON_OBJECT")
    return data


def main() -> int:
    p=argparse.ArgumentParser(description="Read-only M9F source authorization audit")
    p.add_argument("--as-of",required=True,help="UTC-offset ISO8601")
    p.add_argument("--sources",type=Path)
    p.add_argument("--registry",type=Path)
    args=p.parse_args()
    report=assess_m9f_provider_approval(
        at=datetime.fromisoformat(args.as_of.replace("Z","+00:00")),
        cross_observations=_load(args.sources),
        provider_registry=_load(args.registry),
    )
    print(json.dumps({
        "schema":report["schema"],"status":report["status"],
        "approved_count":report["approved_count"],
        "reasons":report["reasons"],
        "m3_snapshot_published":False,
        "file_mutation":False,
        "network_call_count":0,
        "decision_authority":"NONE",
    },sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())