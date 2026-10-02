from datetime import UTC, datetime

from screener_v33.spot_v4.p3_expected_move_capture_alignment_v1 import build_alignment


def a4():
    return {
        "signal_id":"BSP-1","symbol":"AAAUSDT","decision_at":"2026-10-02T00:00:00Z",
        "signal_plan_hash":"PH-1","r41_registration_sha256":"REG-1",
        "identity":{"signal_id":"BSP-1","opportunity_id":"UO-1","generation_id":"UG-1","generation_instance_id":"GI-1","market_context_id":"MC-1","entry_plan_id":"EP-1"},
        "strategy_profile":{"owner_cell":"FAST_PULLBACK","owner_lane":"FAST","origin_primary_strategy":"PULLBACK","profile_id":"PULLBACK_EXPANSION"},
        "expected_move":{"selection_status":"EXACT_CELL_CASE_CONTRACT_RESEARCH_ONLY","calibrated_cases_pct":{"base":4.0,"primary":4.0,"stretch":6.0}},
    }


def reg():
    return {
        "signal_id":"BSP-1","signal_plan_hash":"PH-1","registration_sha256":"REG-1",
        "targets":[
            {"level":1,"return_pct":4.2},
            {"level":2,"return_pct":8.0},
            {"level":3,"return_pct":12.0},
        ],
    }


def ev(mfe=5.0,state="MATURE_COMPLETE",complete=True):
    return {
        "identity":{"signal_id":"BSP-1","signal_plan_hash":"PH-1"},
        "first_edge":{"outcome":"TP1_FIRST"},
        "target_depth":{"highest_tp_hit":1,"highest_target_return_pct":4.2,"target_leader":"TP1"},
        "multi_horizon":{"a2_status":"A2_EXACT_IDENTITY_PASS","horizons":{"6h":{"state":state,"data_complete":complete,"mfe_pct":mfe,"mae_pct":-1.0,"close_return_pct":2.0,"coverage_ratio":1.0}}},
    }


def test_fast_exact_alignment_and_target_tiers():
    out=build_alignment(a4_rows=[a4()],registrations=[reg()],evaluations=[ev()],evaluated_at=datetime(2026,10,2,tzinfo=UTC))
    assert out["summary"]["status"]=="PASS_P3_CAPTURE_ALIGNMENT"
    row=out["rows"][0]
    assert row["expected_move_alignment"]["status"]=="PRIMARY_MEETS_LANE_FLOOR"
    assert row["active_target_path_alignment"]["covers_lane_floor"] is True
    assert row["active_target_path_alignment"]["target_tiers"][0]["expected_move_tier"]=="WITHIN_STRETCH"
    assert row["realized_research_observation"]["primary_case_hit"] is True
    assert row["research_status"]=="PRIMARY_CASE_OBSERVED_HIT"


def test_medium_primary_below_lane_floor_is_explicit():
    x=a4()
    x["strategy_profile"]={"owner_cell":"MEDIUM_PULLBACK","owner_lane":"MEDIUM","origin_primary_strategy":"PULLBACK","profile_id":"PULLBACK_EXPANSION"}
    x["expected_move"]["calibrated_cases_pct"]={"base":4.8,"primary":9.7,"stretch":21.6}
    r=reg();r["targets"]=[{"level":1,"return_pct":4.5},{"level":5,"return_pct":23.0}]
    e=ev();e["multi_horizon"]["horizons"]={"48h":{"state":"MATURE_COMPLETE","data_complete":True,"mfe_pct":10.0,"mae_pct":-2.0,"close_return_pct":1.0,"coverage_ratio":1.0}}
    out=build_alignment(a4_rows=[x],registrations=[r],evaluations=[e])
    row=out["rows"][0]
    assert row["expected_move_alignment"]["status"]=="ONLY_STRETCH_MEETS_LANE_FLOOR"
    assert row["research_status"]=="LANE_OBJECTIVE_REQUIRES_STRETCH_ONLY"


def test_missing_exact_case_contract_stays_unsupported():
    x=a4();x["expected_move"]={"selection_status":"EXACT_CELL_MONITOR_NO_CASE_CONTRACT","calibrated_cases_pct":None}
    out=build_alignment(a4_rows=[x],registrations=[reg()],evaluations=[ev()])
    assert out["rows"][0]["research_status"]=="UNSUPPORTED_EXPECTED_MOVE_CONTRACT"


def test_nonmature_horizon_does_not_score_hits():
    out=build_alignment(a4_rows=[a4()],registrations=[reg()],evaluations=[ev(mfe=9.0,state="PARTIAL",complete=False)])
    obs=out["rows"][0]["realized_research_observation"]
    assert obs["mature_complete"] is False
    assert obs["primary_case_hit"] is None
    assert out["rows"][0]["research_status"]=="WAIT_LANE_HORIZON_MATURITY"


def test_plan_hash_mismatch_fails_closed():
    r=reg();r["signal_plan_hash"]="BAD"
    out=build_alignment(a4_rows=[a4()],registrations=[r],evaluations=[ev()])
    assert out["summary"]["integrated_row_count"]==0
    assert out["summary"]["integrity_failure_count"]==1
    assert out["summary"]["status"]=="P3_FAIL_CLOSED_INTEGRITY_ERRORS"


def test_review_gate_requires_30_exact_mature():
    out=build_alignment(a4_rows=[a4()],registrations=[reg()],evaluations=[ev()])
    cell=out["summary"]["by_cell"]["FAST_PULLBACK"]
    assert cell["exact_case_mature_count"]==1
    assert cell["review_sample_gate"] is False
    assert cell["minimum_exact_mature_per_cell"]==30
