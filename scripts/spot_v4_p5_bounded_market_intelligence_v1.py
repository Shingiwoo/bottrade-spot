#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Mapping

REPO_ROOT=Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0,str(REPO_ROOT))

from screener_v33.spot_v4.p5_bounded_market_intelligence_v1 import build_snapshot

APP_ROOT=Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_FRESH=Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_OPP=APP_ROOT/"research/spot_v4_unified_opportunity_v1/latest.json"
DEFAULT_CTX=APP_ROOT/"research/spot_v4_unified_market_context_v1/latest.json"
DEFAULT_OUT=APP_ROOT/"research/spot_v4_p5_bounded_market_intelligence_v1"


def load_json(path:Path)->dict[str,Any]:
    value=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value,Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--fresh-rotation",type=Path,default=DEFAULT_FRESH)
    p.add_argument("--unified-opportunity",type=Path,default=DEFAULT_OPP)
    p.add_argument("--unified-market-context",type=Path,default=DEFAULT_CTX)
    p.add_argument("--output-root",type=Path,default=DEFAULT_OUT)
    args=p.parse_args()

    result=build_snapshot(
        fresh_rotation=load_json(args.fresh_rotation),
        unified_opportunity=load_json(args.unified_opportunity),
        unified_market_context=load_json(args.unified_market_context),
    )
    args.output_root.mkdir(parents=True,exist_ok=True)
    (args.output_root/"overlays.jsonl").write_text(
        "".join(json.dumps(x,sort_keys=True)+"\n" for x in result["overlays"]),
        encoding="utf-8",
    )
    (args.output_root/"latest_summary.json").write_text(
        json.dumps(result["summary"],indent=2,sort_keys=True)+"\n",
        encoding="utf-8",
    )
    print(json.dumps(result["summary"],indent=2,sort_keys=True))
    return 0 if result["summary"]["source_contract_failure_count"]==0 else 2


if __name__=="__main__":
    raise SystemExit(main())
