#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

MODEL="SPOT_V4_H4_HISTORICAL_CAUSAL_REPLAY_V1"
MERGE_MODEL="SPOT_V4_H4_HISTORICAL_CAUSAL_REPLAY_MERGE_V1"
PHASE="PHASE_A_TOP10"  # legacy Phase-A constant
SUPPORTED_PHASES={"PHASE_A_TOP10","PHASE_B_TOTAL40"}
FORBIDDEN_KEYS={
    "mfe","mae","outcome","settlement","future_return","future_high",
    "future_low","tp_hit","sl_hit","time_to","peak_move_pct",
}

def canonical(v: Any) -> str:
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)

def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def atomic_json(p: Path,v: Mapping[str,Any]) -> None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    os.replace(t,p)

def write_jsonl(p: Path,rows:list[Mapping[str,Any]]) -> None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    with t.open("w",encoding="utf-8") as h:
        for r in rows:
            h.write(canonical(r)+"\n")
    os.replace(t,p)

def read_jsonl(p:Path)->list[dict[str,Any]]:
    if not p.is_file():
        raise FileNotFoundError(p)
    out=[]
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out

def parse_dt(v:Any)->datetime:
    d=datetime.fromisoformat(str(v).replace("Z","+00:00"))
    if d.tzinfo is None:
        d=d.replace(tzinfo=UTC)
    return d.astimezone(UTC)

def assert_no_forbidden(v:Any,path="root")->None:
    if isinstance(v,Mapping):
        for k,x in v.items():
            if str(k).lower() in FORBIDDEN_KEYS:
                raise ValueError(f"H4_MERGE_FORBIDDEN_OUTCOME_KEY:{path}.{k}")
            assert_no_forbidden(x,f"{path}.{k}")
    elif isinstance(v,list):
        for i,x in enumerate(v):
            assert_no_forbidden(x,f"{path}[{i}]")

def cutoff_violations(anchor:Mapping[str,Any])->int:
    decision=parse_dt(anchor["decision_at"])
    n=0
    mc=anchor.get("market_context") if isinstance(anchor.get("market_context"),Mapping) else {}
    structure=anchor.get("structure") if isinstance(anchor.get("structure"),Mapping) else {}
    candidates=[]
    if mc.get("market_data_as_of"):
        candidates.append(mc["market_data_as_of"])
    for src in (mc.get("source_cutoffs"),structure.get("source_cutoffs")):
        if isinstance(src,Mapping):
            candidates.extend(v for v in src.values() if v)
    btc=mc.get("btc") if isinstance(mc.get("btc"),Mapping) else {}
    coin=mc.get("coin_context") if isinstance(mc.get("coin_context"),Mapping) else {}
    for v in (btc.get("btc_closed_bar_cutoff_at"),coin.get("closed_bar_cutoff_at")):
        if v:
            candidates.append(v)
    for v in candidates:
        if parse_dt(v)>decision:
            n+=1
    return n

def add_counts(dst:Counter,src:Mapping[str,Any]|None)->None:
    if isinstance(src,Mapping):
        for k,v in src.items():
            dst[str(k)]+=int(v)

def merge(shards:list[Path],output:Path)->dict[str,Any]:
    records=[]
    anchors=[]
    decisions=[]
    entry_counts=Counter()
    ev_counts=Counter()
    source_snapshots=processed=skipped=future=0
    prior_end=None
    prior_checkpoint=None
    phase=None
    h3_source_phase=None
    h3_source_cohort_digest_sha256=None

    for shard in shards:
        mpath=shard/"manifest.json"
        manifest=json.loads(mpath.read_text(encoding="utf-8"))
        shard_phase=str(manifest.get("phase") or "")
        if manifest.get("model")!=MODEL or shard_phase not in SUPPORTED_PHASES:
            raise ValueError(f"H4_SHARD_CONTRACT_MISMATCH:{shard}")
        if phase is None:
            phase=shard_phase
            h3_source_phase=manifest.get("h3_source_phase")
            h3_source_cohort_digest_sha256=manifest.get("h3_source_cohort_digest_sha256")
        elif shard_phase!=phase:
            raise ValueError("H4_SHARD_PHASE_MISMATCH")
        if manifest.get("h3_source_phase")!=h3_source_phase:
            raise ValueError("H4_SHARD_H3_PHASE_MISMATCH")
        if manifest.get("h3_source_cohort_digest_sha256")!=h3_source_cohort_digest_sha256:
            raise ValueError("H4_SHARD_H3_DIGEST_MISMATCH")
        if manifest.get("status")!="PASS":
            raise ValueError(f"H4_SHARD_NOT_PASS:{shard}")
        if manifest.get("current_pairlist_used") is not False:
            raise ValueError("H4_SHARD_CURRENT_PAIRLIST_USED")
        if manifest.get("future_source_read") is not False or manifest.get("outcome_source_read") is not False:
            raise ValueError("H4_SHARD_CAUSAL_FLAGS_FAIL")
        if int(manifest.get("future_cutoff_violations") or 0)!=0:
            raise ValueError("H4_SHARD_FUTURE_CUTOFF_FAIL")

        start=parse_dt(manifest["timeline_start"])
        end=parse_dt(manifest["timeline_end"])
        if prior_end is not None and start<=prior_end:
            raise ValueError("H4_SHARD_TIME_OVERLAP")
        prior_end=end

        checkpoint_out=manifest.get("checkpoint_out")
        if not checkpoint_out:
            raise ValueError("H4_SHARD_CHECKPOINT_OUT_MISSING")
        if not Path(checkpoint_out).is_file():
            raise FileNotFoundError(checkpoint_out)
        checkpoint_sha=sha_file(Path(checkpoint_out))
        if checkpoint_sha!=manifest.get("checkpoint_out_sha256"):
            raise ValueError("H4_SHARD_CHECKPOINT_SHA_MISMATCH")
        if prior_checkpoint is not None and manifest.get("checkpoint_in")!=prior_checkpoint:
            raise ValueError("H4_SHARD_CHECKPOINT_CHAIN_MISMATCH")
        prior_checkpoint=checkpoint_out

        shard_anchors=read_jsonl(shard/"historical_causal_anchors.jsonl")
        shard_decisions=read_jsonl(shard/"decision_ledger.jsonl")
        if len(shard_anchors)!=int(manifest.get("historical_causal_anchor_count") or 0):
            raise ValueError("H4_SHARD_ANCHOR_COUNT_MISMATCH")
        if len(shard_decisions)!=int(manifest.get("decision_rows") or 0):
            raise ValueError("H4_SHARD_DECISION_COUNT_MISMATCH")
        anchors.extend(shard_anchors)
        decisions.extend(shard_decisions)
        source_snapshots+=int(manifest.get("source_snapshot_count") or 0)
        processed+=int(manifest.get("processed_snapshot_count") or 0)
        skipped+=int(manifest.get("skipped_inactive_snapshot_count") or 0)
        future+=int(manifest.get("future_cutoff_violations") or 0)
        add_counts(entry_counts,manifest.get("entry_policy_statuses"))
        add_counts(ev_counts,manifest.get("strategy_profile_evidence_statuses"))
        records.append({
            "path":str(shard),
            "manifest_sha256":sha_file(mpath),
            "timeline_start":manifest["timeline_start"],
            "timeline_end":manifest["timeline_end"],
            "source_snapshot_count":manifest.get("source_snapshot_count"),
            "processed_snapshot_count":manifest.get("processed_snapshot_count"),
            "decision_rows":manifest.get("decision_rows"),
            "anchor_count":manifest.get("historical_causal_anchor_count"),
            "checkpoint_out_sha256":checkpoint_sha,
        })

    anchors.sort(key=lambda r:(str(r.get("decision_at")),str((r.get("identity") or {}).get("symbol")),str(r.get("anchor_id"))))
    decisions.sort(key=lambda r:(str(r.get("decision_at")),str(r.get("symbol")),str(r.get("opportunity_id")),str(r.get("generation_id"))))

    keys=[]
    ids=[]
    anchor_future=0
    for a in anchors:
        assert_no_forbidden(a)
        ident=a.get("identity") if isinstance(a.get("identity"),Mapping) else {}
        key=(str(ident.get("opportunity_id") or ""),str(ident.get("generation_id") or ""))
        if not all(key):
            raise ValueError("H4_ANCHOR_EXACT_IDENTITY_MISSING")
        keys.append(key)
        ids.append(str(a.get("anchor_id") or ""))
        anchor_future+=cutoff_violations(a)
    if len(keys)!=len(set(keys)):
        raise ValueError("H4_DUPLICATE_ANCHOR_EXACT_GENERATION")
    if len(ids)!=len(set(ids)):
        raise ValueError("H4_DUPLICATE_ANCHOR_ID")
    decision_lines=[canonical(x) for x in decisions]
    if len(decision_lines)!=len(set(decision_lines)):
        raise ValueError("H4_EXACT_DUPLICATE_DECISION_ROWS")
    if future or anchor_future:
        raise ValueError("H4_MERGE_FUTURE_CUTOFF_FAIL")

    output.mkdir(parents=True,exist_ok=True)
    ap=output/"historical_causal_anchors.jsonl"
    dp=output/"decision_ledger.jsonl"
    write_jsonl(ap,anchors)
    write_jsonl(dp,decisions)

    result={
        "model":MERGE_MODEL,
        "source_model":MODEL,
        "schema_version":"1.0.0",
        "status":"PASS",
        "phase":phase,
        "created_at":datetime.now(UTC).isoformat().replace("+00:00","Z"),
        "timeline_start":records[0]["timeline_start"],
        "timeline_end":records[-1]["timeline_end"],
        "shard_count":len(records),
        "shards":records,
        "source_snapshot_count":source_snapshots,
        "processed_snapshot_count":processed,
        "skipped_inactive_snapshot_count":skipped,
        "decision_rows":len(decisions),
        "historical_causal_anchor_count":len(anchors),
        "unique_anchor_exact_generation_keys":len(set(keys)),
        "exact_duplicate_decision_rows":0,
        "future_cutoff_violations":0,
        "entry_policy_statuses":dict(sorted(entry_counts.items())),
        "strategy_profile_evidence_statuses":dict(sorted(ev_counts.items())),
        "checkpoint_chain_verified":True,
        "current_pairlist_used":False,
        "future_source_read":False,
        "outcome_source_read":False,
        "usdt_d_policy":"NOT_AVAILABLE_NON_BLOCKING",
        "full_market_parity":False,
        "h3_source_phase":h3_source_phase,
        "h3_source_cohort_digest_sha256":h3_source_cohort_digest_sha256,
        "h5_ready":True,
        "h6_blocked_until_h5_pass":True,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
        "ready_mutation":False,
        "paper_mutation":False,
        "telegram_mutation":False,
        "be_mutation":False,
        "live_order_change":False,
        "artifacts":{
            "anchors":str(ap),
            "anchors_sha256":sha_file(ap),
            "decision_ledger":str(dp),
            "decision_ledger_sha256":sha_file(dp),
        },
    }
    atomic_json(output/"manifest.json",result)
    return result

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--shard",action="append",required=True)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    result=merge([Path(x) for x in a.shard],Path(a.output))
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
