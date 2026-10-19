from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json

import pytest

from research.bs_entry_sl_support_demand_base_r5 import (
    MODEL,SAFETY,audit_entry_sl_structure_context,load_split_r5_receipt,
)

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/"research/fixtures/bs_entry_sl_support_demand_base_r5_20261019.json"
READY="2026-10-15T22:47:48.682852Z"
OBSERVED="2026-10-15T22:46:43.499398Z"
AVAILABLE="2026-10-15T22:29:59.999000Z"
TOUCH="2026-10-15T22:34:59.999000Z"

def sample_record(with_zone=True,entry="0.0754",stop="0.0743"):
    zone={
        "zone_id":"5m:SUPPORT:ROLE_REVERSAL:116:0.0751",
        "direction":"SUPPORT","state":"ACTIVE","timeframe":"5m",
        "available_at":AVAILABLE,"origin_at":AVAILABLE,"last_touch_at":TOUCH,
        "bottom":"0.0750632","top":"0.0752288",
        "role_reversal":True,"accepted_retest":True,"duration_bars":3,
    }
    gate={
        "policy":"BS_SNR_GATE_TEST","market_data_as_of":OBSERVED,
        "state":"BREAKOUT_RETEST_ACCEPTED" if with_zone else "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
        "accepted_support":zone if with_zone else None,
    }
    return {
        "symbol":"EDUUSDT","signal_id":"BSP-SAMPLE","generation_id":"GEN-A",
        "opportunity_id":"OPP-A","plan_hash":"HASH-A","ready_at":READY,
        "immutable":True,"canonical_ready":True,"plan_status":"CANONICAL_READY",
        "lane":"FAST",
        "plan":{
            "signal_id":"BSP-SAMPLE","generation_id":"GEN-A","opportunity_id":"OPP-A",
            "entry_plan":{"entry_reference":entry,"execution_mode":"NORMAL_RETEST"},
            "invalidation":{
                "selected":{
                    "anchor":{"price":stop,"label":"HL","timeframe":"5m",
                              "confirmed_at":TOUCH},
                    "scope":"EXECUTION","stop_widening":"FORBIDDEN",
                    "provenance":"PHASE4_FROZEN_GENERATION_ANCHOR_5M",
                },
                "generation_candidate":{"anchor":{"price":stop}},
            },
            "qualification":{"active_resistance_gate":gate},
        },
    }

def attest(r):
    gate=r["plan"]["qualification"]["active_resistance_gate"]
    zone=gate["accepted_support"]
    witness=None if zone is None else {
        "zone_id":zone["zone_id"],"source_tf":"5m",
        "bottom":float(zone["bottom"]),"top":float(zone["top"]),
        "available_at":AVAILABLE.replace("Z","+00:00"),
        "last_touch_at":TOUCH.replace("Z","+00:00"),
    }
    return {
        "model":"BS_R2_ORIGINAL_PRODUCER_ACCEPTANCE_ASOF_AUDIT_V1",
        **{k:r[k] for k in ("symbol","signal_id","generation_id",
                           "opportunity_id","plan_hash")},
        "ready_at":READY.replace("Z","+00:00"),
        "source_policy":gate["policy"],
        "original_source_observed_at":OBSERVED.replace("Z","+00:00"),
        "original_acceptance_state":gate["state"],
        "accepted_support_provenance":witness,
        "last_touch_closed_candle_check":{
            "status":"CLOSED_CANDLE_ZONE_INTERSECTION_CORROBORATED" if zone else
                     "NO_ACCEPTED_SUPPORT_ZONE",
        },
    }

def evaluate(rec=None,source=None,range_evidence=None):
    rec=rec or sample_record()
    return audit_entry_sl_structure_context(
        rec,source or attest(rec),range_evidence=range_evidence,
    )

def fake_range(r,status):
    return {
        **{k:r[k] for k in ("symbol","signal_id","generation_id","plan_hash","ready_at")},
        "profiles":{"EXPERIMENTAL_R1_MID_NOT_CALIBRATED":{
            "range_validity_status":status,
            "range_source_tf":"1m" if status=="VALID" else None,
        }},
    }

def test_entry_sl_spans_support_not_automatically_demand_or_basing():
    x=evaluate()
    assert x["support_zone_status"]=="ORIGINAL_BS_ACTIVE_SUPPORT_ATTESTED"
    assert x["entry_sl_support_relationship"]=="RISK_BAND_SPANS_SOURCE_SUPPORT_ZONE"
    assert x["entry_position_vs_support"]=="ABOVE_ZONE"
    assert x["sl_position_vs_support"]=="BELOW_ZONE"
    assert x["entry_sl_spans_full_support_zone"] is True
    assert x["demand_zone_status"].startswith("NOT_CERTIFIED")
    assert x["basing_area_status"].startswith("NOT_CERTIFIED")
    assert x["entry_sl_is_range"]=="NOT_DEMONSTRATED_BY_RISK_BAND"
    assert x["source_zone_duration_bars"]==3

def test_entry_and_stop_below_source_zone_do_not_become_support_band():
    r=sample_record(entry="0.0749",stop="0.0743")
    x=evaluate(r)
    assert x["entry_sl_support_relationship"]=="ENTRY_AND_SL_BOTH_BELOW_SOURCE_SUPPORT"
    assert x["entry_sl_spans_full_support_zone"] is False

def test_absent_gate_zone_means_not_attested_here_not_support_does_not_exist():
    r=sample_record(with_zone=False)
    x=evaluate(r)
    assert x["support_zone_status"]=="NO_ACCEPTED_SUPPORT_IN_THIS_BS_GATE"
    assert x["support_zone"] is None
    assert x["entry_sl_support_relationship"]=="NO_SOURCE_SUPPORT_COMPARISON"
    assert x["analysis_continuation"]=="CONTINUE_EXISTING_STRUCTURE_AND_ENTRY_REVIEW"

def test_unverified_basing_when_source_window_nonzero():
    r=sample_record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["duration_bars"]=25
    x=evaluate(r)
    assert x["source_zone_duration_bars"]==25
    assert x["basing_area_status"]=="NOT_CERTIFIED_NO_CLOSED_BASE_AND_DEPARTURE_REPLAY"

@pytest.mark.parametrize("status",("NO_VALID_RANGE","VALID"))
def test_range_is_optional_context_never_trade_veto(status):
    r=sample_record()
    x=evaluate(r,range_evidence=fake_range(r,status))
    assert x["range_evidence_state"]==status
    assert x["canonical_ready_action"]=="NONE"
    assert x["analysis_continuation"]=="CONTINUE_EXISTING_STRUCTURE_AND_ENTRY_REVIEW"
    assert x["entry_sl_is_support_zone"]=="NOT_ASSUMED"

def test_unprovided_range_is_unknown_not_no_valid_range():
    x=evaluate()
    assert x["range_evidence_state"]=="NOT_PROVIDED"

def test_cross_generation_source_attestation_must_fail():
    r=sample_record();s=attest(r);s["generation_id"]="other"
    with pytest.raises(ValueError,match="CROSS_GENERATION_SOURCE_ATTESTATION"):
        evaluate(r,s)

def test_cross_generation_range_not_used():
    r=sample_record();ranging=fake_range(r,"VALID");ranging["generation_id"]="OTHER"
    with pytest.raises(ValueError,match="CROSS_GENERATION_RANGE_EVIDENCE"):
        evaluate(r,range_evidence=ranging)

def test_source_zone_bounds_tampered_at_original_receipt_fail():
    r=sample_record();s=attest(r)
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["top"]="0.077"
    with pytest.raises(ValueError,match="ORIGINAL_SUPPORT_BOUNDS_CONFLICT"):
        evaluate(r,s)

def test_future_gate_and_zone_receipts_rejected():
    r=sample_record()
    r["plan"]["qualification"]["active_resistance_gate"]["market_data_as_of"]="2026-10-20T00:00:00Z"
    with pytest.raises(ValueError,match="SOURCE_ORIGINAL_GATE_POLICY_TIME_STATE_CONFLICT"):
        evaluate(r)
    r=sample_record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["available_at"]="2026-10-16T01:00:00Z"
    with pytest.raises(ValueError,match="SOURCE_SUPPORT_TIMESTAMP_MISMATCH"):
        evaluate(r)

def test_future_stop_anchor_not_accepted_as_t0():
    r=sample_record()
    r["plan"]["invalidation"]["selected"]["anchor"]["confirmed_at"]="2026-10-16T00:00:00Z"
    with pytest.raises(ValueError,match="STOP_ANCHOR_NOT_CONFIRMED_AT_READY"):
        evaluate(r)

def test_no_auto_widen_frozen_stop():
    r=sample_record()
    r["plan"]["invalidation"]["selected"]["stop_widening"]="ALLOWED"
    with pytest.raises(ValueError,match="FROZEN_EXECUTION_SL_CONTRACT_MISMATCH"):
        evaluate(r)

def test_not_running_a_canonical_entry_decision():
    x=evaluate()
    assert x["execution_sl_scope"]=="EXECUTION"
    assert x["execution_stop_equals_generation_anchor"] is True
    assert x["canonical_ready_action"]=="NONE"
    assert all(SAFETY[k] is False for k in (
        "ready_mutation","paper_mutation","telegram_mutation","be_mutation",
        "live_order_change","stop_widening","demand_inferred_from_entry_sl",
        "basing_certified_from_zone_age","missing_range_trade_veto",
        "canonical_support_owner_replaced","trade_setup_requalified",
        "post_ready_outcome_used",
    ))

def test_34_exact_original_snapshot_support_relationship_counts():
    v=load_split_r5_receipt(FIX)
    assert v["model"]==MODEL
    assert v["cohort"]==v["total_rows"]==34
    assert v["whole_registry_hash_changed_since_R2"] is True
    assert v["frozen_34_records_exact_R2_identity_and_gate_checked"] is True
    assert v["counts_by_support_state"]=={
        "ORIGINAL_BS_ACTIVE_SUPPORT_ATTESTED":31,
        "NO_ACCEPTED_SUPPORT_IN_THIS_BS_GATE":3,
    }
    assert v["counts_by_entry_sl_relation"]=={
        "NO_SOURCE_SUPPORT_COMPARISON":3,
        "ENTRY_AND_SL_BOTH_BELOW_SOURCE_SUPPORT":12,
        "RISK_BAND_SPANS_SOURCE_SUPPORT_ZONE":11,
        "RISK_BAND_PARTIALLY_OVERLAPS_SOURCE_SUPPORT":7,
        "RISK_BAND_OUTSIDE_SOURCE_SUPPORT":1,
    }
    assert all(x["canonical_ready_action"]=="NONE" and
               x["demand_zone_status"].startswith("NOT_CERTIFIED") and
               x["basing_area_status"].startswith("NOT_CERTIFIED") for x in v["rows"])

def test_specific_original_gmx_gtc_amp_edu_evidence_provenance():
    ids={
        "GMXUSDT":"BSP-47384c0a662558797f5c88c8",
        "GTCUSDT":"BSP-d300b5f8c744c2858d2b5b99",
        "AMPUSDT":"BSP-a5d12c5d728e2790c3c5620d",
        "EDUUSDT":"BSP-a8463610be2db89b46e48f7b",
    }
    rows=load_split_r5_receipt(FIX)["rows"]
    match={x["symbol"]:x for x in rows if x["signal_id"] in ids.values()}
    assert {k:match[k]["signal_id"] for k in match}==ids
    assert match["GMXUSDT"]["support_zone"] is None
    assert match["GMXUSDT"]["range_evidence_state"]=="NO_VALID_RANGE"
    assert match["GTCUSDT"]["entry_sl_support_relationship"]=="ENTRY_AND_SL_BOTH_BELOW_SOURCE_SUPPORT"
    assert match["AMPUSDT"]["entry_sl_support_relationship"]=="RISK_BAND_SPANS_SOURCE_SUPPORT_ZONE"
    assert match["AMPUSDT"]["range_evidence_state"]=="VALID"
    assert match["EDUUSDT"]["entry_sl_support_relationship"]=="RISK_BAND_SPANS_SOURCE_SUPPORT_ZONE"
    assert match["EDUUSDT"]["range_evidence_state"]=="NO_VALID_RANGE"

def test_sha256_protected_two_parts_reject_modified_evidence(tmp_path):
    from shutil import copyfile
    index=json.loads(FIX.read_text())
    copyfile(FIX,tmp_path/FIX.name)
    for part in index["part_files"]:
        copyfile(FIX.parent/part["file"],tmp_path/part["file"])
    bad=tmp_path/index["part_files"][1]["file"]
    bad.write_bytes(b"changed")
    with pytest.raises(ValueError,match="R5_RECEIPT_DIGEST_MISMATCH"):
        load_split_r5_receipt(tmp_path/FIX.name)
