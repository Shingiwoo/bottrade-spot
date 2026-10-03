from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from screener_v33.spot_v4.sonar_evidence_lineage_v1 import (
    MODEL,
    build_lineage_snapshot,
)

ROOT = Path(__file__).resolve().parents[1]
T0 = datetime(2026, 10, 3, 1, 30, tzinfo=UTC)


def iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def episode(
    episode_id: str,
    symbol: str,
    first_seen: datetime,
    *,
    sonar_state: str = "BUILDING",
    opportunity_id: str | None = None,
    generation_id: str | None = None,
    generation_instance_id: str | None = None,
    history=(),
):
    joined = opportunity_id is not None
    return {
        "episode_id": episode_id,
        "symbol": symbol,
        "bridge_first_seen_at": iso(first_seen),
        "internal_peak_state": sonar_state,
        "internal_current_state": {"sonar_state": sonar_state},
        "current_opportunity_id": opportunity_id,
        "current_generation_id": generation_id,
        "current_generation_instance_id": generation_instance_id,
        "current_generation_started_at": iso(first_seen) if generation_id else None,
        "current_bs_join": {
            "status": "JOINED_CURRENT_OPPORTUNITY" if joined else "NO_CURRENT_OPPORTUNITY",
            "relation": "EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE" if joined else None,
            "generation_binding_status": "BOUND_EVIDENCE_WITHIN_GENERATION" if generation_id else "NO_ACTIVE_GENERATION",
            "symbol_only_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
        },
        "current_bs_source_status": {},
        "bs_binding_history": list(history),
    }


def bridge(*rows):
    return {
        "model": "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1",
        "schema_version": "1.1.0",
        "episodes": list(rows),
    }


def activate():
    return build_lineage_snapshot(
        bridge_snapshot=bridge(),
        prior_state=None,
        evaluated_at=T0,
    )[1]


def test_s2_activation_is_forward_only_and_does_not_backfill():
    old = episode("EE-OLD", "OLDUSDT", T0 - timedelta(seconds=1), sonar_state="ARMED")
    snapshot, state, events = build_lineage_snapshot(
        bridge_snapshot=bridge(old),
        prior_state=None,
        evaluated_at=T0,
    )
    assert snapshot["model"] == MODEL
    assert snapshot["activation_watermark"] == iso(T0)
    assert snapshot["summary"]["lineage_count"] == 0
    assert state["lineages"] == {}
    assert events == []
    assert snapshot["policy"]["historical_backfill"] is False


def test_s2_accepts_post_activation_internal_detection_for_pre_activation_external_episode():
    state0 = activate()
    ep = episode(
        "EE-BOUNDARY",
        "DYDXUSDT",
        T0 - timedelta(seconds=2),
        sonar_state="BUILDING",
    )
    ep["internal_current_state"] = {"sonar_state": ""}
    ep["internal_peak_state"] = "BUILDING"
    ep["internal_bridge_first_seen_at"] = iso(T0 + timedelta(minutes=2))

    snapshot, _, events = build_lineage_snapshot(
        bridge_snapshot=bridge(ep),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=3),
    )

    assert snapshot["summary"]["lineage_count"] == 1
    row = snapshot["rows"][0]
    assert row["registration_basis"] == "INTERNAL_BRIDGE_FIRST_SEEN_POST_ACTIVATION"
    assert row["registration_evidence_at"] == iso(T0 + timedelta(minutes=2))
    assert row["bridge_first_seen_at"] == iso(T0 - timedelta(seconds=2))
    assert row["registration_qualifying_sonar_state"] == "BUILDING"
    assert events[0]["event"] == "LINEAGE_REGISTERED"


def test_s2_rejects_pre_activation_episode_when_internal_detection_is_also_pre_activation():
    state0 = activate()
    ep = episode(
        "EE-OLD-INTERNAL",
        "OLDINTUSDT",
        T0 - timedelta(minutes=2),
        sonar_state="ARMED",
    )
    ep["internal_bridge_first_seen_at"] = iso(T0 - timedelta(seconds=1))
    snapshot, state, events = build_lineage_snapshot(
        bridge_snapshot=bridge(ep),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=1),
    )
    assert snapshot["summary"]["lineage_count"] == 0
    assert state["lineages"] == {}
    assert events == []


def test_s2_rejects_future_internal_registration_evidence():
    state0 = activate()
    ep = episode(
        "EE-FUTURE-INTERNAL",
        "FUTINTUSDT",
        T0 - timedelta(seconds=2),
        sonar_state="BUILDING",
    )
    ep["internal_bridge_first_seen_at"] = iso(T0 + timedelta(minutes=5))
    snapshot, _, events = build_lineage_snapshot(
        bridge_snapshot=bridge(ep),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=1),
    )
    assert snapshot["summary"]["lineage_count"] == 0
    assert events == []


def test_s2_registers_stable_exact_episode_symbol_lineage():
    state0 = activate()
    ep = episode(
        "EE-A",
        "AAAUSDT",
        T0 + timedelta(seconds=1),
        sonar_state="ARMED",
        opportunity_id="UO-A",
        generation_id="UG-A",
        generation_instance_id="GI-A",
    )
    snapshot, _, events = build_lineage_snapshot(
        bridge_snapshot=bridge(ep),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=1),
    )
    row = snapshot["rows"][0]
    assert row["persistent_opportunity_lineage_id"].startswith("SEL-")
    assert row["registration_identity"] == "EE-A|AAAUSDT"
    assert row["opportunity_ids_seen"] == ["UO-A"]
    assert row["generation_ids_seen"] == ["UG-A"]
    assert row["identity_policy"]["symbol_only_join"] is False
    assert snapshot["policy"]["creates_generation"] is False
    assert snapshot["policy"]["ready_mutation"] is False
    assert events[0]["event"] == "LINEAGE_REGISTERED"


def test_s2_opportunity_and_generation_rebind_preserve_lineage():
    state0 = activate()
    first = episode(
        "EE-B",
        "BBBUSDT",
        T0 + timedelta(seconds=1),
        sonar_state="BUILDING",
        opportunity_id="UO-OLD",
        generation_id="UG-OLD",
        generation_instance_id="GI-OLD",
    )
    _, state1, _ = build_lineage_snapshot(
        bridge_snapshot=bridge(first),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=1),
    )
    lineage1 = next(iter(state1["lineages"].values()))["persistent_opportunity_lineage_id"]

    history = [{
        "opportunity_id": "UO-OLD",
        "generation_id": "UG-OLD",
        "generation_instance_id": "GI-OLD",
        "ended_at": iso(T0 + timedelta(minutes=2)),
        "end_reason": "CURRENT_OPPORTUNITY_IDENTITY_CHANGED_CAUSAL_REBIND",
    }]
    second = episode(
        "EE-B",
        "BBBUSDT",
        T0 + timedelta(seconds=1),
        sonar_state="ARMED",
        opportunity_id="UO-NEW",
        generation_id="UG-NEW",
        generation_instance_id="GI-NEW",
        history=history,
    )
    snapshot, state2, events = build_lineage_snapshot(
        bridge_snapshot=bridge(second),
        prior_state=state1,
        evaluated_at=T0 + timedelta(minutes=3),
    )
    row = snapshot["rows"][0]
    lineage2 = next(iter(state2["lineages"].values()))["persistent_opportunity_lineage_id"]
    assert lineage1 == lineage2
    assert row["opportunity_ids_seen"] == ["UO-OLD", "UO-NEW"]
    assert row["generation_ids_seen"] == ["UG-OLD", "UG-NEW"]
    assert row["current_opportunity_id"] == "UO-NEW"
    assert row["current_generation_id"] == "UG-NEW"
    assert row["forward_bridge_binding_history"][-1]["opportunity_id"] == "UO-OLD"
    assert {event["event"] for event in events} >= {
        "SONAR_STATE_CHANGED",
        "OPPORTUNITY_REBOUND",
        "GENERATION_REBOUND",
    }
    assert snapshot["summary"]["opportunity_rebind_count"] == 1
    assert snapshot["summary"]["generation_rebind_count"] == 1


def test_s2_unbind_does_not_erase_prior_identity_history():
    state0 = activate()
    bound = episode(
        "EE-C",
        "CCCUSDT",
        T0 + timedelta(seconds=1),
        opportunity_id="UO-C",
        generation_id="UG-C",
    )
    _, state1, _ = build_lineage_snapshot(
        bridge_snapshot=bridge(bound),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=1),
    )
    unbound = episode(
        "EE-C",
        "CCCUSDT",
        T0 + timedelta(seconds=1),
        sonar_state="NORMAL",
    )
    snapshot, _, events = build_lineage_snapshot(
        bridge_snapshot=bridge(unbound),
        prior_state=state1,
        evaluated_at=T0 + timedelta(minutes=2),
    )
    row = snapshot["rows"][0]
    assert row["current_opportunity_id"] is None
    assert row["current_generation_id"] is None
    assert row["opportunity_ids_seen"] == ["UO-C"]
    assert row["generation_ids_seen"] == ["UG-C"]
    assert {event["event"] for event in events} >= {
        "OPPORTUNITY_UNBOUND",
        "GENERATION_UNBOUND",
    }


def test_s2_same_symbol_different_episode_never_collapses_to_symbol_only_lineage():
    state0 = activate()
    one = episode("EE-D1", "DDDUSDT", T0 + timedelta(seconds=1), opportunity_id="UO-D1")
    two = episode("EE-D2", "DDDUSDT", T0 + timedelta(seconds=2), opportunity_id="UO-D2")
    snapshot, _, _ = build_lineage_snapshot(
        bridge_snapshot=bridge(one, two),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=1),
    )
    assert len(snapshot["rows"]) == 2
    ids = {row["persistent_opportunity_lineage_id"] for row in snapshot["rows"]}
    assert len(ids) == 2
    assert {row["registration_identity"] for row in snapshot["rows"]} == {
        "EE-D1|DDDUSDT",
        "EE-D2|DDDUSDT",
    }


def test_s2_does_not_accept_non_exact_bridge_binding():
    state0 = activate()
    ep = episode(
        "EE-E",
        "EEEUSDT",
        T0 + timedelta(seconds=1),
        opportunity_id="UO-E",
        generation_id="UG-E",
    )
    ep["current_bs_join"]["symbol_only_join"] = True
    snapshot, _, _ = build_lineage_snapshot(
        bridge_snapshot=bridge(ep),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=1),
    )
    row = snapshot["rows"][0]
    assert row["current_opportunity_id"] is None
    assert row["current_generation_id"] is None
    assert row["opportunity_ids_seen"] == []
    assert row["identity_policy"]["symbol_only_join"] is False


def test_s2_bridge_history_is_forward_filtered():
    state0 = activate()
    ep = episode(
        "EE-F",
        "FFFUSDT",
        T0 + timedelta(seconds=1),
        opportunity_id="UO-F",
        history=[
            {
                "opportunity_id": "UO-PRE",
                "ended_at": iso(T0 - timedelta(seconds=1)),
                "end_reason": "OLD",
            },
            {
                "opportunity_id": "UO-POST",
                "ended_at": iso(T0 + timedelta(minutes=1)),
                "end_reason": "NEW",
            },
        ],
    )
    snapshot, _, _ = build_lineage_snapshot(
        bridge_snapshot=bridge(ep),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=2),
    )
    history = snapshot["rows"][0]["forward_bridge_binding_history"]
    assert [row["opportunity_id"] for row in history] == ["UO-POST"]


def test_s2_reuses_existing_external_intelligence_scheduler_hook():
    text = (ROOT / "scripts/spot_v4_external_intelligence_shadow_v1.py").read_text(
        encoding="utf-8"
    )
    assert "def run_sonar_evidence_lineage_fail_open()" in text
    assert "spot_v4_sonar_evidence_lineage_v1.py" in text
    assert "SONAR_EVIDENCE_LINEAGE=" in text
    assert "SKIP_UPSTREAM_CONVERSION_ATTRIBUTION_NOT_PASS" in text
