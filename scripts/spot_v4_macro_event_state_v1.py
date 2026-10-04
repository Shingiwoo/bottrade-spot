#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from datetime import UTC, datetime
from pathlib import Path
from screener_v33.spot_v4.macro_event_state_v1 import MacroEventStateError, MacroEventValidationError, build_event_state, build_reconciliation_event_state, publish_event_state

def main() -> int:
    p=argparse.ArgumentParser(description="Build/publish Weekly Macro M2 event state")
    p.add_argument("--state-root",type=Path,required=True)
    p.add_argument("--baseline",type=Path)
    p.add_argument("--event-id")
    p.add_argument("--reconciliation-event",type=Path)
    p.add_argument("--official-actual",type=Path)
    p.add_argument("--observed-at")
    a=p.parse_args()
    baseline_path=a.baseline or (a.state_root/"latest_baseline.json")
    try:
        baseline=json.loads(baseline_path.read_text(encoding="utf-8"))
        actual=json.loads(a.official_actual.read_text(encoding="utf-8")) if a.official_actual else None
        observed=a.observed_at or datetime.now(UTC).isoformat()
        if a.reconciliation_event:
            if actual is None:
                raise ValueError("RECONCILIATION_EVENT_REQUIRES_OFFICIAL_ACTUAL")
            event=json.loads(a.reconciliation_event.read_text(encoding="utf-8"))
            state=build_reconciliation_event_state(
                baseline,event=event,observed_at=observed,official_actual=actual,
            )
        else:
            if not a.event_id:
                raise ValueError("EVENT_ID_REQUIRED_UNLESS_RECONCILIATION_EVENT")
            state=build_event_state(baseline,event_id=a.event_id,observed_at=observed,official_actual=actual)
        result=publish_event_state(state,state_root=a.state_root)
    except (OSError,json.JSONDecodeError,MacroEventValidationError,MacroEventStateError) as exc:
        errors=list(exc.errors) if isinstance(exc,MacroEventValidationError) else [str(exc)]
        print(json.dumps({"status":"FAIL_CLOSED_FOR_MACRO_EVENT_STATE","errors":errors,"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},sort_keys=True))
        return 2
    print(json.dumps({**result,"lifecycle":state["lifecycle"],"actual_status":state["actual_status"],"surprise_class":state["surprise_class"],"btc_surprise_class":state["btc_surprise_class"]},sort_keys=True))
    return 0
if __name__=="__main__": raise SystemExit(main())
