from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.fast_strength_first_admission_v1 import (
    FastStrengthFirstConfig,
    MODE_PAPER_ENFORCE,
    MODE_SHADOW,
    evaluate_fast_admission,
)
from screener_v33.spot_v4.sonar_entry_decision_v1 import build_decision_snapshot
from screener_v33.spot_v4.telegram_presentation_v2 import render_ready_lifecycle
from screener_v33.spot_v4.canonical_signal_dev_paper_v1 import decision_packet, update_packet


NOW = datetime(2026, 9, 28, 1, 0, tzinfo=UTC)


def ready(
    lane="FAST",
    symbol="AAAUSDT",
    generation="UG-1",
    ready_at=None,
):
    ready_at = ready_at or (NOW - timedelta(minutes=1)).isoformat()
    return {
        "symbol": symbol,
        "generation_id": generation,
        "ready_at": ready_at,
        "plan": {
            "lane": lane,
            "generation_id": generation,
            "decision_at": ready_at,
        },
    }


def decision(
    action="DIRECT_ENTRY",
    *,
    symbol="AAAUSDT",
    age=30,
    actionable=True,
    stage="HEALTHY_CONTINUATION",
    major=None,
):
    at = NOW - timedelta(seconds=age)
    row = {
        "symbol": symbol,
        "action": action,
        "actionable_entry_shadow": actionable,
        "decision_id": "SD-1",
        "decision_at": at.isoformat(),
        "evaluated_at": at.isoformat(),
        "decision_lane": "FRESH",
        "candidate_stage": stage,
        "flow": {"pass": True},
        "relative_strength": {"verdict": "STRONG"},
        "sonar_context": {
            "micro_state": "EARLY_ARMED",
            "activity_state": "ACTIVE",
            "sonar_state": "ARMED",
        },
    }
    if major:
        row["major_mover_fast"] = major
    return {
        "model": "SPOT_V4_SONAR_ENTRY_DECISION_V1",
        "evaluated_at": at.isoformat(),
        "rows": [row],
    }


def cfg(mode=MODE_PAPER_ENFORCE):
    return FastStrengthFirstConfig(
        mode=mode,
        require_sonar_actionable=True,
        decision_max_age_seconds=120,
        fail_closed_on_decision_missing=True,
    )


def test_fast_direct_entry_admits():
    out = evaluate_fast_admission(ready(), decision(), now=NOW, config=cfg())
    assert out["gate_admitted"] is True
    assert out["episode_binding"] == "UG-1|SD-1"


def test_fast_plan_already_past_tp1_is_suppressed_at_admission():
    payload = decision()
    payload["rows"][0]["decision_snapshot"] = {"price_at_decision": 1.05}
    row = ready()
    row["plan"]["targets"] = [{"level": 1, "price": 1.04}]
    row["plan"]["invalidation"] = {"structural_price": 0.97}
    out = evaluate_fast_admission(row, payload, now=NOW, config=cfg())
    assert out["gate_admitted"] is False
    assert "FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION" in out["reason_codes"]


def test_fast_breakout_confirmation_admits():
    out = evaluate_fast_admission(
        ready(), decision("BREAKOUT_CONFIRMATION"), now=NOW, config=cfg()
    )
    assert out["gate_admitted"] is True


def test_fast_wait_retest_suppresses():
    out = evaluate_fast_admission(
        ready(), decision("WAIT_RETEST", actionable=False), now=NOW, config=cfg()
    )
    assert out["gate_admitted"] is False
    assert "SONAR_ACTION_NOT_ENTRY" in out["reason_codes"]


def test_fast_wait_reclaim_suppresses():
    out = evaluate_fast_admission(
        ready(), decision("WAIT_RECLAIM", actionable=False), now=NOW, config=cfg()
    )
    assert out["gate_admitted"] is False


def test_fast_chase_suppresses():
    out = evaluate_fast_admission(
        ready(), decision("CHASE", actionable=False, stage="VERTICAL_CHASE"),
        now=NOW, config=cfg()
    )
    assert out["gate_admitted"] is False
    assert "SONAR_STAGE_NOT_ENTRYABLE" in out["reason_codes"]


def test_fast_invalid_suppresses():
    out = evaluate_fast_admission(
        ready(), decision("INVALID", actionable=False), now=NOW, config=cfg()
    )
    assert out["gate_admitted"] is False


def test_fast_stale_decision_suppresses():
    out = evaluate_fast_admission(
        ready(), decision(age=121), now=NOW, config=cfg()
    )
    assert out["gate_admitted"] is False
    assert "SONAR_DECISION_EVALUATION_STALE" in out["reason_codes"]


def test_stable_old_episode_with_fresh_revalidation_admits():
    payload = decision(age=10)
    payload["rows"][0]["decision_at"] = (NOW - timedelta(minutes=15)).isoformat()
    out = evaluate_fast_admission(ready(), payload, now=NOW, config=cfg())
    assert out["gate_admitted"] is True
    assert out["decision_episode_age_seconds"] == 900.0


def test_fast_missing_decision_fail_closed():
    out = evaluate_fast_admission(ready(), {}, now=NOW, config=cfg())
    assert out["gate_admitted"] is False
    assert "SONAR_DECISION_MISSING" in out["reason_codes"]




def test_actionable_without_current_leader_strength_is_suppressed():
    payload = decision()
    payload["rows"][0]["sonar_context"]["micro_state"] = "NORMAL"
    out = evaluate_fast_admission(ready(), payload, now=NOW, config=cfg())
    assert out["gate_admitted"] is False
    assert "FAST_CURRENT_LEADER_STRENGTH_MISSING" in out["reason_codes"]


def test_major_mover_strength_can_admit_without_micro_early_armed():
    payload = decision(
        major={
            "eligible": True,
            "badge": "⚡ MAJOR MOVER FAST",
            "subtype": "SQUEEZE",
            "provenance_only": True,
        }
    )
    payload["rows"][0]["sonar_context"]["micro_state"] = "NORMAL"
    out = evaluate_fast_admission(ready(), payload, now=NOW, config=cfg())
    assert out["gate_admitted"] is True
    assert out["strength_discovery_path"] == "MAJOR_MOVER"
    assert out["major_mover_fast"]["subtype"] == "SQUEEZE"


def test_immediate_flow_and_rs_are_required_for_fast_authority():
    payload = decision()
    payload["rows"][0]["flow"]["pass"] = False
    out = evaluate_fast_admission(ready(), payload, now=NOW, config=cfg())
    assert out["gate_admitted"] is False
    assert "FAST_IMMEDIATE_FLOW_NOT_ACTIVE" in out["reason_codes"]

    payload = decision()
    payload["rows"][0]["relative_strength"]["verdict"] = "NEUTRAL"
    out = evaluate_fast_admission(ready(), payload, now=NOW, config=cfg())
    assert out["gate_admitted"] is False
    assert "FAST_RS_NOT_STRONG" in out["reason_codes"]


def test_medium_and_swing_unchanged():
    for lane in ("MEDIUM", "SWING"):
        out = evaluate_fast_admission(ready(lane=lane), {}, now=NOW, config=cfg())
        assert out["gate_applies"] is False
        assert out["gate_admitted"] is True
        assert out["reason_codes"] == ["NON_FAST_UNCHANGED"]


def test_shadow_observes_but_does_not_suppress():
    out = evaluate_fast_admission(
        ready(),
        decision("WAIT_RETEST", actionable=False),
        now=NOW,
        config=cfg(MODE_SHADOW),
    )
    assert out["gate_admitted"] is True
    assert out["shadow_would_admit"] is False


def _qual(status="EARLY_ENTRY_VALID", stage="HEALTHY_CONTINUATION", precursor_state="HYPER_ARMED", activity="ACTIVE"):
    return {
        "symbol": "QNTUSDT",
        "qualification_status": status,
        "candidate_stage": stage,
        "reason_codes": [],
        "decision_snapshot": {"price_at_decision": 190.0},
        "relative_strength": {"verdict": "STRONG", "rs_slope_1h_pp": 1.2},
        "flow": {"pass": True},
        "extension": {"chase": False},
        "support_resistance": {"inside_active_resistance": False},
        "target_feasibility": {"status": "STRUCTURALLY_FEASIBLE"},
        "btc_context": {"verdict": "PASS"},
        "sonar_context": {"activity_state": activity, "motion_lane": "FRESH", "major_mover_state": precursor_state},
        "major_mover_precursor": {
            "state": precursor_state,
            "feature_families": ["CATALYST", "IMMEDIATE_FLOW", "RELATIVE_STRENGTH"],
            "catalyst": {"fresh": True},
            "positioning": {"state": "NOT_CONFIRMED"},
        },
    }


def test_qnt_like_actionable_major_mover_gets_badge():
    snap, _, _ = build_decision_snapshot({"rows": [_qual()]}, evaluated_at=NOW)
    row = snap["rows"][0]
    assert row["action"] == "DIRECT_ENTRY"
    assert row["major_mover_fast"]["eligible"] is True
    assert row["major_mover_fast"]["subtype"] == "CATALYST_BREAKOUT"
    assert row["major_mover_fast"]["badge"] == "⚡ MAJOR MOVER FAST"


def test_major_mover_vertical_chase_never_badged_actionable():
    q = _qual(status="CHASE", stage="VERTICAL_CHASE")
    snap, _, _ = build_decision_snapshot({"rows": [q]}, evaluated_at=NOW)
    row = snap["rows"][0]
    assert row["action"] == "CHASE"
    assert row["major_mover_fast"]["eligible"] is False


def test_major_mover_failed_reclaim_never_badged_actionable():
    q = _qual(status="WAIT_RECLAIM", stage="FAILED_RECLAIM")
    snap, _, _ = build_decision_snapshot({"rows": [q]}, evaluated_at=NOW)
    row = snap["rows"][0]
    assert row["action"] == "WAIT_RECLAIM"
    assert row["major_mover_fast"]["eligible"] is False


def test_second_leg_actionable_gets_second_leg_badge():
    q = _qual(status="SECOND_LEG_ARMED", activity="SECOND_LEG")
    snap, _, _ = build_decision_snapshot({"rows": [q]}, evaluated_at=NOW)
    row = snap["rows"][0]
    assert row["action"] == "DIRECT_ENTRY"
    assert row["major_mover_fast"]["eligible"] is True
    assert row["major_mover_fast"]["subtype"] == "SECOND_LEG"


def test_telegram_renders_major_mover_badge_as_presentation_only():
    signal = {
        "signal_id": "BSP-test",
        "symbol": "QNTUSDT",
        "decision_at": NOW.isoformat(),
        "strategy_id": "BREAKOUT",
        "lane": "FAST",
        "profile_id": "FAST_EXPLOSIVE",
        "entry_reference": 190.0,
        "invalid_below": 180.0,
        "targets": [{"level": 1, "label": "TP1", "price": 200.0}],
        "first_hit_at": {"TP1": None},
        "state": "READY",
        "highest_tp_hit": 0,
        "major_mover_fast": {
            "eligible": True,
            "badge": "⚡ MAJOR MOVER FAST",
            "subtype": "CATALYST_BREAKOUT",
            "provenance_only": True,
        },
    }
    rendered = render_ready_lifecycle(
        decision_packet(signal), update_packet(signal), public_signal_id="BS#1"
    )
    assert "MAJOR MOVER FAST · CATALYST_BREAKOUT" in rendered


def _strength_payload(
    episode_id="FSI-1",
    *,
    age=20,
    episode_started_age=300,
):
    at = NOW - timedelta(seconds=age)
    episode_started_at = NOW - timedelta(seconds=episode_started_age)
    return {
        "model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
        "evaluated_at": at.isoformat(),
        "rows": [{
            "symbol": "AAAUSDT",
            "active": True,
            "episode_id": episode_id,
            "episode_seq": 1,
            "episode_started_at": episode_started_at.isoformat(),
        }],
    }


def test_fast_episode_identity_match_admits_and_extends_binding():
    payload = decision()
    payload["rows"][0]["fast_strength_episode_id"] = "FSI-1"
    payload["rows"][0]["fast_strength_context"] = {"active": True, "episode_id": "FSI-1"}
    out = evaluate_fast_admission(
        ready(),
        payload,
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is True
    assert out["episode_binding"] == "UG-1|FSI-1|SD-1"
    assert out["decision_fast_strength_episode_id"] == "FSI-1"


def test_fast_old_ready_cannot_rebind_to_newer_strength_episode():
    payload = decision()
    payload["rows"][0]["fast_strength_episode_id"] = "FSI-NEW"
    payload["rows"][0]["fast_strength_context"] = {
        "active": True,
        "episode_id": "FSI-NEW",
    }
    row = ready(
        ready_at=(NOW - timedelta(days=7)).isoformat(),
    )
    out = evaluate_fast_admission(
        row,
        payload,
        fast_strength_payload=_strength_payload(
            "FSI-NEW",
            episode_started_age=180,
        ),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert (
        "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN"
        in out["reason_codes"]
    )
    assert out["ready_plan_age_seconds"] == 7 * 24 * 3600
    assert out["episode_binding_policy"].endswith("_V2")


def test_fast_strength_episode_start_missing_fails_closed():
    payload = decision()
    payload["rows"][0]["fast_strength_episode_id"] = "FSI-1"
    payload["rows"][0]["fast_strength_context"] = {
        "active": True,
        "episode_id": "FSI-1",
    }
    strength = _strength_payload("FSI-1")
    strength["rows"][0].pop("episode_started_at")
    out = evaluate_fast_admission(
        ready(),
        payload,
        fast_strength_payload=strength,
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "FAST_STRENGTH_EPISODE_STARTED_AT_MISSING" in out["reason_codes"]


def test_fast_episode_identity_mismatch_fails_closed():
    payload = decision()
    payload["rows"][0]["fast_strength_episode_id"] = "FSI-OLD"
    payload["rows"][0]["fast_strength_context"] = {"active": True, "episode_id": "FSI-OLD"}
    out = evaluate_fast_admission(
        ready(),
        payload,
        fast_strength_payload=_strength_payload("FSI-NEW"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH" in out["reason_codes"]


def test_current_fast_episode_requires_decision_identity():
    out = evaluate_fast_admission(
        ready(),
        decision(),
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "FAST_STRENGTH_EPISODE_IDENTITY_MISSING" in out["reason_codes"]

def _sonar_ready(*, decision_id="SD-1", episode_id="FSI-1", ready_at=None):
    row = ready(ready_at=ready_at)
    row["opportunity_id"] = "UO-SONAR"
    row["signal_id"] = "BSP-S5"
    row["plan_hash"] = "PLANHASH-S5"
    row["plan"]["signal_id"] = "BSP-S5"
    row["plan"]["opportunity_id"] = "UO-SONAR"
    row["plan"]["sonar_lineage"] = {
        "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
        "opportunity_id": "UO-SONAR",
        "generation_id": "UG-1",
        "sonar_request_id": "SGR-1",
        "sonar_decision_id": decision_id,
        "fast_strength_episode_id": episode_id,
        "sonar_action": "DIRECT_ENTRY",
        "decision_authority": "NONE",
        "used_for_ready_decision": False,
    }
    return row


def _decision_with_episode(*, decision_id="SD-1", episode_id="FSI-1", action="DIRECT_ENTRY", actionable=True, age=30):
    payload = decision(action, actionable=actionable, age=age)
    payload["rows"][0]["decision_id"] = decision_id
    payload["rows"][0]["fast_strength_episode_id"] = episode_id
    payload["rows"][0]["fast_strength_context"] = {"active": True, "episode_id": episode_id}
    return payload


def test_s5_sonar_ready_exact_decision_lineage_admits():
    out = evaluate_fast_admission(
        _sonar_ready(),
        _decision_with_episode(),
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is True
    assert out["lineage_match_mode"] == "EXACT_DECISION"
    assert out["decision_lookup_mode"] == "SYMBOL_CANDIDATE_EXACT_LINEAGE_VALIDATED"
    assert out["exact_lineage_binding"] == "UO-SONAR|UG-1|FSI-1|SD-1"
    assert out["canonical_ready_signal_id"] == "BSP-S5"
    assert out["canonical_plan_hash"] == "PLANHASH-S5"
    assert out["source_generation_id"] == "UG-1"
    assert out["opportunity_id"] == "UO-SONAR"
    assert out["admission_evaluated_at"] == NOW.isoformat().replace("+00:00", "Z")


def test_s5_same_episode_superseding_actionable_decision_is_allowed():
    out = evaluate_fast_admission(
        _sonar_ready(decision_id="SD-OLD"),
        _decision_with_episode(decision_id="SD-NEW"),
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is True
    assert out["lineage_match_mode"] == "SAME_EPISODE_SUPERSEDING_DECISION"
    assert out["lineage_source_decision_id"] == "SD-OLD"
    assert out["decision_id"] == "SD-NEW"


def test_s5_current_wait_same_episode_remains_suppressed():
    out = evaluate_fast_admission(
        _sonar_ready(),
        _decision_with_episode(action="WAIT_RECLAIM", actionable=False),
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "SONAR_CURRENTLY_NOT_ACTIONABLE" in out["reason_codes"]


def test_s5_stale_current_decision_has_explicit_reason():
    out = evaluate_fast_admission(
        _sonar_ready(),
        _decision_with_episode(age=121),
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "SONAR_DECISION_STALE" in out["reason_codes"]


def test_s5_new_strength_episode_requires_fresh_generation():
    out = evaluate_fast_admission(
        _sonar_ready(episode_id="FSI-OLD"),
        _decision_with_episode(decision_id="SD-NEW", episode_id="FSI-NEW"),
        fast_strength_payload=_strength_payload("FSI-NEW"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "SONAR_EPISODE_MISMATCH" in out["reason_codes"]
    assert "FAST_PLAN_REQUIRES_FRESH_GENERATION" in out["reason_codes"]


def test_s5_sonar_generation_missing_exact_lineage_fails_closed():
    row = _sonar_ready()
    row["plan"]["sonar_lineage"]["fast_strength_episode_id"] = None
    out = evaluate_fast_admission(
        row,
        _decision_with_episode(),
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "SONAR_LINEAGE_MISSING" in out["reason_codes"]


def test_s5_legacy_fast_ready_semantics_remain_compatible():
    out = evaluate_fast_admission(
        ready(),
        _decision_with_episode(),
        fast_strength_payload=_strength_payload("FSI-1"),
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is True
    assert out["sonar_lineage_required"] is False
    assert out["decision_lookup_mode"] == "SYMBOL_CURRENT_DECISION"

def test_s5_missing_current_strength_episode_does_not_claim_fresh_generation_required():
    out = evaluate_fast_admission(
        _sonar_ready(),
        _decision_with_episode(),
        fast_strength_payload={"model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1", "evaluated_at": NOW.isoformat(), "rows": []},
        now=NOW,
        config=cfg(),
    )
    assert out["gate_admitted"] is False
    assert "FAST_STRENGTH_CURRENT_EPISODE_MISSING" in out["reason_codes"]
    assert "FAST_PLAN_REQUIRES_FRESH_GENERATION" not in out["reason_codes"]

