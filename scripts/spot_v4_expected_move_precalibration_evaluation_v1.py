#!/usr/bin/env python3
from __future__ import annotations

"""Post-freeze F2 precalibration evaluation.

This script may read A2 outcomes only after the F2 prediction dataset exists.
It never modifies or regenerates F2 predictions.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

DEFAULT_F2=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_expected_move_research_v1/expected_move.jsonl")
DEFAULT_A2=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1/dataset.jsonl")
DEFAULT_OUT=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_expected_move_research_v1/precalibration_evaluation.json")
HORIZON={"FAST":"6h","MEDIUM":"48h","SWING":"7d"}

def rows(path:Path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--f2-dataset",type=Path,default=DEFAULT_F2)
    p.add_argument("--a2-dataset",type=Path,default=DEFAULT_A2)
    p.add_argument("--output",type=Path,default=DEFAULT_OUT)
    args=p.parse_args()
    f2=rows(args.f2_dataset); a2=rows(args.a2_dataset)
    a2map={r["identity"]["signal_id"]:r for r in a2}
    per=defaultdict(lambda:{"f2_rows":0,"a2_overlap":0,"mature_complete":0,"base_hit":0,"primary_hit":0,"stretch_hit":0})
    missing=Counter()
    for pred in f2:
        lane=pred["lane"]; d=per[lane]; d["f2_rows"]+=1
        sid=pred["identity"]["signal_id"]; outcome=a2map.get(sid)
        if outcome is None:
            missing[lane]+=1; continue
        d["a2_overlap"]+=1
        h=outcome["horizons"][HORIZON[lane]]
        if h.get("state")!="MATURE_COMPLETE": continue
        d["mature_complete"]+=1
        mfe=h.get("mfe_pct")
        if mfe is None: continue
        for case in ("base","primary","stretch"):
            if float(mfe)>=float(pred[f"{case}_case_pct"]):
                d[f"{case}_hit"]+=1
    for lane,d in per.items():
        n=d["mature_complete"]
        for case in ("base","primary","stretch"):
            d[f"{case}_hit_rate_pct"]=round(d[f"{case}_hit"]/n*100,6) if n else None
    result={
      "model":"SPOT_V4_EXPECTED_MOVE_PRECALIBRATION_EVALUATION_V1",
      "generated_at":datetime.now(UTC).isoformat().replace("+00:00","Z"),
      "prediction_dataset_sha256":hashlib.sha256(args.f2_dataset.read_bytes()).hexdigest(),
      "a2_dataset_sha256":hashlib.sha256(args.a2_dataset.read_bytes()).hexdigest(),
      "f2_row_count":len(f2),"a2_row_count":len(a2),
      "lane_horizon_endpoint":HORIZON,
      "per_lane":dict(per),"missing_a2_overlap":dict(missing),
      "prediction_regenerated_from_outcomes":False,
      "outcome_read_after_prediction_freeze":True,
      "calibration_change_allowed":False,
      "decision_authority":"NONE",
      "note":"Descriptive baseline only. Do not tune F2 on this same cohort; H7 temporal validation is required.",
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
