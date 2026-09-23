from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from screener_v33.spot_v4.research_continuation_lane_v1 import (
    EVENT_BLOCKER_CHANGED,
    EVENT_CONVERTED_READY,
    EVENT_LEFT_SET,
    EVENT_REAPPEARED,
    MODEL,
    STATE_HARD,
    STATE_INACTIVE,
    STATE_READY,
    STATE_RESEARCH,
    run,
)

NOW=datetime(2026,9,23,2,30,tzinfo=UTC)


def tax(oid, *, cls="RESEARCH", code="GEOMETRY_NOT_ENTRYABLE",
        cont="CONTINUE", plan="WAIT_TARGET_EXIT_PLAN", gate="P5", origin="P4",
        gen="UG-1"):
    return {
        "opportunity_id":oid,
        "symbol":"TESTUSDT",
        "generation_id":gen,
        "blocker_class":cls,
        "root_gate_phase":gate,
        "root_origin_phase":origin,
        "root_code":code,
        "root_label_id":code,
        "research_continuation":cont,
        "plan_status":plan,
        "canonical_gate_bypassed":False,
    }


def state(*rows):
    return {
        "model":"SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1",
        "evaluated_at":NOW.isoformat(),
        "canonical_gate_bypassed":False,
        "contexts":list(rows),
    }


def test_open_research_record():
    out=run(taxonomy_state=state(tax("UO-1")),evaluated_at=NOW)
    assert out["model"]==MODEL
    assert out["current_state_counts"]=={STATE_RESEARCH:1}
    assert out["new_record_count"]==1
    r=out["records"][0]
    assert r["state"]==STATE_RESEARCH
    assert r["cycle_count"]==1
    assert r["transition_count"]==1
    assert r["canonical_gate_bypassed"] is False


def test_unchanged_cycle_does_not_emit_transition():
    first=run(taxonomy_state=state(tax("UO-1")),evaluated_at=NOW)
    second=run(
        taxonomy_state=state(tax("UO-1")),
        prior_state=first,
        evaluated_at=NOW+timedelta(minutes=5),
    )
    r=second["records"][0]
    assert r["cycle_count"]==2
    assert r["transition_count"]==1
    assert second["cycle_event_counts"]=={}


def test_blocker_change_is_recorded():
    first=run(taxonomy_state=state(tax("UO-1")),evaluated_at=NOW)
    second=run(
        taxonomy_state=state(tax("UO-1",code="THESIS_15M_INVALIDATED")),
        prior_state=first,
        evaluated_at=NOW+timedelta(minutes=5),
    )
    assert second["cycle_event_counts"][EVENT_BLOCKER_CHANGED]==1
    r=second["records"][0]
    assert r["current"]["root_code"]=="THESIS_15M_INVALIDATED"


def test_research_converts_to_ready_without_any_ready_mutation():
    first=run(taxonomy_state=state(tax("UO-1")),evaluated_at=NOW)
    ready=tax(
        "UO-1",cls="INFO",code="CANONICAL_READY",cont="NOT_APPLICABLE",
        plan="CANONICAL_READY",gate="P8",origin="P8"
    )
    second=run(
        taxonomy_state=state(ready),
        prior_state=first,
        evaluated_at=NOW+timedelta(minutes=5),
    )
    r=second["records"][0]
    assert r["state"]==STATE_READY
    assert r["ever_converted_ready"] is True
    assert second["cycle_event_counts"][EVENT_CONVERTED_READY]==1
    assert second["historical_converted_ready_count"]==1
    assert second["ready_mutation"] is False


def test_hard_blocker_is_tracked_not_promoted():
    out=run(
        taxonomy_state=state(tax(
            "UO-1",cls="HARD",code="PRICE_FILTER_TICK_SIZE_MISSING",
            cont="FIX_REQUIRED",gate="P7",origin="P7"
        )),
        evaluated_at=NOW,
    )
    assert out["current_state_counts"]=={STATE_HARD:1}
    assert out["canonical_gate_bypassed"] is False


def test_left_current_set_has_no_timeout_and_can_reappear():
    first=run(taxonomy_state=state(tax("UO-1")),evaluated_at=NOW)
    second=run(
        taxonomy_state=state(),
        prior_state=first,
        evaluated_at=NOW+timedelta(minutes=5),
    )
    r=second["records"][0]
    assert r["state"]==STATE_INACTIVE
    assert r["present_in_current_taxonomy"] is False
    assert second["cycle_event_counts"][EVENT_LEFT_SET]==1
    assert second["fixed_timeout"] is False

    third=run(
        taxonomy_state=state(tax("UO-1")),
        prior_state=second,
        evaluated_at=NOW+timedelta(minutes=10),
    )
    r=third["records"][0]
    assert r["state"]==STATE_RESEARCH
    assert r["reappearance_count"]==1
    assert third["cycle_event_counts"][EVENT_REAPPEARED]==1


def test_exact_opportunity_identity_and_upstream_gate_invariant():
    bad=state(tax("UO-1"),tax("UO-1"))
    with pytest.raises(ValueError,match="DUPLICATE"):
        run(taxonomy_state=bad,evaluated_at=NOW)

    bad2=state(tax("UO-1"))
    bad2["canonical_gate_bypassed"]=True
    with pytest.raises(ValueError,match="GATE_INVARIANT"):
        run(taxonomy_state=bad2,evaluated_at=NOW)


def test_initial_ready_is_observed_not_counted_as_conversion():
    ready=tax(
        "UO-ready",cls="INFO",code="CANONICAL_READY",cont="NOT_APPLICABLE",
        plan="CANONICAL_READY",gate="P8",origin="P8"
    )
    out=run(taxonomy_state=state(ready),evaluated_at=NOW)
    r=out["records"][0]
    assert r["state"]==STATE_READY
    assert r["ever_observed_ready"] is True
    assert r["ever_converted_ready"] is False
    assert out["historical_observed_ready_count"]==1
    assert out["historical_converted_ready_count"]==0
