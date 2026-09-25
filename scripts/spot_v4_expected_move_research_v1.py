#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT=Path(__file__).resolve().parents[1]
MODEL_PATH=ROOT/"screener_v33"/"spot_v4"/"expected_move_research_v1.py"
DEFAULT_F1=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_feature_snapshot_v1/frozen/full_cohort_v1_20260925/feature_snapshots.jsonl")
DEFAULT_STATE=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_expected_move_research_v1")

def _load(path:Path,name:str):
    spec=importlib.util.spec_from_file_location(name,path)
    if spec is None or spec.loader is None: raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m); return m
MODEL=_load(MODEL_PATH,"spot_v4_expected_move_research_v1_model")

def _iso(dt:datetime)->str: return dt.astimezone(UTC).isoformat().replace("+00:00","Z")

def _rows(path:Path):
    out=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        value=json.loads(line)
        if isinstance(value,Mapping): out.append(dict(value))
    return out

def main()->int:
    p=argparse.ArgumentParser(description="Build F2 A3.1 Expected Move PRECALIBRATION from frozen F1 snapshots.")
    p.add_argument("--f1-dataset",type=Path,default=DEFAULT_F1)
    p.add_argument("--state-root",type=Path,default=DEFAULT_STATE)
    p.add_argument("--source-git-sha",default=None)
    args=p.parse_args()

    source_bytes=args.f1_dataset.read_bytes()
    source_sha=hashlib.sha256(source_bytes).hexdigest()
    source=_rows(args.f1_dataset)
    seen=set(); output=[]; errors={}
    for snapshot in source:
        sid=str((snapshot.get("identity") or {}).get("signal_id") or "")
        if not sid or sid in seen:
            errors.setdefault(sid or "MISSING_SIGNAL_ID",[]).append("DUPLICATE_OR_MISSING_SIGNAL_ID")
            continue
        seen.add(sid)
        try:
            row=MODEL.build_expected_move(snapshot)
            MODEL.validate_expected_move(row)
            output.append(row)
        except Exception as exc:
            errors.setdefault(sid,[]).append(f"{type(exc).__name__}:{exc}")

    output.sort(key=lambda r:(str(r["provenance"].get("decision_at") or ""),str(r["identity"].get("signal_id") or "")))
    args.state_root.mkdir(parents=True,exist_ok=True)
    dataset=args.state_root/"expected_move.jsonl"
    dataset.write_text("".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in output),encoding="utf-8")
    data_sha=hashlib.sha256(dataset.read_bytes()).hexdigest()

    quality=Counter(r["evidence_quality"] for r in output)
    continuation=Counter(r["continuation_capacity"]["state"] for r in output)
    lanes=Counter(r["lane"] for r in output)
    mags=Counter()
    collapsed=0
    for r in output:
        mags.update(r["magnitude_candidates"])
        if r["base_case_pct"]==r["primary_case_pct"] or r["primary_case_pct"]==r["stretch_case_pct"]:
            collapsed+=1

    summary={
      "model":MODEL.MODEL,"schema_version":MODEL.SCHEMA_VERSION,"mode":MODEL.MODE,
      "generated_at":_iso(datetime.now(UTC)),"source_git_sha":args.source_git_sha,
      "source_f1_dataset":str(args.f1_dataset),"source_f1_dataset_sha256":source_sha,
      "source_row_count":len(source),"output_row_count":len(output),
      "unique_signal_count":len({r["identity"]["signal_id"] for r in output}),
      "dataset_sha256":data_sha,"lane_counts":dict(lanes),
      "evidence_quality_counts":dict(quality),"continuation_state_counts":dict(continuation),
      "magnitude_candidate_occurrences":dict(mags),"collapsed_case_rows":collapsed,
      "errors":errors,"future_data_read":False,"outcome_source_read":False,
      "paper_lifecycle_read":False,"current_market_read":False,"decision_authority":"NONE",
      "ready_mutation":False,"paper_mutation":False,"telegram_mutation":False,
      "be_mutation":False,"live_order_change":False,
    }
    (args.state_root/"latest_summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2,sort_keys=True))
    return 0 if output and not errors and len(output)==len(source) else 2

if __name__=="__main__":
    raise SystemExit(main())
