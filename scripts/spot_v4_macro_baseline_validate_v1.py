#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from pathlib import Path
from screener_v33.spot_v4.macro_baseline_v1 import MacroBaselineValidationError, prepare_baseline

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("input",type=Path); p.add_argument("--prepared-output",type=Path)
    a=p.parse_args()
    try:
        row=prepare_baseline(json.loads(a.input.read_text(encoding="utf-8")))
    except (OSError,json.JSONDecodeError,MacroBaselineValidationError) as exc:
        errors=list(exc.errors) if isinstance(exc,MacroBaselineValidationError) else [str(exc)]
        print(json.dumps({"status":"FAIL_CLOSED_FOR_MACRO_PUBLISH","errors":errors},sort_keys=True)); return 2
    if a.prepared_output:
        a.prepared_output.parent.mkdir(parents=True,exist_ok=True)
        a.prepared_output.write_text(json.dumps(row,indent=2,sort_keys=True,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":"PASS_MACRO_BASELINE_VALIDATION","baseline_id":row["baseline_id"],"week_id":row["week_id"],"content_hash":row["content_hash"]},sort_keys=True))
    return 0
if __name__=="__main__": raise SystemExit(main())
