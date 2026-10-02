#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

REPO_ROOT=Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0,str(REPO_ROOT))

from screener_v33.spot_v4.p4_fast_pullback_repair_shadow_v1 import build_snapshot

APP_ROOT=Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R5=APP_ROOT/"research/spot_v4_r5_rebuild_forward_promotion_cohort_v1/cohort_dataset.jsonl"
DEFAULT_READY=APP_ROOT/"research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_OUT=APP_ROOT/"research/spot_v4_p4_fast_pullback_repair_shadow_v1"


def load_json(path:Path)->dict[str,Any]:
    value=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value,Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def load_jsonl(path:Path)->list[dict[str,Any]]:
    out=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        value=json.loads(line)
        if isinstance(value,Mapping):
            out.append(dict(value))
    return out


def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--r5",type=Path,default=DEFAULT_R5)
    p.add_argument("--ready",type=Path,default=DEFAULT_READY)
    p.add_argument("--output-root",type=Path,default=DEFAULT_OUT)
    p.add_argument("--holdout-watermark",required=True)
    args=p.parse_args()
    watermark=datetime.fromisoformat(args.holdout_watermark.replace("Z","+00:00"))
    result=build_snapshot(
        r5_dataset=load_jsonl(args.r5),
        ready_feed=load_json(args.ready),
        holdout_watermark=watermark,
    )
    args.output_root.mkdir(parents=True,exist_ok=True)
    (args.output_root/"rows.jsonl").write_text(
        "".join(json.dumps(x,sort_keys=True)+"\n" for x in result["rows"]),
        encoding="utf-8",
    )
    (args.output_root/"latest_summary.json").write_text(
        json.dumps(result["summary"],indent=2,sort_keys=True)+"\n",
        encoding="utf-8",
    )
    print(json.dumps(result["summary"],indent=2,sort_keys=True))
    return 0 if result["summary"]["integrity_failure_count"]==0 else 2


if __name__=="__main__":
    raise SystemExit(main())
