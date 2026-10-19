from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path

import pandas as pd
import pytest

from research.bs_real_market_structure_t0_replay_r1 import (
    MODEL, SAFETY, PROFILES, asof_frame, original_zone_receipt, replay_ready_at_t0,
    load_split_receipt,
)

HERE=Path(__file__).resolve().parents[1]
RECEIPT=HERE/"research/fixtures/bs_t0_real_market_structure_replay_r1_20261019.json"


def candles(tf="15m", n=95, start="2026-10-14T00:00:00Z"):
    step=900000 if tf=="15m" else 300000
    t=int(pd.Timestamp(start).timestamp()*1000)
    arr=[]
    for i in range(n):
        v=10.+(i%13)*.08
        arr.append([t+i*step,str(v),str(v+.3),str(v-.2),str(v+.01),"100",
                    t+(i+1)*step-1,"100",1,"0","0","0"])
    return arr


def frozen(symbol="ALTUSDT",ready="2026-10-15T23:59:59.999Z"):
    return {
        "symbol":symbol,"signal_id":"BSP-FIXTURE","generation_id":"UG-FIXTURE",
        "opportunity_id":"UO-FIXTURE","ready_at":ready,
        "plan_hash":"HASH-FIXTURE","immutable":True,"canonical_ready":True,
        "plan_status":"CANONICAL_READY","lane":"FAST",
        "plan":{
            "signal_id":"BSP-FIXTURE","generation_id":"UG-FIXTURE",
            "opportunity_id":"UO-FIXTURE",
            "entry_plan":{"execution_mode":"NORMAL_RETEST","entry_reference":10.},
            "targets":[{"level":1,"price":10.5}],
            "market_context":{"macro_regime":"BTC_NEUTRAL_USDTD_FALLING"},
            "qualification":{"active_resistance_gate":{
                "market_data_as_of":"2026-10-15T22:00:00Z",
                "policy":"BS_ATR_ZONE_RESEARCH_FIXTURE",
                "nearest_resistance":{
                    "bottom":10.2,"top":10.3,
                    "state":"ACTIVE","available_at":"2026-10-15T21:00:00Z"
                },
                "accepted_support":{
                    "bottom":9.8,"top":9.9,
                    "state":"ACTIVE","available_at":"2026-10-15T20:00:00Z"
                },
            }},
        },
    }


def test_public_spot_raw_bars_are_cutoff_closed_not_forming():
    raw=candles()
    cutoff=pd.Timestamp(raw[75][6],unit="ms",tz="UTC").isoformat()
    frame=asof_frame(raw,timeframe="15m",decision_cutoff=cutoff,generation_id="UG-FIXTURE")
    assert len(frame)==76
    assert frame.iloc[-1]["close_time"]==pd.Timestamp(raw[75][6],unit="ms",tz="UTC")
    raw[90][2]="999999"
    earlier=asof_frame(raw,timeframe="15m",decision_cutoff=cutoff,generation_id="UG-FIXTURE")
    assert frame.equals(earlier)


def test_gapped_klines_fail_closed():
    raw=candles()
    raw.pop(12)
    with pytest.raises(ValueError,match="KLINE_GAP_REQUIRES_FAIL_CLOSED"):
        asof_frame(raw,timeframe="15m",decision_cutoff="2026-10-17T00:00:00Z",generation_id="UG-FIXTURE")


def test_unclosed_before_ready_cannot_be_used_for_swing_labels():
    raw=candles()
    cutoff=pd.Timestamp(raw[80][0]+1,unit="ms",tz="UTC").isoformat()
    out=asof_frame(raw,timeframe="15m",decision_cutoff=cutoff,generation_id="UG-FIXTURE")
    assert out.iloc[-1]["close_time"] < pd.Timestamp(cutoff)


def test_original_zone_envelope_origin_causal_and_never_invented():
    rec=frozen()
    zone,state=original_zone_receipt(rec)
    assert state=="ORIGINAL_BS_ACTIVE_ZONE_CAUSAL_ASOF"
    assert zone["nearest_support"]["bottom"]==9.8
    assert zone["nearest_resistance"]["bottom"]==10.2
    assert zone["generation_id"]=="UG-FIXTURE"
    del rec["plan"]["qualification"]["active_resistance_gate"]["nearest_resistance"]
    z,_=original_zone_receipt(rec)
    assert "nearest_resistance" not in z


def test_post_ready_bs_zone_fails():
    r=frozen()
    r["plan"]["qualification"]["active_resistance_gate"]["market_data_as_of"]="2026-10-17T00:00:00Z"
    z,status=original_zone_receipt(r)
    assert z is None
    assert status=="ORIGINAL_ZONE_OBSERVED_AFTER_READY"


def test_future_origin_zone_does_not_silently_become_support():
    r=frozen()
    r["plan"]["qualification"]["active_resistance_gate"]["accepted_support"]["available_at"]="2026-10-17T00:00:00Z"
    z,status=original_zone_receipt(r)
    assert z is None
    assert status=="BS_ZONE_SOURCE_FUTURE_AT_READY"


def test_unproven_signal_identity_rejected():
    r=frozen()
    r["plan"]["generation_id"]="wrong"
    with pytest.raises(ValueError,match="ORIGINAL_READY_PLAN_LINK_BROKEN"):
        replay_ready_at_t0(r,candles(),candles("5m",300))


def test_provenance_replay_result_not_ready_gate():
    r=frozen()
    raw15=candles("15m",200)
    raw5=candles("5m",360)
    replay=replay_ready_at_t0(r,raw15,raw5)
    assert replay["authority"]=="RESEARCH_ONLY"
    assert replay["canonical_entry_requalification"]=="NOT_PERFORMED"
    assert replay["s7_bos_choch_event_status"]=="NOT_RECONSTRUCTED_NO_CAUSAL_EVENT_RECEIPTS"
    assert replay["s4_early_parent_source_status"]=="NOT_RECONSTRUCTED_NO_CANONICAL_PARENT_EVENT_RECEIPTS"
    assert replay["hhll_parity_status"]!="TV_EXPORT_CERTIFIED"
    assert set(replay["profiles"])=={p.profile_id for p in PROFILES}


def test_outcome_receipt_never_input_to_replay():
    r=frozen()
    bars15,bars5=candles("15m",200),candles("5m",360)
    baseline=replay_ready_at_t0(r,bars15,bars5)
    r["future_outcome_label"]="SL_FIRST"  # never consulted
    again=replay_ready_at_t0(r,bars15,bars5)
    assert baseline==again


def test_no_authority_on_unsupported_real_market_category():
    assert all(p.profile_id.startswith("EXPERIMENTAL_") for p in PROFILES)
    for key in ("ready_mutation","paper_mutation","telegram_mutation","be_mutation",
                "live_order_change","stop_widening","outcome_access",
                "entry_requalification","calibration_from_outcome"):
        assert SAFETY[key] is False


def test_exact_four_and_thirty_saved_receipt_has_only_asof_market():
    assert RECEIPT.exists(), "As-of market receipt must be saved before QA"
    x=load_split_receipt(RECEIPT)
    assert x["model"]==MODEL
    assert x["no_post_ready_outcomes_read"] is True
    assert len(x["rows"])==34
    assert len({z["signal_id"] for z in x["rows"]})==34
    assert all(z.get("status")!="REPLAY_UNAVAILABLE" for z in x["rows"])
    for z in x["rows"]:
        cutoff=pd.Timestamp(z["ready_at"])
        assert pd.Timestamp(z["last_15m_closed_at"])<=cutoff
        assert pd.Timestamp(z["last_5m_closed_at"])<=cutoff
        assert all(profile["regime"] in (
            "UNKNOWN","HORIZONTAL_RANGE","ASCENDING_CHANNEL","DESCENDING_CHANNEL",
            "ASCENDING_TREND","DESCENDING_TREND",
            "ASCENDING_TRIANGLE","DESCENDING_TRIANGLE","SYMMETRICAL_COMPRESSION",
            "EXPANDING_STRUCTURE","TRANSITION",
        ) for profile in z["profiles"].values())
        assert z["canonical_entry_requalification"]=="NOT_PERFORMED"
        assert z["s7_bos_choch_event_status"].startswith("NOT_RECONSTRUCTED_")



def test_real_market_profiles_are_sensitivity_not_final_labels():
    from collections import Counter
    rows=load_split_receipt(RECEIPT)["rows"]
    tight="EXPERIMENTAL_R1_TIGHT_NOT_CALIBRATED"
    middle="EXPERIMENTAL_R1_MID_NOT_CALIBRATED"
    wide="EXPERIMENTAL_R1_WIDE_NOT_CALIBRATED"
    assert Counter(r["profiles"][tight]["regime"] for r in rows)["UNKNOWN"]==31
    assert Counter(r["profiles"][middle]["regime"] for r in rows)["UNKNOWN"]==24
    assert Counter(r["profiles"][wide]["regime"] for r in rows)["UNKNOWN"]==19
    assert sum(r["profile_consensus"] for r in rows)==22


def test_real_market_original_bs_zone_causes_no_automatic_entry():
    from collections import Counter
    rows=load_split_receipt(RECEIPT)["rows"]
    assert all(r["bs_active_zone_source_status"]=="ORIGINAL_BS_ACTIVE_ZONE_CAUSAL_ASOF" for r in rows)
    assert all(r["s7_location"] is not None for r in rows)
    locations=Counter(r["s7_location"]["state"] for r in rows)
    assert locations["AT_RESISTANCE"]==13
    assert sum(r["s7_location"]["tp1_barrier_diagnostic"]==
               "TP1_BEYOND_NEAREST_RESISTANCE_NEEDS_ACCEPTANCE_EVIDENCE" for r in rows)==29
    assert all(r["s7_location"]["setup_family_observed"] is None for r in rows)
    assert all(r["s7_location"]["event_receipt_count"]==0 for r in rows)


def test_real_market_replay_uses_exact_s8_and_s9_ids_not_hindsight_join():
    evidence=load_split_receipt(RECEIPT)
    manifest=json.loads((HERE/"research/fixtures/bs_s9_preregistered_holdout_20261019.json").read_text())
    expected={r["signal_id"] for r in manifest["signals"]} | {
        "BSP-47384c0a662558797f5c88c8","BSP-d300b5f8c744c2858d2b5b99",
        "BSP-a5d12c5d728e2790c3c5620d","BSP-a8463610be2db89b46e48f7b",
    }
    assert {r["signal_id"] for r in evidence["rows"]}==expected
    assert evidence["s9_preregistered_cohort_sha256"]==__import__("hashlib").sha256(
        (HERE/"research/fixtures/bs_s9_preregistered_holdout_20261019.json").read_bytes()).hexdigest()
    assert all(len(r["15m_raw_kline_sha256"])==64 and len(r["5m_raw_kline_sha256"])==64 for r in evidence["rows"])

def test_split_receipt_digest_guard_catches_untrusted_changes(tmp_path):
    from shutil import copyfile
    original=json.loads(RECEIPT.read_text())
    for part in original["part_files"]:
        copyfile(RECEIPT.parent/part["file"],tmp_path/part["file"])
    copyfile(RECEIPT,tmp_path/RECEIPT.name)
    src=tmp_path/original["part_files"][0]["file"]
    src.write_text(src.read_text().replace("RESEARCH_ONLY","TAMPERED",1))
    with pytest.raises(ValueError,match="RECEIPT_PART_DIGEST_MISMATCH"):
        load_split_receipt(tmp_path/RECEIPT.name)
