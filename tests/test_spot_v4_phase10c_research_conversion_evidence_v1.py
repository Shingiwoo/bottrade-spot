from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from screener_v33.spot_v4.research_conversion_evidence_v1 import MODEL, run

NOW = datetime(2026, 9, 23, 3, 10, tzinfo=UTC)


def rec(
    oid: str,
    *,
    initial_state: str = "RESEARCH_ACTIVE",
    current_state: str = "RESEARCH_ACTIVE",
    initial_root: str = "GEOMETRY_NOT_ENTRYABLE",
    current_root: str | None = None,
    cycle_count: int = 5,
    events: list[dict] | None = None,
    converted: bool = False,
    hard: bool = False,
    present: bool = True,
):
    root = current_root or initial_root
    if events is None:
        events = [
            {
                "event_type": "OPENED",
                "at": "2026-09-23T02:43:21Z",
                "state": initial_state,
                "root_code": initial_root,
            }
        ]
    return {
        "continuation_id": "RC-" + oid,
        "opportunity_id": oid,
        "first_seen_at": "2026-09-23T02:43:21Z",
        "evaluated_at": NOW.isoformat(),
        "cycle_count": cycle_count,
        "transition_count": len(events),
        "present_in_current_taxonomy": present,
        "state": current_state,
        "initial_state": initial_state,
        "initial_root_code": initial_root,
        "initial_root_gate_phase": "P5",
        "initial_root_origin_phase": "P4",
        "current": {
            "symbol": "TESTUSDT",
            "root_code": root,
            "root_gate_phase": "P5",
            "root_origin_phase": "P4",
            "plan_status": "CANONICAL_READY" if current_state == "CANONICAL_READY" else "WAIT_TARGET_EXIT_PLAN",
            "generation_id": "UG-1",
        },
        "ever_converted_ready": converted,
        "ever_observed_ready": initial_state == "CANONICAL_READY" or converted,
        "ever_hard_blocked": hard,
        "events": events,
        "canonical_gate_bypassed": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def state(*rows):
    return {
        "model": "SPOT_V4_RESEARCH_CONTINUATION_LANE_V1",
        "evaluated_at": NOW.isoformat(),
        "canonical_gate_bypassed": False,
        "market_fetch": False,
        "fixed_timeout": False,
        "symbol_only_join": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "records": list(rows),
    }


def test_baseline_ready_is_excluded_from_conversion_denominator():
    out = run(
        continuation_state=state(
            rec("UO-R", initial_state="RESEARCH_ACTIVE"),
            rec(
                "UO-B",
                initial_state="CANONICAL_READY",
                current_state="CANONICAL_READY",
                initial_root="CANONICAL_READY",
            ),
        ),
        evaluated_at=NOW,
    )
    assert out["model"] == MODEL
    assert out["eligible_research_cohort_count"] == 1
    assert out["baseline_observed_ready_count"] == 1
    assert out["converted_ready_count"] == 0
    assert out["evidence_status"] == "WAIT_CONVERSION_EVIDENCE"


def test_blocker_transition_distribution_is_longitudinal():
    events = [
        {"event_type": "OPENED", "at": "2026-09-23T02:43:21Z", "state": "RESEARCH_ACTIVE", "root_code": "PHASE3_GEOMETRY_INCOMPLETE"},
        {"event_type": "BLOCKER_CHANGED", "at": "2026-09-23T02:58:27Z", "state": "RESEARCH_ACTIVE", "root_code": "FRESH_5M_REQUALIFICATION_REQUIRED"},
        {"event_type": "BLOCKER_CHANGED", "at": "2026-09-23T03:00:32Z", "state": "RESEARCH_ACTIVE", "root_code": "GEOMETRY_NOT_ENTRYABLE"},
    ]
    out = run(
        continuation_state=state(
            rec(
                "UO-1",
                initial_root="PHASE3_GEOMETRY_INCOMPLETE",
                current_root="GEOMETRY_NOT_ENTRYABLE",
                events=events,
            )
        ),
        evaluated_at=NOW,
    )
    assert out["blocker_changed_record_count"] == 1
    assert out["historical_event_counts"]["BLOCKER_CHANGED"] == 2
    edges = {(row["from"], row["to"]): row["count"] for row in out["root_transition_counts"]}
    assert edges[("PHASE3_GEOMETRY_INCOMPLETE", "FRESH_5M_REQUALIFICATION_REQUIRED")] == 1
    assert edges[("FRESH_5M_REQUALIFICATION_REQUIRED", "GEOMETRY_NOT_ENTRYABLE")] == 1


def test_post_activation_conversion_captures_exact_cycle_once():
    first = run(
        continuation_state=state(rec("UO-1", cycle_count=5)),
        evaluated_at=NOW,
    )
    events = [
        {"event_type": "OPENED", "at": "2026-09-23T02:43:21Z", "state": "RESEARCH_ACTIVE", "root_code": "GEOMETRY_NOT_ENTRYABLE"},
        {"event_type": "CONVERTED_CANONICAL_READY", "at": "2026-09-23T03:15:00Z", "state": "CANONICAL_READY", "root_code": "CANONICAL_READY"},
    ]
    converted = rec(
        "UO-1",
        current_state="CANONICAL_READY",
        current_root="CANONICAL_READY",
        cycle_count=6,
        events=events,
        converted=True,
    )
    second = run(
        continuation_state=state(converted),
        prior_state=first,
        evaluated_at=NOW + timedelta(minutes=5),
    )
    row = second["evidence_records"][0]
    assert row["converted_ready"] is True
    assert row["conversion_cycle_count"] == 6
    assert row["cycles_to_conversion"] == 6
    assert row["conversion_cycle_source"] == "OBSERVED_POST_PHASE10C"
    assert second["converted_ready_count"] == 1
    assert second["last_blocker_before_ready_counts"] == {"GEOMETRY_NOT_ENTRYABLE": 1}

    third = run(
        continuation_state=state({**converted, "cycle_count": 7}),
        prior_state=second,
        evaluated_at=NOW + timedelta(minutes=10),
    )
    assert third["evidence_records"][0]["conversion_cycle_count"] == 6


def test_preexisting_conversion_is_not_given_fake_cycle_number():
    events = [
        {"event_type": "OPENED", "at": "2026-09-23T02:43:21Z", "state": "RESEARCH_ACTIVE", "root_code": "GEOMETRY_NOT_ENTRYABLE"},
        {"event_type": "CONVERTED_CANONICAL_READY", "at": "2026-09-23T03:00:00Z", "state": "CANONICAL_READY", "root_code": "CANONICAL_READY"},
    ]
    out = run(
        continuation_state=state(
            rec(
                "UO-1",
                current_state="CANONICAL_READY",
                current_root="CANONICAL_READY",
                cycle_count=5,
                events=events,
                converted=True,
            )
        ),
        evaluated_at=NOW,
    )
    row = out["evidence_records"][0]
    assert row["conversion_cycle_count"] is None
    assert row["conversion_cycle_source"] == "PREEXISTING_AT_PHASE10C_ACTIVATION"


def test_hard_leave_reappear_metrics_are_preserved():
    events = [
        {"event_type": "OPENED", "at": "2026-09-23T02:43:21Z", "state": "RESEARCH_ACTIVE", "root_code": "GEOMETRY_NOT_ENTRYABLE"},
        {"event_type": "LEFT_CURRENT_SET", "at": "2026-09-23T02:50:00Z", "state": "OBSERVATION_INACTIVE", "root_code": "GEOMETRY_NOT_ENTRYABLE"},
        {"event_type": "REAPPEARED", "at": "2026-09-23T02:55:00Z", "state": "RESEARCH_ACTIVE", "root_code": "GEOMETRY_NOT_ENTRYABLE"},
        {"event_type": "BECAME_HARD_BLOCKED", "at": "2026-09-23T03:00:00Z", "state": "HARD_BLOCKED", "root_code": "PRICE_FILTER_TICK_SIZE_MISSING"},
    ]
    out = run(
        continuation_state=state(
            rec(
                "UO-1",
                current_state="HARD_BLOCKED",
                current_root="PRICE_FILTER_TICK_SIZE_MISSING",
                events=events,
                hard=True,
            )
        ),
        evaluated_at=NOW,
    )
    root = out["root_cohorts"]["GEOMETRY_NOT_ENTRYABLE"]
    assert root["ever_hard_blocked_count"] == 1
    assert root["left_current_set_event_count"] == 1
    assert root["reappeared_event_count"] == 1
    assert out["ready_mutation"] is False
    assert out["be_mutation"] is False


def test_upstream_invariants_fail_closed_for_research_evidence_only():
    bad = state(rec("UO-1"))
    bad["market_fetch"] = True
    with pytest.raises(ValueError, match="MARKET_FETCH"):
        run(continuation_state=bad, evaluated_at=NOW)
