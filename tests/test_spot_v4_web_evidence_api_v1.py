from __future__ import annotations

import json
from pathlib import Path

import spot_v4_web.app as web


ROOT = Path(__file__).resolve().parents[1]


def _reset_cache():
    web._EVIDENCE_CACHE["fingerprint"] = None
    web._EVIDENCE_CACHE["value"] = None


def test_evidence_api_route_is_read_only_and_uses_server_registry():
    text = (ROOT / "spot_v4_web" / "app.py").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/research/evidence")' in text
    assert "def _evidence_snapshot_cached()" in text
    assert "evidence_snapshot(RESEARCH)" in text
    assert '"decision_authority": "NONE"' in text
    assert '"automatic_promotion": False' in text
    assert '"market_fetch": False' in text
    assert '"trading_mutation": False' in text
    assert "PRODUCER_CONTRACT_SPECIFIC_NO_UNIVERSAL_THRESHOLD" in text


def test_evidence_api_returns_registry_payload_without_reinterpreting_it():
    payload = {
        "model": "SPOT_V4_EVIDENCE_REGISTRY_V1",
        "schema_version": "1.0.0",
        "decision_authority": "NONE",
        "automatic_promotion": False,
        "market_fetch": False,
        "trading_mutation": False,
        "readiness_policy": "PRODUCER_CONTRACT_SPECIFIC_NO_UNIVERSAL_THRESHOLD",
        "counts": {"total": 1, "ready_for_review": 1},
        "items": [{
            "evidence_id": "FAST_ADMISSION_FORWARD_QUALITY",
            "review_ready": True,
            "promotion_ready": False,
            "next_action": "REVIEW_INITIAL_QUALITY",
        }],
    }
    original = web.evidence_snapshot
    try:
        web.evidence_snapshot = lambda root: payload
        _reset_cache()
        result = web.research_evidence_latest()
        assert result is payload
        assert result["items"][0]["review_ready"] is True
        assert result["items"][0]["promotion_ready"] is False
        assert result["items"][0]["next_action"] == "REVIEW_INITIAL_QUALITY"
    finally:
        web.evidence_snapshot = original
        _reset_cache()


def test_evidence_api_systemic_failure_fails_closed_with_503():
    original = web.evidence_snapshot
    try:
        def fail(_root):
            raise ValueError("synthetic registry failure")

        web.evidence_snapshot = fail
        _reset_cache()
        response = web.research_evidence_latest()
        assert response.status_code == 503
        body = json.loads(response.body)
        assert body["model"] == "SPOT_V4_EVIDENCE_REGISTRY_V1"
        assert body["decision_authority"] == "NONE"
        assert body["automatic_promotion"] is False
        assert body["market_fetch"] is False
        assert body["trading_mutation"] is False
        assert body["items"] == []
        assert body["counts"]["broken"] == 1
        assert body["counts"]["wait_dependency"] == 1
    finally:
        web.evidence_snapshot = original
        _reset_cache()


def test_evidence_api_fingerprint_tracks_all_registry_sources():
    text = (ROOT / "spot_v4_web" / "app.py").read_text(encoding="utf-8")
    for token in (
        "fast_admission_forward_quality.json",
        "spot_v4_fast_market_mover_false_negative_v1",
        "spot_v4_multi_horizon_outcome_dataset_v1",
        "spot_v4_a3_2_expected_move_calibration_v1",
        "spot_v4_fast_consumed_plan_requalification_shadow_v1",
        "spot_v4_sgt3_forward_origin_strategy_shadow_v1",
        "spot_v4_r1_origin_strategy_preservation_v1",
        "spot_v4_r2_exact_lineage_bridge_v1",
        "spot_v4_r3_strategy_owner_v2",
        "spot_v4_r4_exact_forward_outcome_adjudicator_v1",
        "spot_v4_r4_1_target_depth_profile_evidence_v1",
        "spot_v4_r5_rebuild_forward_promotion_cohort_v1",
    ):
        assert token in text


def test_api_responses_remain_no_store():
    text = (ROOT / "spot_v4_web" / "app.py").read_text(encoding="utf-8")
    assert 'elif path.startswith("/api/"):' in text
    assert 'response.headers["Cache-Control"] = "no-store"' in text
