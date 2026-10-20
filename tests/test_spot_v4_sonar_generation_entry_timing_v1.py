from datetime import UTC, datetime, timedelta

import pytest

from screener_v33.spot_v4.sonar_generation_entry_timing_v1 import (
    build_s4_snapshot,
)

T0 = datetime(2026, 10, 3, 12, 10, tzinfo=UTC)


def iso(dt):
    return dt.isoformat().replace("+00:00", "Z")


def s3():
    return {
        "model": "SPOT_V4_SONAR_PERSISTENT_GENERATION_REQUALIFICATION_V1",
        "schema_version": "1.1.0",
        "evaluated_at": iso(T0 - timedelta(seconds=20)),
        "summary": {
            "current_opportunity_group_count": 2,
            "exact_phase4_join_count": 2,
            "canonical_generation_group_count": 1,
            "new_generation_challenger_count": 1,
            "phase4_active_research_without_generation_id_count": 0,
            "identity_collision_count": 0,
            "gate_status": "PASS_GENUINE_CHALLENGER",
            "verdict": "PASS_S3_GENUINE_GENERATION_EVIDENCE",
        },
        "rows": [
            {
                "symbol": "AAAUSDT",
                "opportunity_id": "UO-C",
                "persistent_opportunity_lineage_ids": ["SEL-C"],
                "canonical_generation_id": None,
                "phase4_research_generation_id": "UG-R1",
                "challenger_candidate": True,
            },
            {
                "symbol": "BBBUSDT",
                "opportunity_id": "UO-K",
                "persistent_opportunity_lineage_ids": ["SEL-K"],
                "canonical_generation_id": "UG-K1",
                "phase4_research_generation_id": "UG-K1",
                "challenger_candidate": False,
            },
        ],
    }


def s2():
    return {
        "model": "SPOT_V4_SONAR_EVIDENCE_LINEAGE_V1",
        "evaluated_at": iso(T0 - timedelta(seconds=18)),
        "rows": [
            {
                "persistent_opportunity_lineage_id": "SEL-C",
                "episode_id": "EE-C",
                "symbol": "AAAUSDT",
                "registration_evidence_at": iso(T0 - timedelta(minutes=70)),
                "registration_qualifying_sonar_state": "BUILDING",
            },
            {
                "persistent_opportunity_lineage_id": "SEL-K",
                "episode_id": "EE-K",
                "symbol": "BBBUSDT",
                "registration_evidence_at": iso(T0 - timedelta(minutes=65)),
                "registration_qualifying_sonar_state": "ARMED",
            },
        ],
    }


def phase4():
    return {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "evaluated_at": iso(T0 - timedelta(seconds=16)),
        "contexts": [
            {
                "symbol": "AAAUSDT",
                "opportunity_id": "UO-C",
                "lifecycle_state": "GENERATION_ACTIVE_RESEARCH",
                "generation_alive": True,
                "generation": {
                    "generation_id": "UG-R1",
                    "started_at": iso(T0 - timedelta(minutes=40)),
                    "origin_reference": 102.0,
                    "status": "ACTIVE_RESEARCH",
                },
            },
            {
                "symbol": "BBBUSDT",
                "opportunity_id": "UO-K",
                "lifecycle_state": "GENERATION_ACTIVE_RESEARCH",
                "generation_alive": True,
                "generation": {
                    "generation_id": "UG-K1",
                    "started_at": iso(T0 - timedelta(minutes=35)),
                    "origin_reference": 50.5,
                    "status": "ACTIVE_RESEARCH",
                },
            },
        ],
    }


def phase5(*, challenger_status="WAIT_RETEST", challenger_observed=102.5, at=None):
    stamp = at or (T0 - timedelta(seconds=10))
    return {
        "model": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1",
        "evaluated_at": iso(stamp),
        "contexts": [
            {
                "symbol": "AAAUSDT",
                "opportunity_id": "UO-C",
                "generation_id": "UG-R1",
                "generation_started_at": iso(T0 - timedelta(minutes=40)),
                "market_context_id": "MC-C",
                "entry_policy_id": "EP-C",
                "entry_policy_status": challenger_status,
                "entry_reference_observed": challenger_observed,
                "evaluated_at": iso(stamp),
            },
            {
                "symbol": "BBBUSDT",
                "opportunity_id": "UO-K",
                "generation_id": "UG-K1",
                "generation_started_at": iso(T0 - timedelta(minutes=35)),
                "market_context_id": "MC-K",
                "entry_policy_id": "EP-K",
                "entry_policy_status": "WAIT_RETEST",
                "entry_reference_observed": 50.6,
                "evaluated_at": iso(stamp),
            },
        ],
    }


def bridge():
    return {
        "model": "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1",
        "evaluated_at": iso(T0 - timedelta(seconds=12)),
        "episodes": [
            {
                "episode_id": "EE-C",
                "symbol": "AAAUSDT",
                "episode_identity": {"anchor_source_event_id": "EV-C"},
            },
            {
                "episode_id": "EE-K",
                "symbol": "BBBUSDT",
                "episode_identity": {"anchor_source_event_id": "EV-K"},
            },
        ],
    }


def anchor_events():
    return {
        "EV-C": {
            "event_id": "EV-C",
            "symbol": "AAAUSDT",
            "observed_at": iso(T0 - timedelta(minutes=71)),
            "price": 100.0,
            "source_key": "COINSONAR_V2",
            "event_type": "MICRO_ACCELERATION",
        },
        "EV-K": {
            "event_id": "EV-K",
            "symbol": "BBBUSDT",
            "observed_at": iso(T0 - timedelta(minutes=66)),
            "price": 50.0,
            "source_key": "COINSONAR_V2",
            "event_type": "MICRO_ACCELERATION",
        },
    }


def build(*, prior=None, p5=None, now=T0):
    return build_s4_snapshot(
        s3_snapshot=s3(),
        s2_snapshot=s2(),
        phase4_snapshot=phase4(),
        phase5_snapshot=p5 or phase5(),
        bridge_snapshot=bridge(),
        anchor_events=anchor_events(),
        prior_state=prior,
        evaluated_at=now,
    )


def row(snapshot, generation_id="UG-R1"):
    return next(x for x in snapshot["rows"] if x["generation_id"] == generation_id)


def test_activation_requires_s3_gate():
    source = s3()
    source["summary"]["new_generation_challenger_count"] = 0
    source["summary"]["gate_status"] = "WAIT_GENUINE_CHALLENGER"
    source["summary"]["verdict"] = "COLLECT_S3_FORWARD_REQUALIFICATION"
    with pytest.raises(ValueError, match="S4_S3_ACTIVATION_GATE_NOT_PASS"):
        build_s4_snapshot(
            s3_snapshot=source,
            s2_snapshot=s2(),
            phase4_snapshot=phase4(),
            phase5_snapshot=phase5(),
            bridge_snapshot=bridge(),
            anchor_events=anchor_events(),
            evaluated_at=T0,
        )


def test_first_activation_freezes_comparison_baseline_without_events():
    snap, state, events = build()
    summary = snap["summary"]
    challenger = row(snap)
    assert snap["activation_watermark"] == iso(T0)
    assert summary["tracked_generation_count"] == 2
    assert summary["challenger_generation_count"] == 1
    assert summary["canonical_comparison_generation_count"] == 1
    assert summary["identity_failure_count"] == 0
    assert summary["current_identity_failure_count"] == 0
    assert summary["retained_identity_failure_count"] == 0
    assert challenger["generation_instance_id"].startswith("GI-")
    assert challenger["phase5_exact_generation_instance_join"] is True
    assert challenger["market_context_id"] == "MC-C"
    assert challenger["entry_policy_id"] == "EP-C"
    assert challenger["entry_plan_id"] == "EP-C"
    assert challenger["entry_plan_identity_alias"] is True
    assert challenger["sonar_to_generation_latency_seconds"] == 1800.0
    assert challenger["move_consumed_pct_at_generation"] == pytest.approx(2.0)
    assert challenger.get("entryable_first_observed_at") is None
    assert challenger["tracking_status"] == "WAIT_ENTRYABLE_FORWARD"
    assert state["tracked"]["UO-C|UG-R1"]["sonar_anchor"]["anchor_price"] == 100.0
    assert events == []


def test_post_activation_entryable_freezes_observed_price_and_remaining_room():
    snap0, state0, _ = build()
    at = T0 + timedelta(minutes=5)
    snap, state, events = build(
        prior=state0,
        p5=phase5(
            challenger_status="ENTRYABLE_RESEARCH_CANDIDATE",
            challenger_observed=103.0,
            at=at,
        ),
        now=at + timedelta(seconds=5),
    )
    challenger = row(snap)
    assert challenger["entryable_first_observed_at"] == iso(at)
    assert challenger["entryable_observed_price"] == 103.0
    assert challenger["generation_to_entryable_latency_seconds"] == 2700.0
    assert challenger["move_consumed_pct_at_entryable"] == pytest.approx(3.0)
    assert challenger["remaining_capture_room_to_plus4_pct"] == pytest.approx(1.0)
    assert challenger["tracking_status"] == "ENTRYABLE_FORWARD_TRACKING"
    assert [x["event"] for x in events] == ["S4_ENTRYABLE_OBSERVED"]
    assert state["tracked"]["UO-C|UG-R1"]["entryable_observed_price"] == 103.0


def test_forward_plus4_objective_uses_same_generation_snapshot_only():
    _, state0, _ = build()
    entry_at = T0 + timedelta(minutes=5)
    _, state1, _ = build(
        prior=state0,
        p5=phase5(
            challenger_status="ENTRYABLE_RESEARCH_CANDIDATE",
            challenger_observed=103.0,
            at=entry_at,
        ),
        now=entry_at + timedelta(seconds=5),
    )
    hit_at = T0 + timedelta(minutes=10)
    snap, _, events = build(
        prior=state1,
        p5=phase5(
            challenger_status="ENTRYABLE_RESEARCH_CANDIDATE",
            challenger_observed=104.2,
            at=hit_at,
        ),
        now=hit_at + timedelta(seconds=5),
    )
    challenger = row(snap)
    assert challenger["primary_objective_plus4_price"] == pytest.approx(104.0)
    assert challenger["primary_objective_plus4_first_observed_at"] == iso(hit_at)
    assert challenger["entryable_to_plus4_latency_seconds"] == 300.0
    assert challenger["tracking_status"] == "PLUS4_OBJECTIVE_OBSERVED"
    assert [x["event"] for x in events] == ["S4_PRIMARY_OBJECTIVE_PLUS4_OBSERVED"]


def test_phase4_generation_identity_mismatch_stays_in_denominator_as_failure():
    source = phase4()
    source["contexts"][0]["generation"]["generation_id"] = "UG-WRONG"
    snap, _, _ = build_s4_snapshot(
        s3_snapshot=s3(),
        s2_snapshot=s2(),
        phase4_snapshot=source,
        phase5_snapshot=phase5(),
        bridge_snapshot=bridge(),
        anchor_events=anchor_events(),
        evaluated_at=T0,
    )
    challenger = row(snap)
    assert challenger["tracking_status"] == "IDENTITY_REVIEW_REQUIRED"
    assert "PHASE4_GENERATION_ID_MISMATCH" in challenger["identity_failures"]
    assert snap["summary"]["identity_failure_count"] == 1
    assert snap["summary"]["verdict"] == "IDENTITY_REVIEW_REQUIRED"


def test_future_source_is_rejected():
    source = s2()
    source["evaluated_at"] = iso(T0 + timedelta(minutes=1))
    with pytest.raises(ValueError, match="S4_FUTURE_SOURCE_EVIDENCE_REJECTED"):
        build_s4_snapshot(
            s3_snapshot=s3(),
            s2_snapshot=source,
            phase4_snapshot=phase4(),
            phase5_snapshot=phase5(),
            bridge_snapshot=bridge(),
            anchor_events=anchor_events(),
            evaluated_at=T0,
        )


def test_external_intelligence_chain_orders_s4_after_s3():
    from pathlib import Path

    text = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_external_intelligence_shadow_v1.py"
    ).read_text(encoding="utf-8")
    assert "run_sonar_persistent_generation_requalification_fail_open" in text
    assert "run_sonar_generation_entry_timing_fail_open" in text
    assert text.index('print("SONAR_PERSISTENT_GENERATION_REQUALIFICATION="') < text.index(
        'print("SONAR_GENERATION_ENTRY_TIMING_S4="'
    )


def test_phase5_generation_instance_mismatch_is_identity_failure():
    p5 = phase5()
    p5["contexts"][0]["generation_started_at"] = iso(T0 - timedelta(minutes=39))
    snap, _, _ = build_s4_snapshot(
        s3_snapshot=s3(),
        s2_snapshot=s2(),
        phase4_snapshot=phase4(),
        phase5_snapshot=p5,
        bridge_snapshot=bridge(),
        anchor_events=anchor_events(),
        evaluated_at=T0,
    )
    challenger = row(snap)
    assert challenger["phase5_exact_generation_join"] is False
    assert challenger["phase5_exact_generation_instance_join"] is False
    assert challenger["entry_plan_id"] is None
    assert "PHASE5_GENERATION_INSTANCE_MISMATCH" in challenger["identity_failures"]
    assert snap["summary"]["current_identity_failure_count"] == 1
    assert snap["summary"]["verdict"] == "IDENTITY_REVIEW_REQUIRED"


def test_retained_historical_identity_failure_does_not_poison_current_verdict():
    _, state0, _ = build()
    state0["tracked"]["UO-OLD|UG-OLD"] = {
        "opportunity_id": "UO-OLD",
        "generation_id": "UG-OLD",
        "symbol": "OLDUSDT",
        "comparison_class": "S3_CHALLENGER",
        "identity_failures": ["OLD_HISTORICAL_FAILURE"],
        "tracking_status": "IDENTITY_REVIEW_REQUIRED",
        "last_observed_at": iso(T0 - timedelta(days=1)),
    }
    at = T0 + timedelta(minutes=5)
    snap, _, _ = build(prior=state0, now=at)
    assert snap["summary"]["identity_failure_count"] == 1
    assert snap["summary"]["current_identity_failure_count"] == 0
    assert snap["summary"]["retained_identity_failure_count"] == 1
    assert snap["summary"]["verdict"] == "COLLECT_S4_GENERATION_ENTRYABLE_TIMING"


def test_reuses_prior_frozen_lineage_anchor_across_new_generation_when_bridge_retention_drops_episode():
    snap0, state0, _ = build()
    prior_row = dict(state0["tracked"].pop("UO-C|UG-R1"))
    prior_row["opportunity_id"] = "UO-OLD"
    prior_row["generation_id"] = "UG-OLD"
    prior_row["last_observed_at"] = iso(T0 - timedelta(hours=1))
    state0["tracked"]["UO-OLD|UG-OLD"] = prior_row

    bridge_source = bridge()
    bridge_source["episodes"] = [
        row for row in bridge_source["episodes"]
        if row["episode_id"] != "EE-C"
    ]
    anchors = dict(anchor_events())
    anchors.pop("EV-C", None)

    snap, _, _ = build_s4_snapshot(
        s3_snapshot=s3(),
        s2_snapshot=s2(),
        phase4_snapshot=phase4(),
        phase5_snapshot=phase5(),
        bridge_snapshot=bridge_source,
        anchor_events=anchors,
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=5),
    )
    challenger = row(snap)
    assert challenger["identity_failures"] == []
    assert challenger["sonar_anchor"]["persistent_opportunity_lineage_id"] == "SEL-C"
    assert challenger["sonar_anchor"]["anchor_source_event_id"] == "EV-C"
    assert challenger["sonar_anchor"]["reuse_source"] == "PRIOR_S4_FROZEN_LINEAGE"
    assert challenger["generation_instance_id"].startswith("GI-")
    assert challenger["phase5_exact_generation_instance_join"] is True


def test_additive_plus4_summary_does_not_count_preconsumed_objective_as_later_capture():
    _, initial, _ = build()
    at = T0 + timedelta(minutes=5)
    snap, _, events = build(
        prior=initial,
        p5=phase5(challenger_status="ENTRYABLE_RESEARCH_CANDIDATE",
                  challenger_observed=109.0, at=at),
        now=at + timedelta(seconds=5),
    )
    s = snap["summary"]
    assert snap["schema_version"] == "1.2.0"
    assert s["plus4_objective_observed_count"] == 1  # legacy count unchanged
    assert s["plus4_target_already_consumed_at_entryable_count"] == 1
    assert s["plus4_target_later_observed_with_positive_room_count"] == 0
    assert s["plus4_target_observation_unclassified_count"] == 0
    assert s["plus4_realized_post_entry_capture_proven"] is False
    assert snap["policy"]["plus4_capture_semantics"] == (
        "NOT_POST_ENTRY_PROFIT_OR_REALIZED_TRADE"
    )
    assert row(snap)["remaining_capture_room_to_plus4_pct"] == pytest.approx(-5.0)
    assert [e["event"] for e in events] == [
        "S4_ENTRYABLE_OBSERVED", "S4_PRIMARY_OBJECTIVE_PLUS4_OBSERVED",
    ]


def test_additive_plus4_summary_recognizes_only_later_hit_with_positive_entry_room():
    _, state0, _ = build()
    entry_at = T0 + timedelta(minutes=5)
    _, state1, _ = build(
        prior=state0,
        p5=phase5(challenger_status="ENTRYABLE_RESEARCH_CANDIDATE",
                  challenger_observed=103.0, at=entry_at),
        now=entry_at + timedelta(seconds=5),
    )
    hit_at = T0 + timedelta(minutes=10)
    snap, _, events = build(
        prior=state1,
        p5=phase5(challenger_status="ENTRYABLE_RESEARCH_CANDIDATE",
                  challenger_observed=104.2, at=hit_at),
        now=hit_at + timedelta(seconds=5),
    )
    s = snap["summary"]
    assert s["plus4_objective_observed_count"] == 1
    assert s["plus4_target_already_consumed_at_entryable_count"] == 0
    assert s["plus4_target_later_observed_with_positive_room_count"] == 1
    assert s["plus4_target_observation_unclassified_count"] == 0
    assert row(snap)["entryable_to_plus4_latency_seconds"] == 300.0
    assert s["plus4_realized_post_entry_capture_proven"] is False
    assert [e["event"] for e in events] == [
        "S4_PRIMARY_OBJECTIVE_PLUS4_OBSERVED",
    ]
