from datetime import UTC, datetime, timedelta

import pytest

from screener_v33.spot_v4.sonar_persistent_generation_requalification_v1 import (
    MODEL,
    build_requalification_snapshot,
)

T0 = datetime(2026, 10, 3, 4, 30, tzinfo=UTC)


def iso(dt):
    return dt.isoformat().replace("+00:00", "Z")


def lineage(
    symbol="BATUSDT",
    episode="EE-1",
    lineage_id="SEL-1",
    opportunity="UO-1",
    generation=None,
):
    return {
        "episode_id": episode,
        "symbol": symbol,
        "persistent_opportunity_lineage_id": lineage_id,
        "current_opportunity_id": opportunity,
        "current_generation_id": generation,
        "current_sonar_state": "BUILDING",
        "registration_basis": "BRIDGE_FIRST_SEEN_POST_ACTIVATION",
    }


def s2(*rows, at=T0):
    return {
        "model": "SPOT_V4_SONAR_EVIDENCE_LINEAGE_V1",
        "evaluated_at": iso(at),
        "rows": list(rows),
    }


def p4row(
    symbol="BATUSDT",
    opportunity="UO-1",
    state="WAIT_RETEST_CANDIDATE",
    generation=None,
):
    return {
        "symbol": symbol,
        "opportunity_id": opportunity,
        "lifecycle_state": state,
        "generation_alive": bool(generation),
        "generation": (
            {
                "generation_id": generation,
                "status": "ACTIVE_RESEARCH",
            }
            if generation
            else None
        ),
    }


def p4(*rows, at=None):
    return {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "evaluated_at": iso(at or (T0 - timedelta(seconds=20))),
        "contexts": list(rows),
    }


def build(s2snap, p4snap, prior=None, at=None):
    return build_requalification_snapshot(
        s2_snapshot=s2snap,
        phase4_snapshot=p4snap,
        prior_state=prior,
        evaluated_at=at or (T0 + timedelta(seconds=10)),
    )


def test_exact_join_wait_retest_and_no_authority():
    snap, _, events = build(s2(lineage()), p4(p4row()))
    row = snap["rows"][0]
    assert row["phase4_exact_join"] is True
    assert row["observed_state"] == "WAIT_RETEST"
    assert row["challenger_candidate"] is False
    assert row["join_policy"]["symbol_only_fallback"] is False
    assert snap["decision_authority"] == "NONE"
    assert snap["execution_effect"] == "NONE"
    assert snap["policy"]["creates_generation"] is False
    assert events == []


def test_symbol_mismatch_never_falls_back_to_symbol_only():
    snap, _, _ = build(
        s2(lineage(symbol="BATUSDT")),
        p4(p4row(symbol="ENJUSDT")),
    )
    row = snap["rows"][0]
    assert row["phase4_exact_join"] is False
    assert row["observed_state"] == "IDENTITY_COLLISION"
    assert "PHASE4_SYMBOL_MISMATCH" in row["identity_collisions"]
    assert snap["summary"]["identity_collision_count"] == 1


def test_duplicate_sonar_lineages_are_deduped_to_one_opportunity_group():
    snap, _, _ = build(
        s2(
            lineage(episode="EE-1", lineage_id="SEL-1"),
            lineage(episode="EE-2", lineage_id="SEL-2"),
        ),
        p4(p4row()),
    )
    assert snap["summary"]["s2_lineage_count"] == 2
    assert snap["summary"]["current_opportunity_group_count"] == 1
    row = snap["rows"][0]
    assert row["lineage_count"] == 2
    assert row["persistent_opportunity_lineage_ids"] == ["SEL-1", "SEL-2"]


def test_research_generation_without_canonical_generation_is_challenger():
    phase4_row = p4row(
        state="GENERATION_ACTIVE_RESEARCH",
        generation="UG-R1",
    )
    assert "generation_id" not in phase4_row
    snap, _, _ = build(
        s2(lineage(generation=None)),
        p4(phase4_row),
    )
    row = snap["rows"][0]
    assert row["observed_state"] == "NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY"
    assert row["challenger_candidate"] is True
    assert row["phase4_research_generation_id"] == "UG-R1"
    assert row["phase4_research_generation_source"] == "NESTED_GENERATION_OBJECT"
    assert snap["summary"]["new_generation_challenger_count"] == 1
    assert snap["summary"]["phase4_active_research_without_generation_id_count"] == 0
    assert snap["summary"]["gate_status"] == "PASS_GENUINE_CHALLENGER"
    assert snap["summary"]["verdict"] == "PASS_S3_GENUINE_GENERATION_EVIDENCE"


def test_canonical_generation_present_suppresses_new_generation_challenger():
    snap, _, _ = build(
        s2(lineage(generation="UG-CANON")),
        p4(p4row(state="GENERATION_ACTIVE_RESEARCH", generation="UG-RESEARCH")),
    )
    row = snap["rows"][0]
    assert row["observed_state"] == "CANONICAL_GENERATION_PRESENT"
    assert row["challenger_candidate"] is False


def test_first_run_freezes_baseline_without_forward_events():
    snap, state, events = build(
        s2(lineage()),
        p4(p4row(state="GENERATION_ACTIVE_RESEARCH", generation="UG-R1")),
    )
    assert snap["activation_watermark"] == iso(T0 + timedelta(seconds=10))
    assert state["groups"]["UO-1"]["observed_state"] == (
        "NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY"
    )
    assert events == []


def test_forward_transition_emits_new_generation_from_persistent_opportunity():
    _, state0, _ = build(s2(lineage()), p4(p4row()))
    snap, _, events = build(
        s2(lineage(), at=T0 + timedelta(minutes=5)),
        p4(
            p4row(state="GENERATION_ACTIVE_RESEARCH", generation="UG-R2"),
            at=T0 + timedelta(minutes=5) - timedelta(seconds=20),
        ),
        prior=state0,
        at=T0 + timedelta(minutes=5, seconds=10),
    )
    assert snap["summary"]["new_generation_challenger_count"] == 1
    assert [event["event"] for event in events] == [
        "NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY"
    ]


def test_same_canonical_generation_requalified_is_distinguished():
    _, state0, _ = build(
        s2(lineage(generation="UG-CANON")),
        p4(p4row(state="WAIT_REQUALIFICATION")),
    )
    _, _, events = build(
        s2(lineage(generation="UG-CANON"), at=T0 + timedelta(minutes=5)),
        p4(
            p4row(state="GENERATION_ACTIVE_RESEARCH", generation="UG-R3"),
            at=T0 + timedelta(minutes=5) - timedelta(seconds=20),
        ),
        prior=state0,
        at=T0 + timedelta(minutes=5, seconds=10),
    )
    assert [event["event"] for event in events] == ["SAME_GENERATION_REQUALIFIED"]


def test_new_canonical_generation_binding_is_observed_not_created():
    _, state0, _ = build(s2(lineage()), p4(p4row()))
    snap, _, events = build(
        s2(lineage(generation="UG-CANON-2"), at=T0 + timedelta(minutes=5)),
        p4(p4row(), at=T0 + timedelta(minutes=5) - timedelta(seconds=20)),
        prior=state0,
        at=T0 + timedelta(minutes=5, seconds=10),
    )
    assert snap["rows"][0]["observed_state"] == "CANONICAL_GENERATION_PRESENT"
    assert [event["event"] for event in events] == ["CANONICAL_GENERATION_BOUND"]
    assert snap["policy"]["creates_generation"] is False


def test_future_source_evidence_is_rejected():
    with pytest.raises(ValueError, match="S3_FUTURE_SOURCE_EVIDENCE_REJECTED"):
        build_requalification_snapshot(
            s2_snapshot=s2(lineage(), at=T0 + timedelta(minutes=10)),
            phase4_snapshot=p4(p4row()),
            evaluated_at=T0,
        )


def test_wrong_upstream_model_is_rejected():
    bad = dict(s2(lineage()))
    bad["model"] = "WRONG"
    with pytest.raises(ValueError, match="S3_S2_MODEL_MISMATCH"):
        build_requalification_snapshot(
            s2_snapshot=bad,
            phase4_snapshot=p4(p4row()),
            evaluated_at=T0 + timedelta(seconds=10),
        )


def test_external_intelligence_scheduler_orders_s3_after_s2():
    from pathlib import Path

    text = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_external_intelligence_shadow_v1.py"
    ).read_text(encoding="utf-8")
    assert "run_sonar_evidence_lineage_fail_open" in text
    assert "run_sonar_persistent_generation_requalification_fail_open" in text
    assert text.index('print("SONAR_EVIDENCE_LINEAGE="') < text.index(
        'print("SONAR_PERSISTENT_GENERATION_REQUALIFICATION="'
    )



def test_phase4_nested_and_legacy_generation_id_mismatch_fails_identity_gate():
    row = p4row(
        state="GENERATION_ACTIVE_RESEARCH",
        generation="UG-NESTED",
    )
    row["generation_id"] = "UG-LEGACY"
    snap, _, _ = build(
        s2(lineage()),
        p4(row),
    )
    result = snap["rows"][0]
    assert result["observed_state"] == "IDENTITY_COLLISION"
    assert "PHASE4_GENERATION_ID_CONTRACT_MISMATCH" in result["identity_collisions"]
    assert snap["summary"]["identity_collision_count"] == 1
    assert snap["summary"]["verdict"] == "IDENTITY_COLLISION_REVIEW_REQUIRED"


def test_active_phase4_without_any_generation_id_is_semantic_defect():
    row = p4row(
        state="GENERATION_ACTIVE_RESEARCH",
        generation=None,
    )
    row["generation_alive"] = True
    snap, _, _ = build(
        s2(lineage()),
        p4(row),
    )
    result = snap["rows"][0]
    assert result["observed_state"] == "WAIT_PHASE4_GENERATION_ID"
    assert snap["summary"]["phase4_active_research_without_generation_id_count"] == 1
    assert snap["summary"]["gate_status"] == "SEMANTIC_DEFECT_PHASE4_GENERATION_ID_MISSING"
    assert snap["summary"]["verdict"] == "SEMANTIC_DEFECT_PHASE4_GENERATION_ID_MISSING"
