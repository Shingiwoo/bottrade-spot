#!/usr/bin/env python3
from __future__ import annotations

"""Phase-B H5 stratified physical-vs-logical no-lookahead runner.

Consumes the preregistered Phase-B target set, reconstructs the exact causal
checkpoint immediately before each target from frozen H4 monthly checkpoints,
runs H5 logical-vs-physical parity, verifies expected combo coverage, and
performs the Phase-B closeout. Research-only; no H6 auto-start.
"""

import argparse
from datetime import UTC, datetime, timedelta
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time
from typing import Any

MODEL="SPOT_V4_PHASE_B_H5_RUNNER_V1"
SCHEMA_VERSION="1.0.0"
PHASE="PHASE_B_TOTAL40"
EXPECTED_H4_MANIFEST_SHA256="3447e4c4994a6b24acdf845c575a0c15a57b488d398937fc129e5f7708503795"
EXPECTED_H3_DIGEST="46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684"


def load_module(path:Path,name:str):
    spec=importlib.util.spec_from_file_location(name,path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"H5_IMPORT_FAIL:{path}")
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m


def sha_file(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_json(path:Path,payload:dict[str,Any])->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    os.replace(tmp,path)


def mem_available()->int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])*1024
    return 0


def guard(data_root:Path,max_load1:float,min_free_gib:float,min_mem_gib:float)->dict[str,Any]:
    free=shutil.disk_usage(data_root).free
    load1=os.getloadavg()[0]
    mem=mem_available()
    reasons=[]
    if load1>max_load1: reasons.append("LOAD1_GUARD")
    if free<int(min_free_gib*1024**3): reasons.append("MIN_FREE_GUARD")
    if mem and mem<int(min_mem_gib*1024**3): reasons.append("MEMORY_GUARD")
    return {"load1":load1,"free_bytes":free,"mem_available_bytes":mem,"reasons":reasons}


def wait_guard(data_root:Path,*,max_load1:float,min_free_gib:float,min_mem_gib:float,
               wait_seconds:float,max_wait_cycles:int)->dict[str,Any]:
    last={}
    for _ in range(max_wait_cycles+1):
        last=guard(data_root,max_load1,min_free_gib,min_mem_gib)
        if not last["reasons"]:
            return last
        time.sleep(wait_seconds)
    raise RuntimeError(f"H5_RESOURCE_GUARD_TIMEOUT:{last}")


def previous_month(dt:datetime)->tuple[int,int]:
    if dt.month==1:
        return dt.year-1,12
    return dt.year,dt.month-1


def month_start_snapshot_ms(dt:datetime)->int:
    x=datetime(dt.year,dt.month,1,0,59,59,999000,tzinfo=UTC)
    return int(x.timestamp()*1000)


def prepare_checkpoint(
    *,
    h4,
    data_root:Path,
    h3_root:Path,
    h4_root:Path,
    output_root:Path,
    target_ms:int,
)->Path:
    dt=datetime.fromtimestamp(target_ms/1000,tz=UTC)
    py,pm=previous_month(dt)
    prior=h4_root/"shards"/f"{py:04d}-{pm:02d}"/"checkpoint.json"
    if not prior.is_file():
        raise FileNotFoundError(f"H5_PRIOR_MONTH_CHECKPOINT_MISSING:{prior}")

    start_ms=month_start_snapshot_ms(dt)
    if target_ms==start_ms:
        return prior

    end_ms=target_ms-3600_000
    prep=output_root/"prep"/str(target_ms)
    checkpoint=prep/"checkpoint.json"
    manifest=prep/"manifest.json"
    if checkpoint.is_file() and manifest.is_file():
        m=json.loads(manifest.read_text())
        if (
            m.get("status")=="PASS"
            and m.get("phase")==PHASE
            and m.get("future_cutoff_violations")==0
            and m.get("checkpoint_out_sha256")==sha_file(checkpoint)
        ):
            return checkpoint
        shutil.rmtree(prep)

    result=h4.replay(
        data_root=data_root,
        h3_root=h3_root,
        output=prep,
        start_ms=start_ms,
        end_ms=end_ms,
        checkpoint_in=prior,
        checkpoint_out=checkpoint,
    )
    if (
        result.get("status")!="PASS"
        or result.get("phase")!=PHASE
        or result.get("future_cutoff_violations")!=0
        or not checkpoint.is_file()
    ):
        raise RuntimeError(f"H5_PREP_REPLAY_FAIL:{target_ms}:{result}")
    return checkpoint


def combos_in_logical_anchor_file(path:Path)->set[tuple[Any,Any,Any]]:
    rows=[json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    out=set()
    for row in rows:
        ev=row.get("lane_strategy_profile_research") or {}
        out.add((ev.get("lane"),ev.get("strategy_id"),ev.get("profile_id")))
    return out


def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--repo-root",type=Path,required=True)
    p.add_argument("--data-root",type=Path,required=True)
    p.add_argument("--h3-root",type=Path,required=True)
    p.add_argument("--h4-root",type=Path,required=True)
    p.add_argument("--targets",type=Path,required=True)
    p.add_argument("--output-root",type=Path,required=True)
    p.add_argument("--max-load1",type=float,default=1.5)
    p.add_argument("--min-free-gib",type=float,default=120.0)
    p.add_argument("--min-mem-gib",type=float,default=3.0)
    p.add_argument("--guard-wait-seconds",type=float,default=15.0)
    p.add_argument("--guard-max-cycles",type=int,default=20)
    args=p.parse_args()

    h4=load_module(args.repo_root/"research"/"spot_v4_h4_historical_causal_replay_v1.py","phaseb_h5_h4")
    h5=load_module(args.repo_root/"research"/"spot_v4_h5_lookahead_audit_v1.py","phaseb_h5_audit")
    closeout_mod=load_module(args.repo_root/"research"/"spot_v4_h5_closeout_v1.py","phaseb_h5_closeout")

    h4_manifest=args.h4_root/"final"/"manifest.json"
    if sha_file(h4_manifest)!=EXPECTED_H4_MANIFEST_SHA256:
        raise RuntimeError("H5_H4_MANIFEST_SHA_MISMATCH")
    hm=json.loads(h4_manifest.read_text())
    if (
        hm.get("status")!="PASS"
        or hm.get("phase")!=PHASE
        or hm.get("source_snapshot_count")!=23952
        or hm.get("future_cutoff_violations")!=0
        or hm.get("exact_duplicate_decision_rows")!=0
        or hm.get("checkpoint_chain_verified") is not True
        or hm.get("h5_ready") is not True
        or hm.get("h3_source_cohort_digest_sha256")!=EXPECTED_H3_DIGEST
    ):
        raise RuntimeError("H5_H4_FINAL_CONTRACT_INVALID")

    cfg=json.loads(args.targets.read_text())
    if cfg.get("phase")!=PHASE or cfg.get("status")!="PREREGISTERED":
        raise RuntimeError("H5_TARGET_CONFIG_INVALID")
    if cfg.get("source_h4_manifest_sha256")!=EXPECTED_H4_MANIFEST_SHA256:
        raise RuntimeError("H5_TARGET_H4_SHA_MISMATCH")

    h3_contract=h5._load_h3_contract(args.h3_root)
    symbols=tuple(h3_contract["symbols"])
    if len(symbols)!=40:
        raise RuntimeError("H5_PHASE_B_SYMBOL_SCOPE_INVALID")

    args.output_root.mkdir(parents=True,exist_ok=True)
    audit_paths=[]
    target_summaries=[]
    covered=set()

    for target in cfg["targets"]:
        wait_guard(
            args.data_root,
            max_load1=args.max_load1,
            min_free_gib=args.min_free_gib,
            min_mem_gib=args.min_mem_gib,
            wait_seconds=args.guard_wait_seconds,
            max_wait_cycles=args.guard_max_cycles,
        )
        target_ms=int(target["target_ms"])
        cp=prepare_checkpoint(
            h4=h4,
            data_root=args.data_root,
            h3_root=args.h3_root,
            h4_root=args.h4_root,
            output_root=args.output_root,
            target_ms=target_ms,
        )
        result=h5.audit_target(
            repo_root=args.repo_root,
            source_root=args.data_root,
            h3_root=args.h3_root,
            checkpoint_in=cp,
            target_ms=target_ms,
            output_root=args.output_root/"audits",
            symbols=symbols,
        )
        audit_path=args.output_root/"audits"/str(target_ms)/"lookahead_audit.json"
        if result.get("status")!="LOOKAHEAD_PASS":
            raise RuntimeError(f"H5_AUDIT_FAIL:{target_ms}:{result.get('fail_reasons')}")
        logical_anchors=args.output_root/"audits"/str(target_ms)/"logical"/"historical_causal_anchors.jsonl"
        actual=combos_in_logical_anchor_file(logical_anchors)
        expected={tuple(x) for x in target.get("expected_combos") or []}
        missing=expected-actual
        if missing:
            raise RuntimeError(f"H5_TARGET_EXPECTED_COMBO_MISSING:{target_ms}:{sorted(missing)}")
        covered |= actual
        audit_paths.append(audit_path)
        target_summaries.append({
            "target_ms":target_ms,
            "target_at":target.get("target_at"),
            "checkpoint_in":str(cp),
            "checkpoint_sha256":sha_file(cp),
            "audit_path":str(audit_path),
            "audit_sha256":sha_file(audit_path),
            "actual_combos":[list(x) for x in sorted(actual)],
            "expected_combos":target.get("expected_combos"),
            "decision_mismatches":result["decision_comparison"]["mismatch_count"],
            "anchor_mismatches":result["anchor_comparison"]["mismatch_count"],
            "stage_mismatches":result["stage_mismatch_count"],
            "physical_future_rows":result["physical_data"]["future_row_violations"],
        })

    h4_anchors=args.h4_root/"final"/"historical_causal_anchors.jsonl"
    closeout_path=args.output_root/"H5_PHASE_B_CLOSEOUT.json"
    closeout=closeout_mod.closeout(
        audit_paths,
        closeout_path,
        phase=PHASE,
        h4_anchors=h4_anchors,
    )
    if closeout.get("status")!="LOOKAHEAD_PASS_PHASE_B":
        raise RuntimeError(f"H5_CLOSEOUT_FAIL:{closeout.get('fail_reasons')}")

    summary={
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "status":"LOOKAHEAD_PASS_PHASE_B",
        "phase":PHASE,
        "target_count":len(target_summaries),
        "targets":target_summaries,
        "covered_combo_count":len(covered),
        "closeout":str(closeout_path),
        "closeout_sha256":sha_file(closeout_path),
        "decision_mismatches":closeout["decision_mismatches"],
        "anchor_mismatches":closeout["anchor_mismatches"],
        "stage_mismatches":closeout["stage_mismatches"],
        "physical_future_row_violations":closeout["physical_future_row_violations"],
        "missing_combos":closeout["missing_combos"],
        "missing_years":closeout["missing_years"],
        "decision_authority":"NONE",
        "execution_effect":"NONE",
        "ready_mutation":False,
        "paper_mutation":False,
        "telegram_mutation":False,
        "be_mutation":False,
        "live_order_change":False,
        "h6_auto_start":False,
    }
    atomic_json(args.output_root/"runner_summary.json",summary)
    print(json.dumps(summary,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
