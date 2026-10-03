#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, os
from pathlib import Path
from screener_v33.spot_v4.macro_baseline_v1 import DEFAULT_STATE_ROOT, MacroBaselinePublishError, MacroBaselineValidationError, publish_baseline

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("input",type=Path)
    p.add_argument("--state-root",type=Path,default=Path(os.environ.get("SPOT_V4_WEEKLY_MACRO_STATE_ROOT",str(DEFAULT_STATE_ROOT))))
    a=p.parse_args()
    try:
        result=publish_baseline(json.loads(a.input.read_text(encoding="utf-8")),state_root=a.state_root)
    except (OSError,json.JSONDecodeError,MacroBaselineValidationError,MacroBaselinePublishError) as exc:
        errors=list(exc.errors) if isinstance(exc,MacroBaselineValidationError) else [str(exc)]
        print(json.dumps({"status":"FAIL_CLOSED_FOR_MACRO_PUBLISH","errors":errors,"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},sort_keys=True)); return 2
    print(json.dumps(result.as_dict(),sort_keys=True)); return 0
if __name__=="__main__": raise SystemExit(main())
