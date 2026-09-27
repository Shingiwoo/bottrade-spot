from __future__ import annotations
import importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_a3_2_expected_move_calibration_v1.py"
s=importlib.util.spec_from_file_location("a32",P)
assert s and s.loader
M=importlib.util.module_from_spec(s);sys.modules[s.name]=M;s.loader.exec_module(M)

def test_support_tiers_are_conservative():
    assert M.support_tier({"development":30,"validation":30,"holdout":10,"oos":5})=="STRONG"
    assert M.support_tier({"development":10,"validation":20,"holdout":5,"oos":2})=="MODERATE"
    assert M.support_tier({"development":9,"validation":50,"holdout":50,"oos":50})=="INSUFFICIENT"

def test_lane_horizon_contract_matches_a1_f2():
    assert M.LANE_HORIZON=={"FAST":"6h","MEDIUM":"48h","SWING":"7d"}

def test_calibration_has_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"

def test_gate_detects_large_degradation():
    dev={"n":50,"mfe_pct":{"p50":10},"minimum_edge_hit_rate_pct":70}
    bad={"n":50,"mfe_pct":{"p50":4},"minimum_edge_hit_rate_pct":20}
    assert M.gate(dev,bad,"validation")["pass"] is False

def test_gate_accepts_stable_distribution():
    dev={"n":50,"mfe_pct":{"p50":10},"minimum_edge_hit_rate_pct":50}
    ok={"n":50,"mfe_pct":{"p50":9},"minimum_edge_hit_rate_pct":45}
    assert M.gate(dev,ok,"validation")["pass"] is True


def test_forward_annotation_join_rejects_future_evidence(tmp_path):
    import json
    f=[{
      "identity":{"signal_id":"S","opportunity_id":"O","generation_id":"G","plan_hash":"P"},
      "decision":{"lane":"FAST","ready_at":"2026-09-24T02:44:10Z"},
    }]
    feed={"signals":[{
      "signal_id":"S","opportunity_id":"O","generation_id":"G","plan_hash":"P",
      "plan":{"research_annotations":{"strategy_profile":{
        "status":"AVAILABLE_EXACT_IDENTITY","used_for_decision":False,
        "lane":"FAST","strategy_id":"PULLBACK","profile_id":"PULLBACK_EXPANSION",
        "evidence_as_of":"2026-09-24T02:45:00Z"
      }}}
    }]}
    p=tmp_path/"feed.json"; p.write_text(json.dumps(feed))
    enriched,audit=M.enrich_forward_exact(f,p)
    assert enriched==[]
    assert audit["invalid_count"]==1
    assert audit["exact_join_complete"] is False


def test_forward_annotation_exact_identity_join_accepts_causal_annotation(tmp_path):
    import json
    f=[{
      "identity":{"signal_id":"S","opportunity_id":"O","generation_id":"G","plan_hash":"P","symbol":"XUSDT"},
      "decision":{"lane":"FAST","ready_at":"2026-09-24T02:44:10Z"},
    }]
    feed={"signals":[{
      "signal_id":"S","opportunity_id":"O","generation_id":"G","plan_hash":"P",
      "plan":{"research_annotations":{"strategy_profile":{
        "status":"AVAILABLE_EXACT_IDENTITY","used_for_decision":False,
        "lane":"FAST","strategy_id":"PULLBACK","profile_id":"PULLBACK_EXPANSION",
        "evidence_as_of":"2026-09-24T02:43:00Z"
      }}}
    }]}
    p=tmp_path/"feed.json"; p.write_text(json.dumps(feed))
    enriched,audit=M.enrich_forward_exact(f,p)
    assert len(enriched)==1
    assert audit["exact_join_complete"] is True
    assert enriched[0]["_a3_2_forward_annotation"]["strategy"]=="PULLBACK"

def test_supported_phases_include_phase_b():
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}


def test_phase_b_contract_accepts_real_h6_h7_if_present():
    h6=Path("/mnt/spot/ext/research/spot_v4_h6_phase_b_40_v1")
    h7=Path("/mnt/spot/ext/research/spot_v4_h7_phase_b_40_v1")
    if not (h6/"dataset.jsonl").exists() or not (h7/"runner_summary.json").exists():
        return
    c=M.load_phase_contract(
        phase=M.PHASE_B,
        h6_path=h6/"dataset.jsonl",
        h6_manifest_path=h6/"manifest.json",
        h7_summary_path=h7/"runner_summary.json",
        assign_path=h7/"core"/"assignment.jsonl",
        forward_path=h7/"core"/"forward_a2_snapshot.jsonl",
    )
    assert c["phase"]=="PHASE_B_TOTAL40"
    assert c["historical_rows"]==2140
    assert c["forward_rows"]==288
    assert c["h6_manifest_sha256"]=="5ba7224a68eb17ddc0c4ae8b0eb4bbdbaca4ea390ba2550fb401224c3593da22"
    assert c["h7_summary_sha256"]=="48f910686bbdf4f959722ad40a962b56236f2f4ff092eba096f3de63164de3a0"


def test_phase_a_contract_remains_legacy_without_extra_manifests(tmp_path):
    h6=tmp_path/"h6.jsonl"; h6.write_text("{}\n")
    a=tmp_path/"assignment.jsonl"; a.write_text("{}\n")
    f=tmp_path/"forward.jsonl"; f.write_text("{}\n")
    c=M.load_phase_contract(
        phase=M.PHASE_A,
        h6_path=h6,
        h6_manifest_path=None,
        h7_summary_path=None,
        assign_path=a,
        forward_path=f,
    )
    assert c["phase"]=="PHASE_A_TOP10"
    assert c["h6_manifest_sha256"] is None
    assert c["h7_summary_sha256"] is None

def test_phase_b_requires_oos_gate_for_calibrated_distribution():
    good={"pass":True}
    bad={"pass":False}
    assert M.distribution_status_for_phase(
        tier="STRONG",validation_gate=good,holdout_gate=good,oos_gate=bad,phase=M.PHASE_B
    )=="HISTORICALLY_CALIBRATED_OOS_FAIL"


def test_phase_a_preserves_legacy_no_oos_requirement():
    good={"pass":True}
    bad={"pass":False}
    assert M.distribution_status_for_phase(
        tier="STRONG",validation_gate=good,holdout_gate=good,oos_gate=bad,phase=M.PHASE_A
    )=="HOLDOUT_VALIDATED_STRONG"

