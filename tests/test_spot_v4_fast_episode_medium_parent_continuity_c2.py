"""Chat C C2: prevent FAST-episode-only identity churn of active Pure-BS thesis.

Synthetic exact-as-of provenance fixtures model STRK's 2026-10-10
PURE_BS + FAST_STRENGTH union. No historical price/outcome replay.
"""
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.unified_opportunity_v1 import build_registry, classify_changes
from screener_v33.spot_v4.lane_parent_thesis_lifecycle_v1 import build_parent_thesis_registry
from screener_v33.spot_v4.fast_strength_first_admission_v1 import (
    FastStrengthFirstConfig, MODE_PAPER_ENFORCE, evaluate_fast_admission,
)
from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    _generation_id, _request_binding_failure, build_generation_registry,
    GENERATION_REQUEST_MODEL,
)


T0 = datetime(2026, 10, 10, 13, 8, tzinfo=UTC)
PURE_ANCHOR = T0 - timedelta(hours=10)


def _states(*, at=T0, pure=True, pure_anchor=PURE_ANCHOR, fast_episode="FE-1"):
    pure_rows = [{
        "symbol": "STRKUSDT",
        "selected": True,
        "rank": 3,
        "first_discovered_at": pure_anchor.isoformat(),
        "checkpoint_price": 0.10,
    }] if pure else []
    fast_rows = [{
        "symbol": "STRKUSDT",
        "active": True,
        "episode_id": fast_episode,
        "episode_seq": int(fast_episode.split("-")[-1]),
        "episode_started_at": (at - timedelta(seconds=40)).isoformat(),
        "price": 0.10,
        "reason_codes": ["MICRO_EARLY_ARMED"],
        "current_strength": {"gainer_rank_1h": 3},
    }] if fast_episode else []
    return (
        {"model": "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1",
         "observed_at": (at - timedelta(seconds=5)).isoformat(),
         "candidates": pure_rows},
        {"metadata": {"model": "FRESH_ROTATION_TOP10_V1_2",
                      "captured_at_utc": (at - timedelta(seconds=5)).isoformat()},
         "candidates": []},
        {"model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
         "evaluated_at": (at - timedelta(seconds=5)).isoformat(),
         "rows": fast_rows},
    )


def _cycle(*, at=T0, prior=None, pure=True, pure_anchor=PURE_ANCHOR,
           fast_episode="FE-1"):
    ps, fs, strength = _states(at=at, pure=pure, pure_anchor=pure_anchor,
                               fast_episode=fast_episode)
    return build_registry(
        pure_snapshot=ps, fresh_snapshot=fs,
        fast_strength_snapshot=strength, prior_state=prior,
        evaluated_at=at,
    )


def test_c2_fast_episode_change_keeps_active_pure_bs_opportunity():
    first = _cycle()
    second = _cycle(prior=first, at=T0 + timedelta(minutes=2), fast_episode="FE-2")
    old, new = first["opportunities"][0], second["opportunities"][0]
    assert old["sources"] == new["sources"] == ["FAST_STRENGTH", "PURE_BS"]
    assert new["fast_strength_episode_id"] == "FE-2"
    assert new["opportunity_id"] == old["opportunity_id"]
    assert new["episode_index"] == old["episode_index"]
    assert new["pure_bs_first_seen_at"] == old["pure_bs_first_seen_at"]
    assert new["identity_event"] == "OPPORTUNITY_CONTINUED"
    assert new["identity_reason"] == "FAST_EPISODE_REFRESH_PURE_BS_THESIS_CONTINUES"
    assert second["ready_mutation"] is False
    assert second["strategy_mutation"] is False
    # Genuine current episode is still tracked without inventing a new owner.
    assert _request_binding_failure(
        {"symbol": "STRKUSDT", "fast_strength_episode_id": "FE-2"},
        phase3={"symbol": "STRKUSDT"}, opportunity=new,
    ) is None
    assert _request_binding_failure(
        {"symbol": "STRKUSDT", "fast_strength_episode_id": "FE-1"},
        phase3={"symbol": "STRKUSDT"}, opportunity=new,
    ) == "SONAR_REQUEST_CURRENT_OPPORTUNITY_EPISODE_MISMATCH"
    assert _generation_id(new["opportunity_id"], 1) != _generation_id(new["opportunity_id"], 2)


def test_c2_fast_only_episode_change_still_mints_new_opportunity():
    first = _cycle(pure=False)
    second = _cycle(prior=first, pure=False, at=T0 + timedelta(minutes=2),
                    fast_episode="FE-2")
    old, new = first["opportunities"][0], second["opportunities"][0]
    assert new["opportunity_id"] != old["opportunity_id"]
    assert new["episode_index"] == old["episode_index"] + 1
    assert new["identity_reason"] == "FAST_STRENGTH_EPISODE_CHANGED"


def test_c2_pure_new_native_episode_still_resets_with_fast_change():
    first = _cycle()
    second = _cycle(
        prior=first, at=T0 + timedelta(minutes=2),
        pure_anchor=PURE_ANCHOR + timedelta(minutes=1), fast_episode="FE-2",
    )
    assert second["opportunities"][0]["opportunity_id"] != first["opportunities"][0]["opportunity_id"]
    assert second["opportunities"][0]["identity_reason"] == "PURE_NATIVE_EPISODE_CHANGED"


def test_c2_pure_source_removed_then_fast_change_still_resets():
    first = _cycle()
    second = _cycle(prior=first, pure=False, at=T0 + timedelta(minutes=2),
                    fast_episode="FE-2")
    assert second["opportunities"][0]["opportunity_id"] != first["opportunities"][0]["opportunity_id"]


def test_c2_no_fast_episode_change_keeps_exact_identity_and_no_extra_event():
    first = _cycle()
    second = _cycle(prior=first, at=T0 + timedelta(minutes=1), fast_episode="FE-1")
    assert first["opportunities"][0]["opportunity_id"] == second["opportunities"][0]["opportunity_id"]
    assert classify_changes(first, second) == []


def test_c2_new_strength_episode_changes_telemetry_without_source_change():
    first = _cycle()
    second = _cycle(prior=first, at=T0 + timedelta(minutes=2), fast_episode="FE-2")
    events = classify_changes(first, second)
    assert len(events) == 1
    assert events[0]["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    assert events[0]["event"] == "FAST_STRENGTH_EPISODE_REFRESHED"
    assert events[0]["old_fast_strength_episode_id"] == "FE-1"
    assert events[0]["new_fast_strength_episode_id"] == "FE-2"
    assert events[0]["new_sources"] == ["FAST_STRENGTH", "PURE_BS"]
    assert events[0]["execution_effect"] == "NONE"


def test_c2_fast_episode_must_not_requalify_stale_request():
    first = _cycle()
    second = _cycle(prior=first, at=T0 + timedelta(minutes=2), fast_episode="FE-2")
    current = second["opportunities"][0]
    # STRK previous FAST Sonar request does not bind to the new episode.
    mismatch = _request_binding_failure(
        {"symbol": "STRKUSDT", "fast_strength_episode_id": "FE-1"},
        phase3={"symbol": "STRKUSDT"}, opportunity=current,
    )
    assert mismatch == "SONAR_REQUEST_CURRENT_OPPORTUNITY_EPISODE_MISMATCH"
    assert current["ready_mutation"] is False
    assert current["paper_mutation"] is False
    assert current["live_order_change"] is False



def _phase4_asof(opportunity, *, at, prior=None, request_episode=None):
    oid = opportunity["opportunities"][0]["opportunity_id"]
    row = {
        "opportunity_id": oid, "market_context_id": "MC-STRK-C2",
        "symbol": "STRKUSDT", "side": "LONG",
        "source_class": opportunity["opportunities"][0]["source_class"],
        "sources": opportunity["opportunities"][0]["sources"],
        "market_data_as_of": at.isoformat(), "entry_reference_observed": 105.0,
        "geometry_complete": True,
        "research_disposition": "GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE",
        "generation_invalidation": {"scope":"GENERATION", "anchor":{"price":100.0,"timeframe":"5m"}},
        "thesis_invalidation": {"scope":"THESIS", "anchor":{"price":95.0,"timeframe":"15m"}},
        "support_resistance_geometry": {"available":True},
        "structure": {"5m":{"latest_points":[]},"15m":{"latest_points":[]}},
    }
    upstream = {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "market_data_as_of": at.isoformat(), "evaluated_at": at.isoformat(),
        "contexts": [row],
    }
    request = None
    if request_episode:
        payload = {
            "request_id": "SGR-" + request_episode,
            "symbol": "STRKUSDT", "opportunity_id": oid,
            "fast_strength_episode_id": request_episode,
            "sonar_decision_id": "SD-" + request_episode,
            "sonar_action": "BREAKOUT_CONFIRMATION",
        }
        request = {
            "model": GENERATION_REQUEST_MODEL,
            "evaluated_at": at.isoformat(),
            "rows": [{
                "state": "GENERATION_REQUEST_READY", "request_ready": True,
                **payload, "generation_request": dict(payload),
            }],
        }
    return build_generation_registry(
        invalidation_state=upstream,
        opportunity_state=opportunity,
        prior_state=prior,
        generation_request_state=request,
        evaluated_at=at + timedelta(seconds=5),
    )


def test_c2_stable_pure_parent_survives_fast_refresh_without_forced_generation_rearm():
    first = _cycle()
    phase4 = _phase4_asof(first, at=T0)
    prior_gen = phase4["contexts"][0]["generation"]
    assert phase4["contexts"][0]["generation_alive"] is True
    second = _cycle(prior=first, at=T0+timedelta(minutes=2), fast_episode="FE-2")
    continued = _phase4_asof(second, prior=phase4, at=T0+timedelta(minutes=2))
    row=continued["contexts"][0]
    assert row["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    assert row["generation"]["generation_id"] == prior_gen["generation_id"]
    assert row["generation_seq"] == 1
    assert row["thesis_alive"] is True
    assert row["ready_mutation"] is False


def test_c2_current_fast_episode_request_opens_fresh_generation_on_same_opportunity():
    first = _cycle()
    previous = _phase4_asof(first, at=T0)
    oid=first["opportunities"][0]["opportunity_id"]
    second = _cycle(prior=first, at=T0+timedelta(minutes=2), fast_episode="FE-2")
    refreshed = _phase4_asof(second, prior=previous, at=T0+timedelta(minutes=2), request_episode="FE-2")
    row=refreshed["contexts"][0]
    assert row["opportunity_id"] == oid
    assert row["generation_seq"] == 2
    assert row["generation"]["parent_generation_id"] == previous["contexts"][0]["generation"]["generation_id"]
    assert row["generation"]["generation_id"] != previous["contexts"][0]["generation"]["generation_id"]
    assert row["generation"]["fast_strength_episode_id"] == "FE-2"
    assert row["sonar_generation_request"]["consumption_state"] == "GENERATION_REQUEST_CONSUMED"
    assert refreshed["ready_mutation"] is False


def test_c2_prior_fast_episode_request_cannot_rearm_preserved_pure_opportunity():
    first = _cycle()
    previous = _phase4_asof(first, at=T0)
    second = _cycle(prior=first, at=T0+timedelta(minutes=2), fast_episode="FE-2")
    stale = _phase4_asof(second, prior=previous, at=T0+timedelta(minutes=2), request_episode="FE-1")
    row=stale["contexts"][0]
    assert row["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    assert row["generation_seq"] == 1
    assert row["generation"]["generation_id"] == previous["contexts"][0]["generation"]["generation_id"]
    assert row["sonar_generation_request"]["consumption_state"] == "WAIT_CURRENT_OPPORTUNITY_BINDING"
    assert row["sonar_generation_request"]["reason"] == "SONAR_REQUEST_CURRENT_OPPORTUNITY_EPISODE_MISMATCH"
    assert stale["paper_mutation"] is False



def test_c2_fast_only_rearm_same_source_list_is_journaled_as_identity_reset():
    first = _cycle(pure=False)
    second = _cycle(prior=first, pure=False, at=T0 + timedelta(minutes=2),
                    fast_episode="FE-2")
    events = classify_changes(first, second)
    assert len(events) == 1
    assert events[0]["event"] == "OPPORTUNITY_EPISODE_RESET"
    assert events[0]["previous_opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    assert events[0]["opportunity_id"] == second["opportunities"][0]["opportunity_id"]
    assert events[0]["old_sources"] == events[0]["new_sources"] == ["FAST_STRENGTH"]
    assert events[0]["identity_reason"] == "FAST_STRENGTH_EPISODE_CHANGED"
    assert events[0]["execution_effect"] == "NONE"


def test_c2_pure_anchor_reset_same_source_list_is_auditable():
    first = _cycle()
    second = _cycle(
        prior=first, at=T0 + timedelta(minutes=2),
        pure_anchor=PURE_ANCHOR + timedelta(minutes=2), fast_episode="FE-1",
    )
    events = classify_changes(first, second)
    assert len(events) == 1
    assert events[0]["event"] == "OPPORTUNITY_EPISODE_RESET"
    assert events[0]["identity_reason"] == "PURE_NATIVE_EPISODE_CHANGED"


def test_c2_repeated_fast_episode_does_not_emit_duplicate_refresh_journal():
    first = _cycle()
    second = _cycle(prior=first, at=T0+timedelta(minutes=2), fast_episode="FE-2")
    third = _cycle(prior=second, at=T0+timedelta(minutes=3), fast_episode="FE-2")
    assert second["opportunities"][0]["opportunity_id"] == third["opportunities"][0]["opportunity_id"]
    assert classify_changes(second, third) == []
    assert third["opportunities"][0]["fast_strength_first_seen_at"] == second["opportunities"][0]["fast_strength_first_seen_at"]


def test_c2_outcome_fields_not_used_for_identity_or_refresh_journal():
    from copy import deepcopy
    first = _cycle()
    second = _cycle(prior=first, at=T0+timedelta(minutes=2), fast_episode="FE-2")
    altered = deepcopy(first)
    altered["opportunities"][0]["future_profit_pct"] = 50_000
    altered["identity_lineage"]["records"][0]["future_outcome"] = "TP1"
    rebuild = _cycle(prior=altered, at=T0+timedelta(minutes=2), fast_episode="FE-2")
    original = second["opportunities"][0]
    current = rebuild["opportunities"][0]
    assert current["opportunity_id"] == original["opportunity_id"]
    assert current["identity_reason"] == original["identity_reason"]
    assert classify_changes(first, second) == classify_changes(altered, rebuild)



def _medium_s5_from_phase4(phase4, *, at, prior=None, qualification_generation=None):
    row=phase4["contexts"][0]
    gen=row.get("generation") or {}
    gid=qualification_generation or gen.get("generation_id")
    q={
        "opportunity_id": row["opportunity_id"],
        "generation_id": gid,
        "market_context_id": row["market_context_id"],
        "symbol": "STRKUSDT", "side": "LONG",
        "lane": "MEDIUM",
        "qualification_status": "WAIT_EXECUTION_READINESS",
        "qualification_pass": False,
        "thesis_invalidation": {
            "scope": "THESIS", "source_scope": "NATIVE_HTF_STRUCTURE",
            "timeframe": "1h",
            "anchor": {
                "timeframe": "1h", "price": 95.0,
                "confirmed_at": (at-timedelta(hours=2)).isoformat(),
            },
            "causal_boundary_verified": True,
        },
    }
    packet={
        "status": "PASS", "complete": True, "causal_boundary_verified": True,
        "timeframes": {
            "1h": {
                "status": "PASS", "available": True,
                "causal_boundary_verified": True, "latest_close": 102.0,
                "closed_bar_cutoff": (at-timedelta(minutes=1)).isoformat(),
            },
            "4h": {
                "status": "PASS", "available": True,
                "causal_boundary_verified": True, "latest_close": 103.0,
                "closed_bar_cutoff": (at-timedelta(minutes=1)).isoformat(),
            },
        },
    }
    return build_parent_thesis_registry(
        generation_state=phase4,
        qualification_state={
            "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
            "evaluated_at": (at+timedelta(seconds=5)).isoformat(),
            "contexts": [q],
        },
        qualification_evidence_state={
            "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
            "evaluated_at": (at+timedelta(seconds=5)).isoformat(),
            "contexts": [{
                "opportunity_id": row["opportunity_id"],
                "generation_id": gid, "market_context_id": row["market_context_id"],
                "native_htf_structure": packet,
            }],
        },
        prior_state=prior,
        evaluated_at=at+timedelta(seconds=10),
    )


def test_c2_medium_parent_thesis_id_survives_fast_episode_change_and_child_wait():
    first=_cycle()
    phase4_a=_phase4_asof(first,at=T0)
    s5_a=_medium_s5_from_phase4(phase4_a,at=T0)
    pa=s5_a["contexts"][0]
    assert pa["lane"]=="MEDIUM"
    assert pa["thesis_state"]=="WAIT_ENTRY"
    assert pa["thesis_health"]["state"]=="HEALTHY"
    assert pa["ready_mutation"] is False
    new_fast=_cycle(prior=first,at=T0+timedelta(minutes=2),fast_episode="FE-2")
    phase4_b=_phase4_asof(new_fast,prior=phase4_a,at=T0+timedelta(minutes=2))
    s5_b=_medium_s5_from_phase4(phase4_b,prior=s5_a,at=T0+timedelta(minutes=2))
    pb=s5_b["contexts"][0]
    assert pb["thesis_id"] == pa["thesis_id"]
    assert pb["root_generation_id"] == pa["root_generation_id"]
    assert pb["thesis_state"] == "WAIT_ENTRY"
    assert pb["thesis_health"]["state"] == "HEALTHY"
    assert pb["reentry_eligible"] is False
    assert pb["ready_mutation"] is False


def test_c2_new_fast_child_does_not_activate_medium_parent_without_exact_qualified_child():
    first=_cycle()
    p4a=_phase4_asof(first,at=T0)
    s5a=_medium_s5_from_phase4(p4a,at=T0)
    mixed=_cycle(prior=first,at=T0+timedelta(minutes=2),fast_episode="FE-2")
    p4b=_phase4_asof(mixed,prior=p4a,at=T0+timedelta(minutes=2),request_episode="FE-2")
    s5b=_medium_s5_from_phase4(p4b,prior=s5a,at=T0+timedelta(minutes=2))
    parent=s5b["contexts"][0]
    assert parent["thesis_id"] == s5a["contexts"][0]["thesis_id"]
    assert p4b["contexts"][0]["generation_seq"]==2
    assert parent["generation_id"]==p4b["contexts"][0]["generation"]["generation_id"]
    assert parent["thesis_state"]=="WAIT_ENTRY"
    assert parent["ready_mutation"] is False



def test_c2_rejoining_pure_after_fast_only_interval_cannot_restore_dormant_thesis():
    first=_cycle()
    fast_only=_cycle(prior=first,at=T0+timedelta(minutes=1),
                     pure=False,fast_episode="FE-1")
    assert fast_only["opportunities"][0]["source_class"]=="FAST_STRENGTH_ONLY"
    resumed=_cycle(prior=fast_only,at=T0+timedelta(minutes=2),
                   pure=True,pure_anchor=PURE_ANCHOR,fast_episode="FE-2")
    # The persisted lineage has the same old PURE first_seen, but the actual
    # preceding opportunity no longer had an active independent PURE source.
    assert resumed["opportunities"][0]["opportunity_id"] != fast_only["opportunities"][0]["opportunity_id"]
    assert resumed["opportunities"][0]["identity_reason"]=="FAST_STRENGTH_EPISODE_CHANGED"


def test_c2_fresh_rotation_only_co_source_does_not_claim_pure_bs_thesis_continuity():
    first_pure, first_fresh, first_fast = _states(pure=False,fast_episode="FE-1")
    first_fresh["candidates"]=[{"symbol":"STRKUSDT","price":0.10,"total_score":75}]
    first=build_registry(
        pure_snapshot=first_pure,fresh_snapshot=first_fresh,
        fast_strength_snapshot=first_fast,evaluated_at=T0,
    )
    second_at=T0+timedelta(minutes=2)
    p2,f2,s2=_states(at=second_at,pure=False,fast_episode="FE-2")
    f2["candidates"]=[{"symbol":"STRKUSDT","price":0.11,"total_score":74}]
    second=build_registry(
        pure_snapshot=p2,fresh_snapshot=f2,fast_strength_snapshot=s2,
        prior_state=first,evaluated_at=second_at,
    )
    assert first["opportunities"][0]["source_class"]=="MULTI_SOURCE"
    assert second["opportunities"][0]["opportunity_id"] != first["opportunities"][0]["opportunity_id"]
    assert second["opportunities"][0]["identity_reason"]=="FAST_STRENGTH_EPISODE_CHANGED"



def _fast_admission_packet(*, at, oid, ready_episode, current_episode, ready_at):
    ready={
        "symbol":"STRKUSDT", "opportunity_id":oid,
        "generation_id":"UG-FAST-1", "ready_at":ready_at.isoformat(),
        "plan":{
            "lane":"FAST", "opportunity_id":oid, "generation_id":"UG-FAST-1",
            "decision_at":ready_at.isoformat(),
            "sonar_lineage":{
                "generation_source":"SONAR_ACTIONABLE_CANONICAL_BRIDGE",
                "opportunity_id":oid, "generation_id":"UG-FAST-1",
                "fast_strength_episode_id":ready_episode,
                "sonar_decision_id":"SD-1",
            },
        },
    }
    decision={
        "model":"SPOT_V4_SONAR_ENTRY_DECISION_V1",
        "evaluated_at":at.isoformat(),
        "rows":[{
            "symbol":"STRKUSDT",
            "decision_id":"SD-1",
            "action":"DIRECT_ENTRY",
            "actionable_entry_shadow":True,
            "decision_lane":"FRESH",
            "candidate_stage":"HEALTHY_CONTINUATION",
            "decision_at":ready_at.isoformat(),
            "evaluated_at":at.isoformat(),
            "fast_strength_episode_id":ready_episode,
            "flow":{"pass":True},
            "relative_strength":{"verdict":"STRONG"},
            "sonar_context":{"micro_state":"EARLY_ARMED","activity_state":"ACTIVE"},
        }],
    }
    strength={
        "model":"SPOT_V4_FAST_STRENGTH_INGRESS_V1",
        "evaluated_at":at.isoformat(),
        "rows":[{
            "symbol":"STRKUSDT", "active":True, "episode_id":current_episode,
            "episode_started_at":(at-timedelta(minutes=1)).isoformat(),
        }],
    }
    cfg=FastStrengthFirstConfig(
        mode=MODE_PAPER_ENFORCE,require_sonar_actionable=True,
        decision_max_age_seconds=120,fail_closed_on_decision_missing=True,
    )
    return evaluate_fast_admission(ready,decision,
        fast_strength_payload=strength,now=at,config=cfg)


def test_c2_old_fast_ready_remains_blocked_after_episode_refresh_even_when_oid_persists():
    at=T0+timedelta(minutes=3)
    first=_cycle()
    second=_cycle(prior=first,at=T0+timedelta(minutes=2),fast_episode="FE-2")
    oid=second["opportunities"][0]["opportunity_id"]
    assert oid==first["opportunities"][0]["opportunity_id"]
    gate=_fast_admission_packet(
        at=at,oid=oid,ready_episode="FE-1",current_episode="FE-2",
        ready_at=at-timedelta(minutes=3),
    )
    assert gate["gate_applies"] is True
    assert gate["gate_admitted"] is False
    assert "FAST_PLAN_REQUIRES_FRESH_GENERATION" in gate["reason_codes"]
    assert "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN" in gate["reason_codes"]
    assert gate["live_order_change"] is False


def test_c2_current_fast_episode_still_requires_independent_fresh_ready_plan():
    at=T0+timedelta(minutes=3)
    first=_cycle()
    second=_cycle(prior=first,at=T0+timedelta(minutes=2),fast_episode="FE-2")
    current=_fast_admission_packet(
        at=at,oid=second["opportunities"][0]["opportunity_id"],
        ready_episode="FE-2",current_episode="FE-2",
        ready_at=at-timedelta(seconds=30),
    )
    assert "FAST_PLAN_REQUIRES_FRESH_GENERATION" not in current["reason_codes"]
    assert "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN" not in current["reason_codes"]
    assert current["gate_admitted"] is True
    assert current["episode_binding"]=="UG-FAST-1|FE-2|SD-1"



def test_c2_pure_and_fresh_future_source_snapshots_must_not_enter_union():
    from copy import deepcopy
    pure,fresh,fast = _states()
    future=(T0+timedelta(minutes=10)).isoformat()
    future_pure=deepcopy(pure)
    future_pure["observed_at"]=future
    try:
        build_registry(
            pure_snapshot=future_pure,fresh_snapshot=fresh,
            fast_strength_snapshot=fast,evaluated_at=T0,
        )
        raise AssertionError("FUTURE_PURE_SOURCE_ACCEPTED")
    except ValueError as exc:
        assert "PURE_BS_SOURCE_FROM_FUTURE" in str(exc)

    future_fresh=deepcopy(fresh)
    future_fresh["metadata"]["captured_at_utc"]=future
    try:
        build_registry(
            pure_snapshot=pure,fresh_snapshot=future_fresh,
            fast_strength_snapshot=fast,evaluated_at=T0,
        )
        raise AssertionError("FUTURE_FRESH_SOURCE_ACCEPTED")
    except ValueError as exc:
        assert "FRESH_ROTATION_SOURCE_FROM_FUTURE" in str(exc)
