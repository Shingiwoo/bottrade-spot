#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from pathlib import Path
from screener_v33.spot_v4.macro_reaction_snapshot_v1 import (
    MacroReactionStateError, MacroReactionValidationError,
    build_reaction_snapshot, extract_btc_evidence_from_sop_packet,
    publish_reaction_snapshot,
)

def _load(path: Path) -> dict:
    value=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value,dict): raise ValueError(f"MAPPING_REQUIRED:{path}")
    return value

def main() -> int:
    p=argparse.ArgumentParser(description="Build/publish Weekly Macro M3 causal reaction snapshot")
    p.add_argument("--state-root",type=Path,required=True)
    p.add_argument("--event-state",type=Path,required=True)
    p.add_argument("--sop-packet",type=Path,required=True)
    p.add_argument("--cross-market",type=Path,required=True)
    p.add_argument("--checkpoint",required=True)
    p.add_argument("--observed-at",required=True)
    p.add_argument("--technical-acceptance",default="UNRESOLVED")
    p.add_argument("--t0-btc-price",type=float)
    p.add_argument("--reference-btc-price",type=float)
    a=p.parse_args()
    try:
        event=_load(a.event_state)
        packet=_load(a.sop_packet)
        cross=_load(a.cross_market)
        btc=extract_btc_evidence_from_sop_packet(packet)
        snap=build_reaction_snapshot(
            event,checkpoint=a.checkpoint,observed_at=a.observed_at,
            btc_evidence=btc,cross_market_evidence=cross,
            technical_acceptance=a.technical_acceptance,
            t0_btc_price=a.t0_btc_price,reference_btc_price=a.reference_btc_price,
        )
        result=publish_reaction_snapshot(snap,state_root=a.state_root)
    except (OSError,json.JSONDecodeError,ValueError,MacroReactionValidationError,MacroReactionStateError) as exc:
        errors=list(exc.errors) if isinstance(exc,MacroReactionValidationError) else [str(exc)]
        print(json.dumps({"status":"FAIL_CLOSED_FOR_MACRO_REACTION_SNAPSHOT","errors":errors,"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},sort_keys=True))
        return 2
    print(json.dumps({**result,"checkpoint":snap["checkpoint"],"source_cutoff_utc":snap["source_cutoff_utc"]},sort_keys=True))
    return 0

if __name__=="__main__": raise SystemExit(main())
