from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.fast_consumed_plan_requalification_shadow_v1 import (
    build_consumed_plan_requalification_shadow,
)

NOW = datetime(2026, 9, 30, 6, 0, tzinfo=UTC)


def candidate():
    return {
        "signal_id": "BSP-1",
        "symbol": "AAAUSDT",
        "generation_id": "UG-1",
        "opportunity_id": "UO-1",
        "plan_hash": "old-hash",
        "decision_at": "2026-09-30T05:00:00Z",
        "plan": {
            "generation_id": "UG-1",
            "entry_plan": {"entry_reference": 1.0},
            "invalidation": {"structural_price": 0.97},
            "targets": [{"level": 1, "price": 1.04}],
        },
    }


def lifecycle(consumed=True):
    reasons = ["FAST_STRENGTH_FIRST_SUPPRESSED"]
    if consumed:
        reasons.append("FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION")
    return {
        "rows": [{
            "symbol": "AAAUSDT",
            "signal_id": "BSP-1",
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "current_fast_strength_episode_id": "FSI-1",
            "is_latest_generation_for_symbol": True,
            "lifecycle_state": "TEMPORARY_WAIT",
            "gate_admitted": False,
            "gate_reason_codes": reasons,
        }]
    }


def qualification(status="EARLY_ENTRY_VALID", episode="FSI-1", flow=True, rs="STRONG"):
    return {
        "rows": [{
            "symbol": "AAAUSDT",
            "evaluated_at": NOW.isoformat(),
            "qualification_status": status,
            "fast_strength_context": {"active": True, "episode_id": episode},
            "decision_snapshot": {"price_at_decision": 1.05},
            "setup_1h": {"pass": True},
            "structure_15m": {"pass": True, "accepted": True},
            "execution_5m": {"pass": True, "micro_higher_low": True},
            "relative_strength": {"verdict": rs},
            "flow": {"pass": flow},
            "extension": {"chase": False},
            "support_resistance": {
                "nearest_resistance_room_pct": 12.0,
                "inside_active_resistance": False,
            },
            "target_feasibility": {
                "status": "STRUCTURALLY_FEASIBLE",
                "structural_invalidation": 1.00,
                "structural_risk_pct": 4.7619047619,
            },
            "btc_context": {"verdict": "PASS"},
        }]
    }


def decision(action="DIRECT_ENTRY", actionable=True):
    return {
        "rows": [{
            "symbol": "AAAUSDT",
            "decision_id": "SD-1",
            "fast_strength_episode_id": "FSI-1",
            "action": action,
            "actionable_entry_shadow": actionable,
        }]
    }


def false_negative(price=1.05, at=NOW):
    return {
        "rows": [{
            "symbol": "AAAUSDT",
            "generation_id": "UG-1",
            "fast_strength_episode_id": "FSI-1",
            "last_price": price,
            "last_observed_at": at.isoformat(),
        }]
    }


def test_consumed_plan_freezes_fresh_shadow_plan_only_when_current_gates_actionable():
    snap, state, events = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(),
        decision(),
        false_negative(),
        evaluated_at=NOW,
    )
    assert snap["summary"]["registered"] == 1
    assert snap["summary"]["shadow_plan_frozen"] == 1
    row = snap["rows"][0]
    assert row["baseline_plan"]["disposition"] == "SUPPRESSED_CONSUMED_PLAN"
    assert row["shadow_plan"]["entry_reference"] == 1.05
    assert row["shadow_plan"]["structural_invalidation"] == 1.0
    assert row["shadow_plan"]["tp1"] > 1.05
    assert row["shadow_plan"]["decision_authority"] == "NONE"
    assert row["shadow_plan"]["immutable"] is True
    assert len(events) == 2
    assert len(state["registrations"]) == 1


def test_wait_retest_is_not_weakened_and_no_shadow_plan_is_frozen():
    snap, _, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(status="WAIT_RETEST", flow=False),
        decision(action="WAIT_RETEST", actionable=False),
        false_negative(),
        evaluated_at=NOW,
    )
    row = snap["rows"][0]
    assert row["state"] == "WAIT_CURRENT_QUALIFICATION"
    assert row["shadow_plan"] is None
    assert "CURRENT_DECISION_NOT_ACTIONABLE" in row["wait_reason_codes"]
    assert "CURRENT_FLOW_NOT_ACTIVE" in row["wait_reason_codes"]


def test_non_consumed_plan_is_not_registered():
    snap, _, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(consumed=False),
        qualification(),
        decision(),
        false_negative(),
        evaluated_at=NOW,
    )
    assert snap["summary"]["registered"] == 0




def test_decision_episode_identity_must_match_current_strength_episode():
    bad = decision()
    bad["rows"][0]["fast_strength_episode_id"] = "FSI-OLD"
    snap, _, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(),
        bad,
        false_negative(),
        evaluated_at=NOW,
    )
    row = snap["rows"][0]
    assert row["shadow_plan"] is None
    assert row["wait_reason_codes"] == ["FAST_DECISION_EPISODE_IDENTITY_NOT_CURRENT"]


def test_fast_strength_episode_identity_must_match_current_qualification():
    snap, _, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(episode="FSI-OLD"),
        decision(),
        false_negative(),
        evaluated_at=NOW,
    )
    row = snap["rows"][0]
    assert row["shadow_plan"] is None
    assert row["wait_reason_codes"] == ["FAST_STRENGTH_EPISODE_IDENTITY_NOT_CURRENT"]


def test_frozen_shadow_plan_is_immutable_and_tracks_forward_tp1_only_after_freeze():
    snap, state, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(),
        decision(),
        false_negative(),
        evaluated_at=NOW,
    )
    original_hash = snap["rows"][0]["shadow_plan"]["shadow_plan_sha256"]
    tp1 = snap["rows"][0]["shadow_plan"]["tp1"]

    later = NOW + timedelta(minutes=5)
    snap2, _, events2 = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(status="WAIT_RETEST", flow=False),
        decision(action="WAIT_RETEST", actionable=False),
        false_negative(price=tp1 * 1.001, at=later),
        prior_state=state,
        evaluated_at=later,
    )
    row = snap2["rows"][0]
    assert row["state"] == "SHADOW_PLAN_FROZEN"
    assert row["wait_reason_codes"] == []
    assert row["shadow_plan"]["shadow_plan_sha256"] == original_hash
    assert row["forward_outcome"]["state"] == "TP1_FIRST"
    assert snap2["summary"]["tp1_first"] == 1
    assert not any(e["event"] == "FRESH_SHADOW_PLAN_FROZEN" for e in events2)


def test_safety_boundary_is_research_only():
    snap, _, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(),
        decision(),
        false_negative(),
        evaluated_at=NOW,
    )
    assert snap["decision_authority"] == "NONE"
    assert snap["automatic_promotion"] is False
    assert snap["outcome_feedback_to_selection"] is False
    assert snap["admission_change"] is False
    assert snap["ready_mutation"] is False
    assert snap["paper_mutation"] is False
    assert snap["telegram_mutation"] is False
    assert snap["be_mutation"] is False
    assert snap["live_order_change"] is False
    assert snap["new_scheduler"] is False

def test_waiting_registration_closes_when_current_episode_is_superseded():
    _, state, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(status="WAIT_RETEST", flow=False),
        decision(action="WAIT_RETEST", actionable=False),
        false_negative(),
        evaluated_at=NOW,
    )
    newer_lifecycle = lifecycle()
    newer_lifecycle["rows"][0]["current_fast_strength_episode_id"] = "FSI-2"
    newer_qualification = qualification(status="WAIT_RETEST", episode="FSI-2", flow=False)
    newer_decision = decision(action="WAIT_RETEST", actionable=False)
    newer_decision["rows"][0]["fast_strength_episode_id"] = "FSI-2"

    snap, _, events = build_consumed_plan_requalification_shadow(
        [candidate()],
        newer_lifecycle,
        newer_qualification,
        newer_decision,
        false_negative(),
        prior_state=state,
        evaluated_at=NOW + timedelta(minutes=1),
    )
    by_id = {row["registration_id"]: row for row in snap["rows"]}
    old = by_id["UG-1|FSI-1"]
    assert old["state"] == "SUPERSEDED_BEFORE_REQUALIFICATION"
    assert old["superseded_by_registration_id"] == "UG-1|FSI-2"
    assert snap["summary"]["registered"] == 2
    assert snap["summary"]["waiting_current_qualification"] == 1
    assert snap["summary"]["superseded_before_requalification"] == 1
    assert any(
        event["event"] == "CONSUMED_PLAN_REQUALIFICATION_SUPERSEDED"
        and event["registration_id"] == "UG-1|FSI-1"
        for event in events
    )


def test_source_gap_does_not_falsely_supersede_waiting_registration():
    _, state, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(status="WAIT_RETEST", flow=False),
        decision(action="WAIT_RETEST", actionable=False),
        false_negative(),
        evaluated_at=NOW,
    )
    snap, _, events = build_consumed_plan_requalification_shadow(
        [candidate()],
        {"rows": []},
        {},
        {},
        false_negative(),
        prior_state=state,
        evaluated_at=NOW + timedelta(minutes=1),
    )
    row = snap["rows"][0]
    assert row["state"] == "WAIT_CURRENT_QUALIFICATION"
    assert snap["summary"]["waiting_current_qualification"] == 1
    assert snap["summary"]["superseded_before_requalification"] == 0
    assert not any(
        event["event"] == "CONSUMED_PLAN_REQUALIFICATION_SUPERSEDED"
        for event in events
    )

def test_frozen_plan_stays_frozen_when_source_lifecycle_disappears():
    _, state, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        lifecycle(),
        qualification(),
        decision(),
        false_negative(),
        evaluated_at=NOW,
    )
    later = NOW + timedelta(minutes=5)
    snap, _, _ = build_consumed_plan_requalification_shadow(
        [candidate()],
        {"rows": []},
        {},
        {},
        false_negative(price=1.06, at=later),
        prior_state=state,
        evaluated_at=later,
    )
    row = snap["rows"][0]
    assert row["state"] == "SHADOW_PLAN_FROZEN"
    assert row["wait_reason_codes"] == []
    assert row["shadow_plan"] is not None
    assert row["forward_outcome"]["state"] == "OPEN"

