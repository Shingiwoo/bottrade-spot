#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from screener_v33.spot_v4.macro_accuracy_audit_v1 import build_accuracy_audit,publish_accuracy_audit

def load(p:Path):
    v=json.loads(p.read_text())
    if not isinstance(v,dict): raise SystemExit(f"MAPPING_REQUIRED:{p}")
    return v

def main()->int:
    a=argparse.ArgumentParser(description="Build immutable Weekly Macro M8 separated post-week accuracy audit")
    a.add_argument("--baseline",type=Path,required=True)
    a.add_argument("--realized",type=Path,required=True)
    a.add_argument("--event-state",type=Path,action="append",default=[])
    a.add_argument("--revision",type=Path,action="append",default=[])
    a.add_argument("--state-root",type=Path)
    a.add_argument("--generated-at")
    a.add_argument("--publish",action="store_true")
    x=a.parse_args()
    audit=build_accuracy_audit(
      baseline=load(x.baseline),realized=load(x.realized),
      event_states=[load(p) for p in x.event_state],
      revisions=[load(p) for p in x.revision],generated_at=x.generated_at)
    if x.publish:
      if x.state_root is None: raise SystemExit("--state-root required with --publish")
      print(json.dumps(publish_accuracy_audit(audit,state_root=x.state_root).as_dict(),sort_keys=True))
    else:
      print(json.dumps(audit,indent=2,sort_keys=True))
    return 0
if __name__=="__main__": raise SystemExit(main())
