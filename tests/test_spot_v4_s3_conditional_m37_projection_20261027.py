from __future__ import annotations

from copy import deepcopy

from spot_v4_web.candidate_reconciliation import _project_conditional_tf as project_conditional_tf
from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation

NOW="2026-10-24T12:00:00Z"
M19_AT="2026-10-24T11:59:00Z"
OID="UO-LIFECYCLE"
GID="UG-LIFECYCLE"
MCID="MC-LIFECYCLE"
SYM="LIFEUSDT"


def packet(tf="1m", **overrides):
    lane,model=("FAST","SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1") if tf=="1m" else ("SWING","SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1")
    evidence={
        "symbol":SYM,"opportunity_id":OID,"generation_id":GID,"market_context_id":MCID,
        "generation_seq":2,"entry_policy_id":"P-LIFE","qualification_id":"Q-LIFE",
        "qualification_status":"QUALIFIED_RESEARCH_CANDIDATE","qualification_pass":True,
        "lane":lane,"timeframe":tf,"decision_authority":"NONE","execution_effect":"NONE",
        "ready_mutation":False,"live_order_change":False,"causal_boundary_verified":True,
        "closed_bar_cutoff":"2026-10-24T11:58:59Z" if tf=="1m" else "2026-10-20T23:59:59Z",
        "event_id":"FM1-TEST" if tf=="1m" else "SW1-TEST",
    }
    if tf=="1m":
        evidence.update(status="CLOSED_1M_BREAKOUT_OBSERVED",trigger_observed=True,
                        structure={"latest_high_label":"HH","latest_low_label":"HL","bias":"BULLISH"})
    else:
        evidence.update(status="EXACT_1W_OBSERVATION",available=True,
                        structure={"latest_high_label":"HH","latest_low_label":"HL","bias":"BULLISH",
                                   "last_event":{"kind":"BOS","direction":"BULLISH","level":1.25}},
                        support_resistance={"available":True,"causal_boundary_verified":True})
    evidence.update(overrides)
    return {
        "model":model,"status":"PASS_OBSERVATION_ONLY",
        "evaluated_at":M19_AT,"source_qualification_evaluated_at":M19_AT,
        "decision_authority":"NONE","execution_effect":"NONE",
        "ready_mutation":False,"paper_mutation":False,"telegram_mutation":False,
        "be_mutation":False,"live_order_change":False,"contexts":[evidence],
    }


def parts(lane="FAST"):
    return (
        {"symbol":SYM,"opportunity_id":OID,"generation_id":None},
        {"status":"EXACT_CURRENT_M19_QUALIFICATION","opportunity_id":OID,
         "generation_id":GID,"market_context_id":MCID,
         "generation_seq":2,"lane":lane,"entry_policy_id":"P-LIFE",
         "qualification_id":"Q-LIFE","qualification_status":"QUALIFIED_RESEARCH_CANDIDATE",
         "qualification_pass":True,"evaluated_at":M19_AT},
        {"status":"EXACT_CURRENT_M10_STRUCTURE","market_context_id":MCID,
         "timeframes":{"1w":{"availability":"UNAVAILABLE"},"1m":{"availability":"UNAVAILABLE"}}},
    )


def test_exact_micro_and_weekly_project_as_observation_not_ready():
    for tf,lane in (("1m","FAST"),("1w","SWING")):
        row,q,struct=parts(lane)
        v=project_conditional_tf(timeframe=tf,packet=packet(tf),row=row,
                                 current_qualification=q,current_structure=struct,evaluated_at=NOW)
        assert v["availability"]=="AVAILABLE"
        assert v["status"]=="EXACT_CURRENT_OBSERVATIONAL"
        assert v["decision_authority"]=="NONE" and v["ready_authority"] is False
        assert v["closed_bar_cutoff"] is not None


def test_wrong_generation_episode_lane_and_snapshot_are_fail_closed():
    row,q,struct=parts()
    for target,change in (
        ("packet",{"generation_id":"UG-PRIOR"}),
        ("packet",{"market_context_id":"MC-PRIOR"}),
        ("packet",{"generation_seq":1}),
        ("packet",{"entry_policy_id":"P-PRIOR"}),
        ("packet",{"qualification_id":"Q-PRIOR"}),
        ("packet",{"qualification_pass":False}),
        ("packet",{"symbol":"OTHERUSDT"}),
        ("packet",{"closed_bar_cutoff":"2026-10-24T12:04:59Z"}),
        ("packet",{"closed_bar_cutoff":"2026-10-24T11:45:00Z"}),
        ("packet",{"ready_mutation":True}),
        ("state",{"source_qualification_evaluated_at":"2026-10-24T11:58:00Z"}),
        ("state",{"status":"WAIT_SOURCE"}),
        ("qual",{"lane":"SWING"}),
        ("qual",{"status":"UNAVAILABLE_EXACT_CURRENT_M19"}),
        ("row",{"generation_id":"UG-PRIOR"}),
    ):
        p=packet()
        r=deepcopy(row); q0=deepcopy(q)
        if target=="packet":p["contexts"][0].update(change)
        elif target=="state":p.update(change)
        elif target=="qual":q0.update(change)
        else:r.update(change)
        assert project_conditional_tf(
            timeframe="1m",packet=p,row=r,
            current_qualification=q0,current_structure=struct,evaluated_at=NOW
        ) is None


def test_read_model_consumes_micro_without_touching_primary4():
    # Existing M37 test fixture contains exact M08/M10/M14/M19 relationships.
    from test_spot_v4_m37_lifecycle_projection_v1 import _sources

    opportunity,history,market,structure,generation,qualification=_sources()
    qual=qualification["contexts"][0]
    qual.update(lane="FAST",generation_seq=2,entry_policy_id="P-LIFE",
                qualification_id="Q-LIFE",qualification_status="QUALIFIED_RESEARCH_CANDIDATE",
                qualification_pass=True)
    baseline_kwargs=dict(
        unified_opportunities=opportunity,canonical_contexts=[],
        ready_pending_positions=[],early_evidence_candidates=[],
        signal_history=[],market_movers={},evaluated_at=NOW,
        enable_primary4=True,stage_history=history,stage_current_enabled=True,
        stage_source_evaluated_at="2026-10-24T11:58:00Z",
        market_context_state=market,structure_state=structure,
        generation_state=generation,final_qualification_state=qualification,
    )
    base=build_candidate_reconciliation(**baseline_kwargs)
    with_micro=deepcopy(qualification)
    with_micro["conditional_timeframe_observations"]={"fast_1m":packet()}
    out=build_candidate_reconciliation(
        **{**baseline_kwargs, "final_qualification_state": with_micro},
    )
    assert out["rows"][0]["current_structure"]["timeframes"]["1m"]["availability"]=="AVAILABLE"
    assert base["rows"][0]["current_structure"]["timeframes"]["1m"]["availability"]=="UNAVAILABLE"
    assert base["selection"]==out["selection"]
    assert out["rows"][0]["current_structure"]["timeframes"]["1m"]["ready_authority"] is False
    mismatched=deepcopy(qualification)
    mismatched["conditional_timeframe_observations"]={
        "fast_1m":packet(generation_id="UG-OLD")
    }
    again=build_candidate_reconciliation(
        **{**baseline_kwargs, "final_qualification_state": mismatched},
    )
    assert again["rows"][0]["current_structure"]["timeframes"]["1m"]["availability"]=="UNAVAILABLE"
