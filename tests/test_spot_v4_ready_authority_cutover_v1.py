from __future__ import annotations

from screener_v33.spot_v4.ready_authority_cutover_v1 import (
    LEGACY_READY_OWNER,
    NEW_READY_OWNER,
    apply_legacy_ready_supersession,
    apply_legacy_stage_supersession,
    authority_active_for,
    authority_status,
    make_authority_state,
    validate_authority_state,
)


def _authority():
    return make_authority_state(
        cutover_at="2026-09-22T15:00:00Z",
        activated_at="2026-09-22T15:00:01Z",
        deployed_source_sha="c" * 40,
    )


def test_missing_authority_fails_closed_to_legacy_owner():
    status = authority_status(None, at="2026-09-22T15:01:00Z")
    assert status["status"] == "LEGACY_OWNER_ACTIVE"
    assert status["active_ready_owner"] == LEGACY_READY_OWNER
    assert status["duplicate_ready_owner"] is False


def test_shared_authority_activates_only_at_cutover():
    authority = _authority()
    assert validate_authority_state(authority) is not None
    assert authority_active_for(authority, "2026-09-22T14:59:59Z") is False
    assert authority_active_for(authority, "2026-09-22T15:00:00Z") is True
    before = authority_status(authority, at="2026-09-22T14:59:59Z")
    after = authority_status(authority, at="2026-09-22T15:00:00Z")
    assert before["active_ready_owner"] == LEGACY_READY_OWNER
    assert after["active_ready_owner"] == NEW_READY_OWNER


def test_invalid_authority_cannot_activate():
    authority = _authority()
    authority["duplicate_ready_owner_allowed"] = True
    assert validate_authority_state(authority) is None
    assert authority_active_for(authority, "2026-09-22T15:01:00Z") is False


def test_legacy_ready_supersession_is_post_cutover_only():
    authority = _authority()
    pre = {
        "status": "READY_SIGNAL",
        "event_type": "READY_SIGNAL",
        "canonical_ready": True,
        "paper_execution_eligible": True,
        "live_execution_eligible": False,
        "signal_id": "V4R1-OLD",
        "ready_at": "2026-09-22T14:59:59Z",
    }
    assert apply_legacy_ready_supersession(pre, authority) == pre

    post = dict(pre)
    post["ready_at"] = "2026-09-22T15:00:00Z"
    row = apply_legacy_ready_supersession(post, authority)
    assert row["status"] == "READY_SUPERSEDED_BY_UNIFIED_BS"
    assert row["canonical_ready"] is False
    assert row["paper_execution_eligible"] is False
    assert row["signal_id"] is None
    assert row["legacy_diagnostic_signal_id"] == "V4R1-OLD"
    assert row["ready_authority_owner"] == NEW_READY_OWNER


def test_legacy_ready_stage_becomes_non_actionable_after_cutover():
    authority = _authority()
    stage = {
        "state": "V4_SHADOW_READY",
        "symbol": "TESTUSDT",
        "generation_id": "UG-X",
        "trigger_at": "2026-09-22T15:00:01Z",
        "blockers": [],
    }
    row = apply_legacy_stage_supersession(stage, authority)
    assert row["state"] == "V4_READY_SUPERSEDED_BY_UNIFIED_BS"
    assert row["canonical_ready"] is False
    assert row["paper_execution_eligible"] is False
    assert "READY_AUTHORITY_SUPERSEDED" in row["blockers"]
