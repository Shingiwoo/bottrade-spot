from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import json

import pandas as pd
import pytest

from research.bs_closed_base_departure_r6 import HYPOTHESES,closed_spot_ohlcv
from research.bs_r8_original_fast_wait_base_diagnostic import (
    MODEL,SOURCE_MODEL,SAFETY,audit_nonready_closed_base,
    validate_original_wait_source,
)

ROOT=Path(__file__).resolve().parents[1]
SNAP=ROOT/"research/fixtures/bs_r8_nonready_fast_wait_frozen_source_20261019.json"
INDEX=ROOT/"research/fixtures/bs_r8_nonready_fast_wait_base_index_20261019.json"
TF=("5m","1m")
PROFILES=tuple(x.name for x in HYPOTHESES)


def _load_r8_packet(index_path:Path=INDEX, freeze_path:Path=SNAP):
    freeze=json.loads(freeze_path.read_text())
    header=json.loads(index_path.read_text())
    assert freeze["model"]==SOURCE_MODEL
    assert header["model"]==MODEL
    if sha256(freeze_path.read_bytes()).hexdigest()!=header["original_source_freeze_sha256"]:
        raise ValueError("ORIGINAL_FREEZE_HASH_MISMATCH")
    if len(freeze["records"])!=14 or len(header.get("part_files",[]))!=2:
        raise ValueError("EXACT_14_TWO_PARTS_REQUIRED")
    all_rows=[]
    for i,part in enumerate(header["part_files"],1):
        name=part["file"]
        if Path(name).name!=name or part["row_count"]!=7:
            raise ValueError("INVALID_PART_FILENAME_OR_N")
        raw=(index_path.parent/name).read_bytes()
        if sha256(raw).hexdigest()!=part["sha256"]:
            raise ValueError("R8_PART_HASH_MISMATCH")
        data=json.loads(raw)
        if data["part_index"]!=i or data["model"]!=MODEL or len(data["rows"])!=7:
            raise ValueError("R8_PART_ORDER_MISMATCH")
        all_rows+=data["rows"]
    src={(r["symbol"],r["generation_id"],r["opportunity_id"]):r for r in freeze["records"]}
    if len(src)!=14 or len(all_rows)!=14 or len({
        (r["symbol"],r["generation_id"],r["opportunity_id"]) for r in all_rows
    })!=14:
        raise ValueError("R8_COHORT_CHANGED")
    for x in all_rows:
        key=(x["symbol"],x["generation_id"],x["opportunity_id"])
        r=src.get(key)
        if r is None or any(x.get(a)!=r.get(a) for a in (
            "qualification_status","qualification_evaluated_at",
            "identity_evidence_as_of","identity_frozen_at","lane"
        )):
            raise ValueError("R8_WRONG_FROZEN_ORIGINAL_WAIT")
        validate_original_wait_source(r)
        if set(x.get("views",{}))!={"SOURCE_FROZEN_EVIDENCE","WAIT_DECISION"}:
            raise ValueError("TWO_ASOF_VIEWS_REQUIRED")
        if not x["original_entry_stop_not_available_in_this_source"] or (
            not x["original_qualification_status_unchanged"] or
            not x["source_id_not_canonical_ready"]
        ):
            raise ValueError("FABRICATED_READY_ORIGINAL_WAS_MUTATED")
        for kind,view in x["views"].items():
            t=pd.Timestamp(view["t0"])
            assert t==pd.Timestamp(r[
                "identity_evidence_as_of" if kind=="SOURCE_FROZEN_EVIDENCE"
                else "qualification_evaluated_at"
            ])
            if set(view["source"])!=set(TF) or set(view["profiles"])!=set(PROFILES):
                raise ValueError("SOURCE_TF_OR_PROFILES_CHANGED")
            for source in view["source"].values():
                if len(source["raw_public_response_sha256"])!=64 or (
                    pd.Timestamp(source["last_closed_at"])>t
                ) or not source["raw_source_fetched_only_up_to_t0"]:
                    raise ValueError("NONCAUSAL_OR_INVALID_PUBLIC_SOURCE")
            for result in view["profiles"].values():
                if result.get("demand_zone_certified") or result.get("true_negative_label") or (
                    result.get("trade_status_mutation")!="NONE"
                ):
                    raise ValueError("UNAUTHORIZED_TRADING_OR_LABEL_CLAIM")
                c=result.get("selected_base")
                if c:
                    if pd.Timestamp(c["base_end_at"])>t or (
                        c.get("departure_closed_at") and pd.Timestamp(c["departure_closed_at"])>t
                    ):
                        raise ValueError("FUTURE_CANDIDATE_LEAK")
    return {**header,"rows":all_rows}


def _source():
    s=json.loads(SNAP.read_text())["records"][0]
    return deepcopy(s)


def _frame(source,tf="5m"):
    stamp=pd.Timestamp(source["identity_evidence_as_of"]).floor("5min")-pd.Timedelta(minutes=500)
    step=300000 if tf=="5m" else 60000
    start=int(stamp.timestamp()*1000)
    bars=[]
    for i in range(100):
        price=100.
        bars.append([start+i*step,"100","101","99",str(price),"100",
                     start+(i+1)*step-1,"100",1,"0","0","0"])
    t0=source["identity_evidence_as_of"]
    return closed_spot_ohlcv(bars,timeframe=tf,t0=t0,generation_id=source["generation_id"])


def test_real_14_exact_FAST_WAIT_ids_source_bound():
    p=_load_r8_packet()
    assert p["sample_selected_n"]==p["replayed_success_n"]==14
    assert p["unavailable_n"]==0
    assert p["not_comparable_cohort_timing_with_R7_READY_34"]
    assert p["no_true_negative_label"]
    assert p["no_entry_stop_or_support_comparisons"]
    assert p["no_future_trade_outcomes_accessed"]
    assert p["no_production_mutations"]


def test_status_counts_are_original_wait_not_relabelled():
    p=_load_r8_packet()
    assert Counter(x["qualification_status"] for x in p["rows"])=={
        "WAIT_ENTRY_POLICY":13,"WAIT_EXECUTION_READINESS":1
    }
    assert all(x["lane"]=="FAST" for x in p["rows"])


@pytest.mark.parametrize("profile,by_evidence,by_wait",[
 ("HYPOTHESIS_TIGHT_UNCALIBRATED",9,8),
 ("HYPOTHESIS_MID_UNCALIBRATED",12,10),
 ("HYPOTHESIS_WIDE_UNCALIBRATED",13,13),
])
def test_dual_asof_source_evidence_counts_exact(profile,by_evidence,by_wait):
    d=_load_r8_packet()
    frozen=sum(x["views"]["SOURCE_FROZEN_EVIDENCE"]["profiles"][profile]["detection"]=="UNVERIFIED_DEPARTURE_CANDIDATE"
               for x in d["rows"])
    waiting=sum(x["views"]["WAIT_DECISION"]["profiles"][profile]["detection"]=="UNVERIFIED_DEPARTURE_CANDIDATE"
                for x in d["rows"])
    assert (frozen,waiting)==(by_evidence,by_wait)
    assert d["profiles_summary"][profile]["status_at_source_frozen_evidence"]["UNVERIFIED_DEPARTURE_CANDIDATE"]==frozen
    assert d["profiles_summary"][profile]["status_at_wait_decision"]["UNVERIFIED_DEPARTURE_CANDIDATE"]==waiting


def test_temporal_drift_cannot_be_merged_as_same_source_snapshot():
    r=_load_r8_packet()["rows"]
    d=[x for x in r if x["symbol"]=="DUSKUSDT"][0]
    a=d["views"]["SOURCE_FROZEN_EVIDENCE"]["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
    b=d["views"]["WAIT_DECISION"]["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
    assert a["detection"]=="UNVERIFIED_DEPARTURE_CANDIDATE"
    assert b["detection"]=="NO_BASE_CANDIDATE"
    assert pd.Timestamp(d["identity_evidence_as_of"])<pd.Timestamp(d["qualification_evaluated_at"])


def test_source_wait_does_not_allow_fabricated_r5_ready():
    row=_source()
    assert "entry_plan" not in row and "plan_hash" not in row
    assert row["source_type"]=="ORIGINAL_UNIFIED_FINAL_QUALIFICATION_WAIT"
    validate_original_wait_source(row)
    row["lane"]="MEDIUM"
    with pytest.raises(ValueError,match="NOT_AUTHENTIC_FAST_WAIT_SOURCE"):
        validate_original_wait_source(row)


def test_future_qualification_clock_fails_causality():
    row=_source()
    row["identity_frozen_at"]="2029-01-01T00:00:00Z"
    with pytest.raises(ValueError,match="NONCAUSAL_SOURCE_IDENTITY_DECISION_CLOCK"):
        validate_original_wait_source(row)


def test_wait_asof_guard_rejects_undocumented_arbitrary_future_time():
    row=_source()
    f=_frame(row)
    with pytest.raises(ValueError,match="REPLAY_T0_MUST_BE_SOURCE_FROZEN_OR_QUALIFICATION"):
        audit_nonready_closed_base(
            row=row,t0="2029-01-01T00:00:00Z",
            source_frames={"5m":f},profile=HYPOTHESES[1],
        )


def test_synthetic_wait_can_have_no_base_without_any_trade_veto():
    row=_source()
    df=_frame(row)
    for i in range(len(df)):
        v=100.+3.*i
        df.loc[i,["open","high","low","close"]]=[v+1.,v+2.,v,v+1.]
    out=audit_nonready_closed_base(
        row=row,t0=row["identity_evidence_as_of"],
        source_frames={"5m":df},profile=HYPOTHESES[1],
    )
    assert out["detection"]=="NO_BASE_CANDIDATE"
    assert out["original_entry_sl_available"] is False
    assert out["support_owner_comparison_available"] is False
    assert out["true_negative_label"] is False
    assert out["trade_status_mutation"]=="NONE"


def test_tampered_source_part_fails_before_reporting(tmp_path):
    p=_load_r8_packet()
    copyfile(INDEX,tmp_path/INDEX.name)
    copyfile(SNAP,tmp_path/SNAP.name)
    for part in p["part_files"]:
        copyfile(INDEX.parent/part["file"],tmp_path/part["file"])
    victim=tmp_path/p["part_files"][0]["file"]
    victim.write_text("{}")
    with pytest.raises(ValueError,match="R8_PART_HASH_MISMATCH"):
        _load_r8_packet(tmp_path/INDEX.name,tmp_path/SNAP.name)


def test_identity_forgery_fails_even_with_rehashed_part(tmp_path):
    p=_load_r8_packet()
    copyfile(INDEX,tmp_path/INDEX.name)
    copyfile(SNAP,tmp_path/SNAP.name)
    for part in p["part_files"]:
        copyfile(INDEX.parent/part["file"],tmp_path/part["file"])
    meta=json.loads((tmp_path/INDEX.name).read_text())
    partpath=tmp_path/meta["part_files"][0]["file"]
    part=json.loads(partpath.read_text())
    part["rows"][0]["generation_id"]="FORGED"
    raw=(json.dumps(part,indent=2)+"\n").encode()
    partpath.write_bytes(raw)
    meta["part_files"][0]["sha256"]=sha256(raw).hexdigest()
    (tmp_path/INDEX.name).write_text(json.dumps(meta,indent=2)+"\n")
    with pytest.raises(ValueError,match="R8_WRONG_FROZEN_ORIGINAL_WAIT"):
        _load_r8_packet(tmp_path/INDEX.name,tmp_path/SNAP.name)


def test_future_candidate_cannot_be_inserted_with_updated_digest(tmp_path):
    p=_load_r8_packet()
    copyfile(INDEX,tmp_path/INDEX.name)
    copyfile(SNAP,tmp_path/SNAP.name)
    for part in p["part_files"]:
        copyfile(INDEX.parent/part["file"],tmp_path/part["file"])
    meta=json.loads((tmp_path/INDEX.name).read_text())
    partpath=tmp_path/meta["part_files"][0]["file"]
    part=json.loads(partpath.read_text())
    for row in part["rows"]:
        item=row["views"]["WAIT_DECISION"]["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
        if item["selected_base"]:
            item["selected_base"]["base_end_at"]="2029-01-01T00:00:00Z"
            break
    raw=(json.dumps(part,indent=2)+"\n").encode()
    partpath.write_bytes(raw)
    meta["part_files"][0]["sha256"]=sha256(raw).hexdigest()
    (tmp_path/INDEX.name).write_text(json.dumps(meta,indent=2)+"\n")
    with pytest.raises(ValueError,match="FUTURE_CANDIDATE_LEAK"):
        _load_r8_packet(tmp_path/INDEX.name,tmp_path/SNAP.name)


def test_safety_no_wait_ready_mutation_and_no_false_negative_claim():
    assert SAFETY["research_only"] is True
    for k in (
        "canonical_ready_mutation","wait_status_mutation","stop_mutation",
        "paper_mutation","telegram_mutation","be_mutation","live_order_change",
        "nonready_label_is_true_negative","no_base_is_trade_veto",
        "demand_flow_certified","fake_r5_plan_constructed","future_trade_outcome_access",
    ):
        assert SAFETY[k] is False
