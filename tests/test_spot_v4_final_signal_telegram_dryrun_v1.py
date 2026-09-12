from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


contract_mod = _load("spot_v4_final_signal_contract_v1", "research/spot_v4_final_signal_contract_v1.py")
renderer_mod = _load("spot_v4_telegram_dry_run_renderer_v1", "research/spot_v4_telegram_dry_run_renderer_v1.py")


def _safety(execution=True):
    data = {
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }
    if execution:
        data["execution_effect"] = "NONE"
    else:
        data["decision_effect"] = "NONE"
    return data


def _p4(routes=None):
    return {
        "model": "SPOT_V4_P3_P4_SHADOW_INTAKE_V1",
        "schema_version": "1.0.0",
        "observed_at": "2026-09-12T01:00:00Z",
        "integrity": "PASS",
        "historical_structure_reconstruction": False,
        "ready_allowed": False,
        "canonical_ready_eligible": False,
        "routes": routes or [],
        **_safety(True),
    }


def _acceptance(status="WAIT_SAMPLE"):
    return {
        "model": "SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1",
        "schema_version": "1.0.0",
        "observed_at": "2026-09-12T01:00:20Z",
        "integrity": "PASS",
        "status": status,
        "ready_allowed": False,
        "automatic_promotion": False,
        "historical_backfill": False,
        "cohort_reset": False,
        "watermark_reset": False,
        **_safety(False),
    }


def _reviewable_route():
    return {
        "detection_id": "DET-natural-1",
        "signal_id": "SIG-natural-1",
        "symbol": "BTCUSDT",
        "primary_cell": "FAST_MOMENTUM",
        "primary_lane": "FAST",
        "primary_strategy": "MOMENTUM",
        "p3_provenance_sha256": "a" * 64,
        "p4_intake_accepted": True,
        "p4_reviewable": True,
        "canonical_ready_eligible": False,
        "execution_effect": "NONE",
        "state": "P4_SHADOW_INTAKE_REVIEWABLE",
        "planner": {
            "entry_plan_id": "EP-natural-1",
            "entry_plan_state": "READY_FOR_SHADOW_REVIEW",
            "entry_type": "LIMIT_ZONE",
            "plan_sha256": "b" * 64,
        },
        "timing": {
            "candidate_entry_price": 100.0,
            "candidate_entry_at": "2026-09-12T00:59:00Z",
            "candidate_entry_source": "15M_STRUCTURE_OWNER__5M_REFINEMENT",
        },
    }


def test_blocked_routes_are_wait_sample_not_integrity_failure():
    blocked = {
        "symbol": "PUNDIXUSDT",
        "detection_id": "DET-blocked",
        "p4_intake_accepted": False,
        "p4_reviewable": False,
        "canonical_ready_eligible": False,
        "execution_effect": "NONE",
        "state": "UPSTREAM_BLOCKED",
    }
    result = contract_mod.build(_p4([blocked]), _acceptance(), observed_at="2026-09-12T01:01:00Z")
    assert result["status"] == "WAIT_SAMPLE"
    assert result["integrity"] == "PASS"
    assert result["candidate_count"] == 0
    assert result["ready_allowed"] is False


def test_reviewable_natural_route_yields_shadow_preview_without_future_fields():
    result = contract_mod.build(_p4([_reviewable_route()]), _acceptance(), observed_at="2026-09-12T01:01:00Z")
    assert result["status"] == "SHADOW_PREVIEW_AVAILABLE"
    assert result["candidate_count"] == 1
    candidate = result["candidates"][0]
    assert candidate["identity"]["provenance_sha256"] == "a" * 64
    assert candidate["rise_profile"] is None
    assert candidate["final_qualification"] is None
    assert candidate["stop_loss"] is None
    assert candidate["targets"] == []
    assert candidate["exit_profile"] is None
    assert candidate["ready_allowed"] is False
    assert candidate["execution_effect"] == "NONE"


def test_missing_provenance_on_reviewable_route_fails_closed():
    route = _reviewable_route()
    route["p3_provenance_sha256"] = None
    result = contract_mod.build(_p4([route]), _acceptance(), observed_at="2026-09-12T01:01:00Z")
    assert result["status"] == "INTEGRITY_FAIL"
    assert "ROUTE_PROVENANCE_SHA256_MISSING" in result["integrity_errors"]


def test_renderer_waits_when_contract_has_no_candidate():
    contract = contract_mod.build(_p4([]), _acceptance(), observed_at="2026-09-12T01:01:00Z")
    result = renderer_mod.build(contract, observed_at="2026-09-12T01:01:10Z")
    assert result["status"] == "WAIT_SAMPLE"
    assert result["message_count"] == 0
    assert result["actual_send_allowed"] is False
    assert result["network_send"] is False
    assert result["telegram_mutation"] is False


def test_renderer_outputs_explicit_shadow_dry_run_only():
    contract = contract_mod.build(_p4([_reviewable_route()]), _acceptance(), observed_at="2026-09-12T01:01:00Z")
    result = renderer_mod.build(contract, observed_at="2026-09-12T01:01:10Z")
    assert result["status"] == "DRY_RUN_PREVIEW_AVAILABLE"
    assert result["message_count"] == 1
    text = result["messages"][0]["message"]
    assert text.startswith("[DRY RUN] [SHADOW]")
    assert "READY: NO — SHADOW ONLY" in text
    assert "UNAVAILABLE_NOT_CANONICAL" in text
    assert "🔥 SIAP ENTRY" not in text


def test_renderer_rejects_tampered_candidate_hash():
    contract = contract_mod.build(_p4([_reviewable_route()]), _acceptance(), observed_at="2026-09-12T01:01:00Z")
    contract["candidates"][0]["lane"] = "SWING"
    result = renderer_mod.build(contract, observed_at="2026-09-12T01:01:10Z")
    assert result["status"] == "INTEGRITY_FAIL"
    assert "CANDIDATE_CONTRACT_SHA256_MISMATCH" in result["integrity_errors"]
