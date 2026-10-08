from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.sonar_generation_request_v1 import (
    GENERATION_REQUEST_READY,
    MODEL,
    WAIT_EPISODE_IDENTITY,
    WAIT_NOT_ACTIONABLE,
    WAIT_OPPORTUNITY_BINDING,
    WAIT_STALE,
    build_generation_request_registry,
)

T0 = datetime(2026, 10, 7, 8, 30, tzinfo=UTC)


def iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def decision(
    *,
    symbol: str = "AAAUSDT",
    episode_id: str = "FSI-A",
    decision_id: str = "SD-A",
    action: str = "DIRECT_ENTRY",
    actionable: bool = True,
    evaluated_at: datetime = T0,
    stage: str = "EARLY_EXPANSION_OR_BASE",
    flow_pass: bool = True,
):
    return {
        "model": "SPOT_V4_SONAR_ENTRY_DECISION_V1",
        "schema_version": "1.2.0",
        "symbol": symbol,
        "decision_id": decision_id,
        "decision_at": iso(evaluated_at),
        "evaluated_at": iso(evaluated_at),
        "fast_strength_episode_id": episode_id,
        "fast_strength_context": {
            "active": True,
            "episode_id": episode_id,
            "episode_started_at": iso(evaluated_at - timedelta(seconds=30)),
        },
        "action": action,
        "actionable_entry_shadow": actionable,
        "entry_mode": "EARLY",
        "candidate_stage": stage,
        "flow": {"pass": flow_pass},
        "decision_snapshot": {"price_at_decision": 1.0},
    }


def decisions(*rows):
    return {
        "model": "SPOT_V4_SONAR_ENTRY_DECISION_V1_FRESH_REGISTRY",
        "schema_version": "1.2.0",
        "evaluated_at": iso(T0),
        "max_age_seconds": 120,
        "rows": list(rows),
    }


def strength(
    *,
    symbol: str = "AAAUSDT",
    episode_id: str = "FSI-A",
    active: bool = True,
    observed_at: datetime = T0,
):
    return {
        "model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
        "schema_version": "1.0.0",
        "evaluated_at": iso(observed_at),
        "rows": [
            {
                "model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
                "symbol": symbol,
                "active": active,
                "episode_id": episode_id,
                "episode_started_at": iso(observed_at - timedelta(minutes=1)),
                "observed_at": iso(observed_at),
            }
        ],
    }


def opportunity(
    *,
    symbol: str = "AAAUSDT",
    episode_id: str = "FSI-A",
    opportunity_id: str = "UO-A",
    evaluated_at: datetime = T0,
):
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.4.0",
        "evaluated_at": iso(evaluated_at),
        "opportunities": [
            {
                "symbol": symbol,
                "opportunity_id": opportunity_id,
                "source_class": "FAST_STRENGTH_ONLY",
                "source_provenance": [
                    {
                        "source": "FAST_STRENGTH",
                        "symbol": symbol,
                        "observed_at": iso(evaluated_at),
                        "payload": {
                            "episode_id": episode_id,
                            "active": True,
                        },
                    }
                ],
            }
        ],
    }


def build(d=None, s=None, o=None, *, now=T0, prior=None):
    return build_generation_request_registry(
        decision_payload=d or decisions(decision()),
        fast_strength_payload=s or strength(),
        opportunity_payload=o or opportunity(),
        prior_state=prior,
        evaluated_at=now,
    )


def test_s2_exact_binding_produces_deterministic_request_without_mutation():
    snapshot, state, events = build()
    assert snapshot["model"] == MODEL
    assert snapshot["counts"]["generation_requests_ready"] == 1
    row = snapshot["rows"][0]
    assert row["state"] == GENERATION_REQUEST_READY
    assert row["request_ready"] is True
    assert row["request_id"].startswith("SGR-")
    assert row["opportunity_id"] == "UO-A"
    assert row["fast_strength_episode_id"] == "FSI-A"
    assert row["sonar_decision_id"] == "SD-A"
    assert row["generation_id"] is None
    assert row["market_context_id"] is None
    assert row["creates_generation"] is False
    assert snapshot["creates_generation"] is False
    assert snapshot["creates_ready"] is False
    assert snapshot["creates_paper_signal"] is False
    assert snapshot["live_order_change"] is False
    assert state["rows"][0]["request_id"] == row["request_id"]
    assert events[0]["event"] == "GENERATION_REQUEST_READY"


def test_s2_same_identity_is_idempotent_and_does_not_emit_duplicate_event():
    snapshot1, state1, _ = build()
    snapshot2, _, events2 = build(prior=state1)
    assert snapshot2["rows"][0]["request_id"] == snapshot1["rows"][0]["request_id"]
    assert events2 == []


def test_s2_wait_action_never_requests_generation():
    d = decisions(
        decision(action="WAIT_RETEST", actionable=False)
    )
    snapshot, _, _ = build(d=d)
    row = snapshot["rows"][0]
    assert row["state"] == WAIT_NOT_ACTIONABLE
    assert row["request_id"] is None
    assert snapshot["counts"]["generation_requests_ready"] == 0


def test_s2_missing_flow_fails_closed_even_if_action_flag_is_actionable():
    d = decisions(decision(flow_pass=False))
    snapshot, _, _ = build(d=d)
    row = snapshot["rows"][0]
    assert row["state"] == WAIT_NOT_ACTIONABLE
    assert "SONAR_IMMEDIATE_FLOW_NOT_ACTIVE" in row["reason_codes"]


def test_s2_chase_or_failed_stage_cannot_request_generation():
    for stage in ("VERTICAL_CHASE", "FAILED_RECLAIM", "POST_EXPANSION_RETEST"):
        d = decisions(decision(stage=stage))
        snapshot, _, _ = build(d=d)
        assert snapshot["rows"][0]["state"] == WAIT_NOT_ACTIONABLE
        assert snapshot["counts"]["generation_requests_ready"] == 0


def test_s2_stale_decision_fails_closed():
    old = T0 - timedelta(seconds=121)
    d = decisions(decision(evaluated_at=old))
    snapshot, _, _ = build(d=d, now=T0)
    row = snapshot["rows"][0]
    assert row["state"] == WAIT_STALE
    assert "SONAR_DECISION_STALE" in row["reason_codes"]


def test_s2_stale_strength_fails_closed():
    old = T0 - timedelta(seconds=121)
    s = strength(observed_at=old)
    d = decisions(decision(evaluated_at=T0, episode_id="FSI-A"))
    snapshot, _, _ = build(d=d, s=s, now=T0)
    row = snapshot["rows"][0]
    assert row["state"] == WAIT_STALE
    assert "FAST_STRENGTH_STALE" in row["reason_codes"]


def test_s2_current_strength_episode_mismatch_fails_closed():
    s = strength(episode_id="FSI-B")
    snapshot, _, _ = build(s=s)
    row = snapshot["rows"][0]
    assert row["state"] == WAIT_EPISODE_IDENTITY
    assert "FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH" in row["reason_codes"]


def test_s2_symbol_only_opportunity_match_is_forbidden():
    o = opportunity(episode_id="FSI-OLD")
    snapshot, _, _ = build(o=o)
    row = snapshot["rows"][0]
    assert row["state"] == WAIT_OPPORTUNITY_BINDING
    assert row["opportunity_id"] is None
    assert row["identity_policy"]["symbol_only_join"] is False
    assert snapshot["counts"]["generation_requests_ready"] == 0


def test_s2_duplicate_exact_episode_opportunity_binding_fails_closed():
    o = opportunity()
    dup = deepcopy(o["opportunities"][0])
    dup["opportunity_id"] = "UO-B"
    o["opportunities"].append(dup)
    snapshot, _, _ = build(o=o)
    row = snapshot["rows"][0]
    assert row["state"] == WAIT_EPISODE_IDENTITY
    assert row["matching_opportunity_count"] == 2
    assert "FAST_STRENGTH_EPISODE_BINDS_MULTIPLE_OPPORTUNITIES" in row["reason_codes"]


def test_s2_breakout_confirmation_is_eligible():
    d = decisions(decision(action="BREAKOUT_CONFIRMATION"))
    snapshot, _, _ = build(d=d)
    assert snapshot["rows"][0]["state"] == GENERATION_REQUEST_READY
    assert snapshot["rows"][0]["sonar_action"] == "BREAKOUT_CONFIRMATION"
