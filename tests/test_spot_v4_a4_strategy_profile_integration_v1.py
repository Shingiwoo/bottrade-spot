from __future__ import annotations
import importlib.util,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_a4_strategy_profile_integration_v1.py"
s=importlib.util.spec_from_file_location("a4",P)
assert s and s.loader
M=importlib.util.module_from_spec(s);sys.modules[s.name]=M;s.loader.exec_module(M)

def signal_fixture(status="AVAILABLE_EXACT_IDENTITY", evidence="2026-09-24T00:59:00Z"):
    return {
      "signal_id":"S","opportunity_id":"O","generation_id":"G","plan_hash":"P","symbol":"XUSDT",
      "canonical_ready":True,"decision_at":"2026-09-24T01:00:00Z",
      "plan":{
        "canonical_ready":True,"immutable":True,"opportunity_id":"O","generation_id":"G",
        "lane":"FAST","decision_at":"2026-09-24T01:00:00Z",
        "research_annotations":{"strategy_profile":{
          "status":status,"used_for_decision":False,"lane":"FAST",
          "strategy_id":"PULLBACK","profile_id":"PULLBACK_EXPANSION",
          "evidence_as_of":evidence,
        }}
      }
    }

def test_exact_annotation_requires_causal_boundary():
    x=M.validate_annotation(signal_fixture())
    assert x["usable"] is True
    x=M.validate_annotation(signal_fixture(evidence="2026-09-24T01:01:00Z"))
    assert x["usable"] is False

def test_unverified_annotation_fails_closed():
    x=M.validate_annotation(signal_fixture(status="IGNORED_UNVERIFIED"))
    assert x["usable"] is False
    assert x["strategy"] is None and x["profile"] is None

def test_below_floor_distribution_never_becomes_tradable_case_contract():
    cal={
      "case_contract_status":"CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR",
      "distribution_status":"FORWARD_MONITORED_STRONG","support_tier":"STRONG",
      "expected_window":"0-6H","endpoint_horizon":"6h","development_distribution":{"mfe_pct":{"p50":2,"p75":3,"p90":6}},
      "forward_exact_monitor":{}
    }
    x=M.select_expected_move(calibration=cal,f2=None,expected_window="0-6H")
    assert x["tradable_case_contract_usable"] is False
    assert x["research_cases_pct"] is None

def test_insufficient_cell_can_use_f2_only_as_precalibration_fallback():
    cal={"case_contract_status":"NO_CALIBRATED_CASE_CONTRACT","distribution_status":"PRECALIBRATION_INSUFFICIENT_SUPPORT","support_tier":"INSUFFICIENT","expected_window":"0-6H","endpoint_horizon":"6h","development_distribution":{},"forward_exact_monitor":{}}
    f2={"base_case_pct":4,"primary_case_pct":8,"stretch_case_pct":12,"expected_move_sha256":"a"*64,"magnitude_candidates":["NORMAL"],"continuation_capacity":{"state":"MIXED"}}
    x=M.select_expected_move(calibration=cal,f2=f2,expected_window="0-6H")
    assert x["selection_status"]=="PRECALIBRATION_ROW_LOCAL_FALLBACK"
    assert x["tradable_case_contract_usable"] is False

def test_a4_has_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"


def test_target_distribution_band_only_uses_supplied_calibrated_distribution():
    d={"mfe_pct":{"p50":3.0,"p75":5.0,"p90":8.0}}
    assert M.target_distribution_band(4.0,d)=="P50_TO_P75"
    assert M.target_distribution_band(4.0,None) is None

def test_supported_phases_include_phase_b():
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}


def test_phase_b_a32_contract_accepts_real_artifact_if_present():
    d=Path("/mnt/spot/ext/research/spot_v4_a3_2_phase_b_40_v1")
    if not (d/"cell_calibration.jsonl").exists() or not (d/"manifest.json").exists():
        return
    c=M.load_a32_contract(
        phase=M.PHASE_B,
        a32_path=d/"cell_calibration.jsonl",
        a32_manifest_path=d/"manifest.json",
    )
    assert c["phase"]=="PHASE_B_TOTAL40"
    assert c["a3_2_cell_count"]==9
    assert c["a3_2_manifest_sha256"]=="256dabb4aee3b74961535f8ae93beb7a06ee344e435686b15b1f22db731ed7ea"


def test_phase_a_a32_contract_remains_legacy_without_manifest(tmp_path):
    p=tmp_path/"a32.jsonl"; p.write_text("{}\n")
    c=M.load_a32_contract(phase=M.PHASE_A,a32_path=p,a32_manifest_path=None)
    assert c["phase"]=="PHASE_A_TOP10"
    assert c["a3_2_manifest_sha256"] is None


def test_oos_failed_cell_can_only_use_precalibration_f2_fallback():
    cal={
      "case_contract_status":"NO_CALIBRATED_CASE_CONTRACT",
      "distribution_status":"HISTORICALLY_CALIBRATED_OOS_FAIL",
      "support_tier":"STRONG",
      "expected_window":"0-6H","endpoint_horizon":"6h",
      "development_distribution":{},"forward_exact_monitor":{}
    }
    f2={"base_case_pct":4,"primary_case_pct":8,"stretch_case_pct":12,"expected_move_sha256":"a"*64}
    x=M.select_expected_move(calibration=cal,f2=f2,expected_window="0-6H")
    assert x["selection_status"]=="PRECALIBRATION_ROW_LOCAL_FALLBACK"
    assert x["fallback_reason"]=="A3_2_OOS_FAIL"
    assert x["tradable_case_contract_usable"] is False


def test_research_ready_case_stays_non_tradable():
    cal={
      "case_contract_status":"CALIBRATED_CASE_CONTRACT_READY_RESEARCH",
      "distribution_status":"HOLDOUT_VALIDATED_STRONG",
      "support_tier":"STRONG",
      "expected_window":"~1-2D","endpoint_horizon":"48h",
      "development_distribution":{"mfe_pct":{"p50":5.5,"p75":10.9,"p90":18.2}},
      "forward_exact_monitor":{},
      "calibrated_cases_pct":{"base":5.5,"primary":10.9,"stretch":18.2},
    }
    x=M.select_expected_move(calibration=cal,f2=None,expected_window="~1-2D")
    assert x["selection_status"]=="CALIBRATED_CASES_RESEARCH_READY_NOT_PROMOTED"
    assert x["tradable_case_contract_usable"] is False
    assert x["promotion_allowed"] is False

