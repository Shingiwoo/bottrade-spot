from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
from shutil import copyfile

import pytest

from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt
from research.bs_r7_base_quality_audit import (
    MODEL, SAFETY, EXPECTED_HYPOTHESES,
    evidence_quality_summary,load_and_verify_r7,
)

ROOT=Path(__file__).resolve().parents[1]
R5=ROOT/"research/fixtures/bs_entry_sl_support_demand_base_r5_20261019.json"
R6=ROOT/"research/fixtures/bs_r6_base_departure_four_original_ready_20261019.json"
R7=ROOT/"research/fixtures/bs_r7_original34_base_departure_index_20261019.json"

@pytest.fixture(scope="module")
def packet():
    old=load_split_r5_receipt(R5)
    return load_and_verify_r7(R7,old["rows"])

def copy_packet(tmp_path):
    doc=json.loads(R7.read_text())
    copyfile(R7,tmp_path/R7.name)
    for part in doc["part_files"]:
        copyfile(R7.parent/part["file"],tmp_path/part["file"])
    return tmp_path/R7.name

def test_34_exact_source_frozen_before_outcome(packet):
    assert packet["model"]==MODEL
    assert packet["cohort_size"]==34
    assert packet["not_independent_outcome_blind_holdout"] is True
    assert packet["no_trade_outcomes_accessed"] is True
    assert packet["demand_not_certified"] is True
    assert packet["no_production_mutations"] is True
    assert packet["locked_r5_index_sha256"]==sha256(R5.read_bytes()).hexdigest()
    assert packet["preexisting_four_r6_index_sha256"]==sha256(R6.read_bytes()).hexdigest()
    assert packet["source_drift_from_original_r6_four"]==[]

def test_preexisting_four_real_source_sha_and_selection_reproduced(packet):
    r6=json.loads(R6.read_text())
    recent={r["signal_id"]:r for r in packet["rows"]}
    mid="HYPOTHESIS_MID_UNCALIBRATED"
    for old in r6["rows"]:
        newer=recent[old["signal_id"]]
        for tf in ("5m","1m"):
            assert newer["source"][tf]["raw_public_response_sha256"]==old["closed_market_source"][tf]["raw_public_response_sha256"]
        a,b=newer["profiles"][mid],old["hypotheses"][mid]
        assert a["candidate_tf"]==b["candidate_tf"]
        assert a["minutes_since_candidate_evidence_at_t0"]==b["minutes_since_candidate_evidence_at_t0"]
        assert a["entry_position_vs_base"]==b["entry_position_vs_base"]
        assert a["sl_position_vs_base"]==b["sl_position_vs_base"]

def test_sensitive_profile_counts_not_optimized_to_winner_lookback(packet):
    q=evidence_quality_summary(packet["rows"])
    assert set(q)==set(EXPECTED_HYPOTHESES)
    assert [q[n]["possible_departure_candidate_count"] for n in EXPECTED_HYPOTHESES]==[22,32,33]
    assert [q[n]["candidate_without_departure_count"] for n in EXPECTED_HYPOTHESES]==[2,1,1]
    assert [q[n]["no_base_evidence_count"] for n in EXPECTED_HYPOTHESES]==[10,1,0]
    assert all(v["demand_certified_count"]==0 for v in q.values())

def test_original_bs_support_agreement_is_not_demand_certification(packet):
    q=evidence_quality_summary(packet["rows"])
    mid=q["HYPOTHESIS_MID_UNCALIBRATED"]
    assert (mid["source_support_overlap_yes"],mid["source_support_overlap_no"],mid["source_support_not_provided"])==(9,21,3)
    assert mid["source_support_overlap_with_entry_above_stop_below"]==5
    assert mid["entry_sl_entire_base_spanned_count"]==17
    assert mid["original_stop_inside_candidate_base_count"]==2
    assert mid["demand_certified_count"]==0

def test_negative_real_member_was_not_forced_to_have_base(packet):
    m="HYPOTHESIS_MID_UNCALIBRATED"
    x=[r for r in packet["rows"] if r["profiles"][m]["demand_zone_status"]=="NOT_ESTABLISHED_NO_CLOSED_CANDIDATE"]
    assert len(x)==1
    assert x[0]["symbol"]=="PDDBUSDT"
    assert x[0]["profiles"][m]["base"] is None
    assert x[0]["profiles"][m]["candidate_tf"] is None

def test_real_invalidated_prior_departures_logged_not_auto_promoted(packet):
    q=evidence_quality_summary(packet["rows"])
    assert q["HYPOTHESIS_MID_UNCALIBRATED"]["historical_invalidated_candidates_observed"]==30
    assert q["HYPOTHESIS_MID_UNCALIBRATED"]["symbols_with_historical_invalidation_evidence"]==13
    assert q["HYPOTHESIS_WIDE_UNCALIBRATED"]["historical_invalidated_candidates_observed"]==40

def test_candidate_age_is_continuous_not_arbitrary_expiry_veto(packet):
    q=evidence_quality_summary(packet["rows"])
    v=q["HYPOTHESIS_MID_UNCALIBRATED"]
    assert v["median_candidate_age_at_ready_min"]==pytest.approx(27.60083)
    assert v["candidate_age_over_60m_observations"]==5
    assert v["trade_veto_from_missing_base_count"]==0

def test_stop_not_changed_and_no_new_admission(packet):
    assert all(not r["original_sl_modified"] and not r["demand_flow_certified"]
               for r in packet["rows"])
    for key in ("ready_mutation","stop_widening","paper_mutation","telegram_mutation",
                "be_mutation","live_order_change","no_base_trade_veto",
                "demand_flow_certified","classification_from_outcome",
                "new_entry_admission"):
        assert SAFETY[key] is False

def test_tampered_source_part_digest_fails(tmp_path):
    p=copy_packet(tmp_path)
    part=json.loads(p.read_text())["part_files"][0]["file"]
    (tmp_path/part).write_text("x")
    with pytest.raises(ValueError,match="R7_SOURCE_PART_SHA256_MISMATCH"):
        load_and_verify_r7(p,load_split_r5_receipt(R5)["rows"])

def test_future_base_cannot_leak_into_T0_without_rehash(tmp_path):
    p=copy_packet(tmp_path)
    d=json.loads(p.read_text())
    part=tmp_path/d["part_files"][0]["file"]
    content=json.loads(part.read_text())
    target=next(x for x in content["rows"] if x["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]["base"])
    target["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]["base"]["base_end_at"]="2029-01-01T00:00:00+00:00"
    raw=(json.dumps(content,indent=2)+"\n").encode()
    part.write_bytes(raw)
    d["part_files"][0]["sha256"]=sha256(raw).hexdigest()
    p.write_text(json.dumps(d,indent=2)+"\n")
    with pytest.raises(ValueError,match="R7_FUTURE_BASE_OR_DEPARTURE"):
        load_and_verify_r7(p,load_split_r5_receipt(R5)["rows"])

def test_corrupted_original_stop_is_provenance_error_even_with_updated_digest(tmp_path):
    p=copy_packet(tmp_path)
    index=json.loads(p.read_text())
    pp=tmp_path/index["part_files"][0]["file"]
    part=json.loads(pp.read_text())
    part["rows"][0]["original_execution_sl"]="0.000000001"
    b=(json.dumps(part,indent=2)+"\n").encode()
    pp.write_bytes(b)
    index["part_files"][0]["sha256"]=sha256(b).hexdigest()
    p.write_text(json.dumps(index,indent=2)+"\n")
    with pytest.raises(ValueError,match="R7_ORIGINAL_PLAN_ID_OR_LEVEL_CHANGED"):
        load_and_verify_r7(p,load_split_r5_receipt(R5)["rows"])

def test_report_excludes_missing_source_rows_instead_of_fabricating_34(tmp_path):
    p=copy_packet(tmp_path)
    index=json.loads(p.read_text())
    pp=tmp_path/index["part_files"][1]["file"]
    part=json.loads(pp.read_text())
    part["rows"].pop()
    b=(json.dumps(part,indent=2)+"\n").encode()
    pp.write_bytes(b)
    index["part_files"][1]["row_count"]=16
    index["part_files"][1]["sha256"]=sha256(b).hexdigest()
    p.write_text(json.dumps(index,indent=2)+"\n")
    with pytest.raises(ValueError,match="R7_SOURCE_PART_ORDER_OR_LENGTH_INVALID"):
        load_and_verify_r7(p,load_split_r5_receipt(R5)["rows"])

def test_historical_outcomes_not_required_for_replay_validation(packet):
    assert all("first_hit" not in str(r).lower() and "realized_pnl" not in str(r).lower()
               for r in packet["rows"])
    assert all(v["certified_demand_flow"] is False and v["trade_ready_action"]=="NONE"
               for r in packet["rows"] for v in r["profiles"].values())
