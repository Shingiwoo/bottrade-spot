#!/usr/bin/env python3
from __future__ import annotations

"""Phase-B H7 temporal-validation runner.

Freezes the current Forward A2 source bytes, removes rows whose decision time
overlaps the historical H6 decision range, preserves exact source-line bytes
for the non-overlap subset, then runs canonical H7 temporal validation.

Research-only. No calibration / A3.2 auto-start.
"""

import argparse
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any

MODEL="SPOT_V4_PHASE_B_H7_RUNNER_V1"
SCHEMA_VERSION="1.0.0"
PHASE="PHASE_B_TOTAL40"


def load_module(path:Path,name:str):
    spec=importlib.util.spec_from_file_location(name,path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"H7_IMPORT_FAIL:{path}")
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m


def sha_bytes(raw:bytes)->str:
    return hashlib.sha256(raw).hexdigest()


def sha_file(path:Path)->str:
    return sha_bytes(path.read_bytes())


def parse_dt(value:Any)->datetime:
    dt=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if dt.tzinfo is None:
        dt=dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def atomic_json(path:Path,payload:dict[str,Any])->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    os.replace(tmp,path)


def freeze_forward_nonoverlap(
    *,
    source_path:Path,
    historical_last:datetime,
    output_root:Path,
)->dict[str,Any]:
    raw=source_path.read_bytes()
    lines=raw.splitlines(keepends=True)
    source_rows=[]
    selected_lines=[]
    overlap_rows=[]
    for line in lines:
        if not line.strip():
            continue
        row=json.loads(line.decode("utf-8"))
        decision=parse_dt((row.get("decision") or {}).get("ready_at"))
        source_rows.append((decision,row))
        if decision>historical_last:
            selected_lines.append(line)
        else:
            overlap_rows.append((decision,row))

    if not source_rows:
        raise RuntimeError("H7_PHASE_B_FORWARD_SOURCE_EMPTY")
    if not selected_lines:
        raise RuntimeError("H7_PHASE_B_FORWARD_NONOVERLAP_EMPTY")

    output_root.mkdir(parents=True,exist_ok=True)
    full_snapshot=output_root/"forward_a2_source_snapshot.jsonl"
    full_snapshot.write_bytes(raw)

    selected_raw=b"".join(selected_lines)
    selected_path=output_root/"forward_a2_nonoverlap_snapshot.jsonl"
    selected_path.write_bytes(selected_raw)

    selected_rows=[json.loads(x.decode("utf-8")) for x in selected_lines]
    selected_decisions=[parse_dt((r.get("decision") or {}).get("ready_at")) for r in selected_rows]
    first_selected=min(selected_decisions)
    last_selected=max(selected_decisions)
    if first_selected<=historical_last:
        raise RuntimeError("H7_PHASE_B_FORWARD_TRIM_BOUNDARY_FAIL")

    receipt={
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "phase":PHASE,
        "source_path":str(source_path),
        "source_snapshot_path":str(full_snapshot),
        "source_sha256":sha_bytes(raw),
        "source_row_count":len(source_rows),
        "historical_last_decision_at":historical_last.isoformat().replace("+00:00","Z"),
        "overlap_or_equal_row_count":len(overlap_rows),
        "nonoverlap_row_count":len(selected_rows),
        "nonoverlap_first_decision_at":first_selected.isoformat().replace("+00:00","Z"),
        "nonoverlap_last_decision_at":last_selected.isoformat().replace("+00:00","Z"),
        "nonoverlap_snapshot_path":str(selected_path),
        "nonoverlap_sha256":sha_bytes(selected_raw),
        "byte_preserving_source_lines":True,
        "overlap_policy":"EXCLUDE_FORWARD_ROWS_WITH_DECISION_AT_LE_HISTORICAL_LAST",
    }
    atomic_json(output_root/"forward_trim_receipt.json",receipt)
    return receipt


def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--repo-root",type=Path,required=True)
    p.add_argument("--h6-dataset",type=Path,required=True)
    p.add_argument("--h6-manifest",type=Path,required=True)
    p.add_argument("--forward-dataset",type=Path,required=True)
    p.add_argument("--output-root",type=Path,required=True)
    args=p.parse_args()

    h7=load_module(args.repo_root/"research"/"spot_v4_h7_temporal_validation_v1.py","phaseb_h7_core")
    h6_contract=h7._load_h6_contract(
        phase=PHASE,
        h6_dataset_path=args.h6_dataset,
        h6_manifest_path=args.h6_manifest,
    )

    historical=[json.loads(x) for x in args.h6_dataset.read_text().splitlines() if x.strip()]
    if len(historical)!=2140:
        raise RuntimeError(f"H7_PHASE_B_H6_ROW_COUNT:{len(historical)}")
    historical_last=max(h7._decision_at(r) for r in historical)

    receipt=freeze_forward_nonoverlap(
        source_path=args.forward_dataset,
        historical_last=historical_last,
        output_root=args.output_root,
    )

    core_output=args.output_root/"core"
    result=h7.build(
        h6_dataset_path=args.h6_dataset,
        forward_dataset_path=Path(receipt["nonoverlap_snapshot_path"]),
        output_root=core_output,
        phase=PHASE,
        h6_manifest_path=args.h6_manifest,
    )

    integrity=result["integrity"]
    if (
        result.get("status")!="PASS_H7_TEMPORAL_VALIDATION"
        or result.get("phase")!=PHASE
        or integrity.get("random_split_used") is not False
        or integrity.get("chronological_non_overlapping") is not True
        or integrity.get("historical_rows_assigned_exactly_once") is not True
        or int(integrity.get("duplicate_exact_generation_rows") or 0)!=0
        or int(integrity.get("historical_forward_decision_overlap_rows") or 0)!=0
        or int(integrity.get("horizon_leakage_violations") or 0)!=0
        or int(integrity.get("maturity_rule_violations") or 0)!=0
        or result.get("calibration_performed") is not False
        or result.get("a3_2_started") is not False
    ):
        raise RuntimeError("H7_PHASE_B_CORE_VALIDATION_FAIL")

    summary={
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "status":"PASS_H7_PHASE_B_TEMPORAL_VALIDATION",
        "phase":PHASE,
        "h6_manifest_sha256":h6_contract["h6_manifest_sha256"],
        "h6_dataset_sha256":sha_file(args.h6_dataset),
        "forward_source_sha256":receipt["source_sha256"],
        "forward_source_rows":receipt["source_row_count"],
        "forward_overlap_rows_excluded":receipt["overlap_or_equal_row_count"],
        "forward_nonoverlap_rows":receipt["nonoverlap_row_count"],
        "forward_nonoverlap_sha256":receipt["nonoverlap_sha256"],
        "forward_nonoverlap_first_decision_at":receipt["nonoverlap_first_decision_at"],
        "forward_nonoverlap_last_decision_at":receipt["nonoverlap_last_decision_at"],
        "partition_counts":result["partition_counts"],
        "integrity":integrity,
        "combo_support":result["combo_support"],
        "natural_forward_validation":result["natural_forward_validation"],
        "core_summary_path":str(core_output/"summary.json"),
        "core_summary_sha256":sha_file(core_output/"summary.json"),
        "core_manifest_path":str(core_output/"manifest.json"),
        "core_manifest_sha256":sha_file(core_output/"manifest.json"),
        "assignment_path":str(core_output/"assignment.jsonl"),
        "assignment_sha256":sha_file(core_output/"assignment.jsonl"),
        "a3_2_gate":result["a3_2_gate"],
        "a3_2_started":False,
        "calibration_performed":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
        "ready_mutation":False,
        "paper_mutation":False,
        "telegram_mutation":False,
        "be_mutation":False,
        "live_order_change":False,
    }
    atomic_json(args.output_root/"runner_summary.json",summary)
    print(json.dumps(summary,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
