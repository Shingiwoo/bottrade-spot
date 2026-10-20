"""Fail closed: current FAST Sonar lookup evidence is observation, never entry."""
from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.fast_admission_lifecycle_v1 import (
    build_fast_admission_lifecycle,
)

NOW = datetime(2026, 10, 21, 1, 0, tzinfo=UTC)


def fixture(*, age=7, minutes_since_ready=120, minutes_since_episode=5):
    ready_at = (NOW - timedelta(minutes=minutes_since_ready)).isoformat()
    strength_start = (NOW - timedelta(minutes=minutes_since_episode)).isoformat()
    candidates = [{
        "symbol": "PYTHUSDT", "signal_id": "SIG-1",
        "opportunity_id": "UO-1", "generation_id": "UG-1",
        "decision_at": ready_at,
        "plan": {"lane": "FAST", "generation_id": "UG-1", "decision_at": ready_at},
        "canonical_ready": True, "immutable": True, "plan_hash": "HASH",
    }]
    gate = [{
        "signal_id": "SIG-1", "symbol": "PYTHUSDT",
        "gate_admitted": False, "decision_id": None,
        "reason_codes": ["SONAR_DECISION_MISSING"],
        "decision_snapshot_age_seconds": age,
        "decision_max_age_seconds": 120,
    }]
    strength = {
        "evaluated_at": NOW.isoformat(),
        "rows": [{"symbol": "PYTHUSDT", "active": True,
                  "episode_id": "FSI-1", "episode_started_at": strength_start}],
    }
    return candidates, gate, strength


def first(*items):
    out = build_fast_admission_lifecycle(*items, evaluated_at=NOW)
    return out, out["active_gate_diagnostics"]["missing_sonar_asof"]


def test_fresh_consumer_missing_does_not_mean_permanent_sonar_failure():
    a = fixture()
    original = deepcopy(a)
    out, missing = first(*a)
    c = missing["cases"][0]
    assert missing["active_missing_count"] == 1
    assert missing["fresh_snapshot_missing_count"] == 1
    assert missing["ready_predates_episode_count"] == 1
    assert c["sonar_snapshot_status"] == "SNAPSHOT_FRESH_AS_OF_CONSUMER"
    assert c["ready_episode_relation"] == "READY_PRECEDES_CURRENT_EPISODE"
    assert c["original_gate_identity_verified"] and c["original_strength_episode_verified"]
    assert not c["entry_authorized"] and c["later_sonar_state_not_used"]
    assert out["counts"]["active_decision_missing"] == 1
    assert out["counts"]["active_decision_covered"] == 0
    assert out["rows"][0]["gate_admitted"] is False
    assert a == original


def test_fresh_current_plan_with_missing_decision_still_blocked():
    out, missing = first(*fixture(minutes_since_ready=2, minutes_since_episode=5))
    assert missing["cases"][0]["ready_episode_relation"] == "READY_NOT_EARLIER_THAN_EPISODE"
    assert missing["ready_predates_episode_count"] == 0
    assert out["rows"][0]["admission_evaluated"] is False


def test_stale_or_future_decision_snapshot_does_not_claim_freshness():
    for seconds in [200, -20]:
        out, missing = first(*fixture(age=seconds))
        assert missing["cases"][0]["sonar_snapshot_status"] == "SNAPSHOT_STALE_OR_FUTURE_AS_OF_CONSUMER"
        assert missing["fresh_snapshot_missing_count"] == 0
        assert out["counts"]["active_decision_missing"] == 1


def test_gate_identity_or_timestamp_unverified_does_not_infer():
    a = fixture()
    a[1][0]["symbol"] = "DIFFERENT"
    a[1][0]["decision_snapshot_age_seconds"] = "bad"
    _, missing = first(*a)
    c = missing["cases"][0]
    assert c["original_gate_identity_verified"] is False
    assert c["sonar_snapshot_status"] == "SNAPSHOT_AGE_UNVERIFIED"
    assert c["gate_result"] == "SONAR_DECISION_MISSING_AS_OF_CONSUMER"


def test_missing_old_generation_is_excluded_from_current_snapshot_evidence():
    candidates, gates, strength = fixture()
    old = deepcopy(candidates[0])
    old["signal_id"] = "SIG-OLD"
    old["decision_at"] = (NOW - timedelta(days=3)).isoformat()
    old["generation_id"] = "UG-OLD"
    old["plan"] = {"lane": "FAST", "generation_id": "UG-OLD", "decision_at": old["decision_at"]}
    candidates.append(old)
    gates.append({**gates[0], "signal_id": "SIG-OLD"})
    out, missing = first(candidates, gates, strength)
    assert missing["active_missing_count"] == 1
    assert missing["cases"][0]["signal_id"] == "SIG-1"
    assert out["counts"]["raw_sonar_decision_missing_rows"] == 2
    assert out["counts"]["active_decision_missing"] == 1


def test_sonar_wait_covered_is_never_mislabeled_missing():
    candidates, gates, strength = fixture()
    gates[0]["reason_codes"] = ["SONAR_ACTION_NOT_ENTRY", "SONAR_NOT_ACTIONABLE"]
    gates[0]["decision_id"] = "SD-1"
    gates[0]["decision_action"] = "WAIT_RECLAIM"
    out, missing = first(candidates, gates, strength)
    assert missing["active_missing_count"] == 0
    assert missing["cases"] == []
    assert out["counts"]["active_decision_covered"] == 1
    assert out["counts"]["active_decision_missing"] == 0
    assert out["rows"][0]["gate_admitted"] is False
