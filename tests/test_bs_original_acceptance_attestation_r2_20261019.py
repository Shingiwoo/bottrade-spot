from __future__ import annotations

from copy import deepcopy
from datetime import datetime,timezone,timedelta
import json
from pathlib import Path

import pytest

from research.bs_original_acceptance_attestation_r2 import (
    MODEL, SAFETY, audit_original_acceptance,
    load_split_acceptance_receipt,
)
from research.tv_hhll_5x5_pine_state_comparator_v2 import classify_pattern

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"research/fixtures/bs_original_acceptance_attestation_r2_20261019.json"
START=datetime(2026,10,15,tzinfo=timezone.utc)
GEN="UG-R2-TEST"


def bars(interval,count=210):
    step=900000 if interval=="15m" else 300000
    ts=int(START.timestamp()*1000)
    return [[ts+i*step,"10","10.4","9.6","10.15","100",
             ts+(i+1)*step-1,"300",2,"0","0","0"] for i in range(count)]


def zone(kind="SUPPORT",tf="5m",last_touch=True):
    step=300000 if tf=="5m" else 900000
    t=int(START.timestamp()*1000)+90*step+step-1
    available=datetime.fromtimestamp(t/1000,tz=timezone.utc).isoformat()
    return {
        "zone_id":f"{tf}:{kind}:ROLE_REVERSAL:90:10",
        "bottom":9.9 if kind=="SUPPORT" else 10.2,
        "top":10.1 if kind=="SUPPORT" else 10.35,
        "state":"ACTIVE","direction":kind,"timeframe":tf,
        "available_at":available,
        "origin_at":available,"last_touch_at":available if last_touch else None,
        "role_reversal":kind=="SUPPORT",
        "role_reversed_from":"5m:RESISTANCE:TEST" if kind=="SUPPORT" else None,
        "method":"ROLE_REVERSAL" if kind=="SUPPORT" else "PIVOT",
        "maturity_pass":True,
        "accepted_retest":last_touch if kind=="SUPPORT" else False,
        "touch_episodes":1 if last_touch else 0,
    }


def record(state="BREAKOUT_RETEST_ACCEPTED"):
    return {
        "symbol":"TESTUSDT", "signal_id":"BSP-TEST",
        "generation_id":GEN,"opportunity_id":"O-TEST",
        "plan_hash":"H-TEST","ready_at":"2026-10-17T00:00:00Z",
        "plan_status":"CANONICAL_READY",
        "immutable":True,"canonical_ready":True,"lane":"FAST",
        "plan":{
            "signal_id":"BSP-TEST","generation_id":GEN,"opportunity_id":"O-TEST",
            "qualification":{
                "active_resistance_gate":{
                    "state":state,
                    "acceptance_mode":(
                        "ROLE_REVERSAL_RETEST_HOLD" if state=="BREAKOUT_RETEST_ACCEPTED"
                        else "ROLE_REVERSAL_SHALLOW_HOLD" if state=="SHALLOW_BREAKOUT_HOLD_ACCEPTED"
                        else None),
                    "accepted_breakout_or_reclaim":state!="CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
                    "market_data_as_of":"2026-10-16T00:00:00Z",
                    "policy":"EXISTING_BS_RESISTANCE_OWNER",
                    "accepted_support":zone(last_touch=state=="BREAKOUT_RETEST_ACCEPTED")
                        if state!="CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT" else None,
                    "nearest_resistance":zone(kind="RESISTANCE",last_touch=False),
                },
                "execution_readiness_gate":{
                    "last_15m_event_direction":"BULLISH",
                    "last_5m_event_direction":"BULLISH",
                },
            }
        }
    }


def audit(r=None,b15=None,b5=None):
    return audit_original_acceptance(r or record(),b15 or bars("15m"),b5 or bars("5m"))


def test_source_attested_retest_and_close_candle_only():
    out=audit()
    assert out["original_acceptance_state"]=="BREAKOUT_RETEST_ACCEPTED"
    assert out["source_claim_accepted_retest"] is True
    assert out["last_touch_closed_candle_check"]["status"]=="CLOSED_CANDLE_ZONE_INTERSECTION_CORROBORATED"
    assert out["bos_choch_candle_producer_parity"].startswith("NOT_VERIFIED")
    assert out["s7_source_event_ready"]=="NO_NORMATIVE_EVENT_GENERATED"


def test_shallow_hold_is_not_forced_into_retest_event():
    out=audit(record("SHALLOW_BREAKOUT_HOLD_ACCEPTED"))
    assert out["source_claim_accepted"] is True
    assert out["source_claim_accepted_retest"] is False
    assert out["source_shallow_without_completed_retest"] is True
    assert out["last_touch_closed_candle_check"]["status"]=="NO_LAST_TOUCH_TIMESTAMP"


def test_no_conflict_is_not_fake_breakout():
    out=audit(record("CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT"))
    assert out["source_claim_accepted"] is False
    assert out["accepted_support_provenance"] is None
    assert out["last_touch_closed_candle_check"]["status"]=="NO_ACCEPTED_SUPPORT_ZONE"


def test_fake_future_gate_timestamp_must_fail_closed():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["market_data_as_of"]="2026-10-18T00:00:00Z"
    with pytest.raises(ValueError,match="ACCEPTANCE_RECEIPT_AFTER_READY"):
        audit(r)


def test_last_touch_after_ready_fails_closed():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["last_touch_at"]="2026-10-18T00:00:00Z"
    with pytest.raises(ValueError,match="NONCAUSAL_LAST_TOUCH"):
        audit(r)


def test_source_state_retest_and_shallow_contradictions_fail():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["acceptance_mode"]="WRONG"
    with pytest.raises(ValueError,match="SOURCE_ACCEPTANCE_STATE_MODE_CONTRADICTION"):
        audit(r)
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["accepted_retest"]=False
    with pytest.raises(ValueError,match="RETEST_AND_SHALLOW_SOURCE_MISMATCH"):
        audit(r)


def test_wrong_role_reversal_lineage_not_promoted():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["role_reversed_from"]=None
    with pytest.raises(ValueError,match="ACCEPTED_SOURCE_REQUIRES_ROLE_REVERSAL_LINEAGE"):
        audit(r)


def test_bare_source_touch_label_cannot_fake_closed_candle_intersection():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"].update(
        bottom=12,top=13
    )
    out=audit(r)
    assert out["source_claim_accepted"] is True
    assert out["last_touch_closed_candle_check"]["status"]=="SOURCE_TOUCH_VS_CANDLE_MISMATCH"
    assert out["last_touch_closed_candle_check"]["closed_candle_corroborates_break_or_retest"] is False


def test_future_price_mutation_has_no_effect_on_asof_result():
    r=record()
    b15,b5=bars("15m"),bars("5m")
    v=audit(r,b15,b5)
    b5[-1][2]="999999"
    b15[-1][2]="999999"
    assert audit(r,b15,b5)==v


def test_missing_last_touch_candle_does_not_claim_genuine_retest():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["last_touch_at"]="2026-10-15T07:36:00Z"
    out=audit(r)
    assert out["last_touch_closed_candle_check"]["status"]=="NO_MATCHING_CLOSED_TF_CANDLE"


def test_original_bs_producer_does_not_become_tv_source_certification():
    out=audit()
    assert out["tradingview_pine_export_parity"]=="NOT_VERIFIED_NO_TV_EXPORT_RECEIPT"
    assert classify_pattern(7,15,5,15,2) is None
    assert out["does_not_rewrite"]==["READY","WAIT","SKIP","SL","TP","PAPER","TELEGRAM","BE","LIVE"]


def test_can_only_be_run_on_exact_immutable_ready_record():
    r=record()
    r["plan"]["generation_id"]="wrong"
    with pytest.raises(ValueError,match="READY_SOURCE_ID_MISMATCH"):
        audit(r)


def test_four_s8_and_thirty_s9_actual_records_only():
    assert PATH.exists()
    doc=load_split_acceptance_receipt(PATH)
    assert doc["model"]==MODEL
    assert doc["cohort"]==34
    assert doc["counts_by_original_source_state"]=={
        "BREAKOUT_RETEST_ACCEPTED":21,
        "SHALLOW_BREAKOUT_HOLD_ACCEPTED":10,
        "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT":3
    }
    assert doc["counts_by_candle_touch_corroboration"]=={
        "CLOSED_CANDLE_ZONE_INTERSECTION_CORROBORATED":21,
        "NO_LAST_TOUCH_TIMESTAMP":10,
        "NO_ACCEPTED_SUPPORT_ZONE":3,
    }
    assert doc["no_forward_outcome_data_loaded"] is True
    rows=doc["rows"]
    assert len(rows)==34
    assert len({r["signal_id"] for r in rows})==34
    for x in rows:
        assert "reason" not in x, x
        assert x["source_policy"]
        assert datetime.fromisoformat(x["original_source_observed_at"])<=datetime.fromisoformat(x["ready_at"])
        assert x["bos_choch_candle_producer_parity"].startswith("NOT_VERIFIED")


def test_safety_no_ready_sl_paper_live_mutation():
    for k in ("ready_mutation","paper_mutation","telegram_mutation","be_mutation",
              "live_order_change","stop_widening","canonical_setup_overwrite",
              "original_event_label_overwrite","hindsight_outcome_join",
              "tv_export_parity_certified"):
        assert SAFETY[k] is False




def test_real_source_retest_can_use_composite_method():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["method"]="PIVOT+ROLE_REVERSAL"
    out=audit(r)
    assert out["source_claim_accepted_retest"] is True
    assert out["accepted_support_provenance"]["method"]=="PIVOT+ROLE_REVERSAL"


def test_retest_without_maturity_is_not_shallow_retest():
    r=record()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["maturity_pass"]=False
    with pytest.raises(ValueError,match="RETEST_CLAIM_REQUIRES_MATURE_SUPPORT"):
        audit(r)

def test_independent_receipt_sha_guard(tmp_path):
    from shutil import copyfile
    manifest=json.loads(PATH.read_text())
    copyfile(PATH,tmp_path/PATH.name)
    for part in manifest["part_files"]:
        copyfile(PATH.parent/part["file"],tmp_path/part["file"])
    (tmp_path/manifest["part_files"][0]["file"]).write_text("altered")
    with pytest.raises(ValueError,match="RECEIPT_SHA256_MISMATCH"):
        load_split_acceptance_receipt(tmp_path/PATH.name)


def test_accepted_support_must_be_known_by_original_gate_observation():
    r=record()
    gate=r["plan"]["qualification"]["active_resistance_gate"]
    gate["market_data_as_of"]="2026-10-15T00:00:00Z"
    with pytest.raises(ValueError,match="ZONE_NOT_AVAILABLE_AT_SOURCE_GATE_OBSERVATION"):
        audit(r)
