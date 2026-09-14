from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, RESEARCH / filename)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


p12mod = _load("wave1_p12", "spot_v4_final_qualification_v1.py")
fscmod = _load("wave1_fsc2", "spot_v4_final_signal_contract_v2.py")


def _acceptance(*, ready: bool = True):
    return {
        "model": "SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1",
        "schema_version": "1.0.0",
        "observed_at": "2026-09-14T00:00:00Z",
        "status": "REVIEW" if ready else "WAIT_SAMPLE",
        "integrity": "PASS",
        "descriptive_ready": ready,
        "metrics": {"reviewable_count": 10 if ready else 0, "unique_symbol_count": 5 if ready else 0, "timing_pair_complete": 10 if ready else 0},
        "automatic_promotion": False,
        "decision_effect": "NONE",
        "ready_allowed": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "cohort_reset": False,
        "watermark_reset": False,
        "historical_backfill": False,
        "selection_uses_outcome": False,
    }


def _arbitrator():
    return {
        "model": "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2",
        "schema_version": "2.0.0",
        "observed_at": "2026-09-14T00:00:00Z",
        "integrity": "PASS",
        "registry": {"FAST_MOMENTUM": "PROMOTION_CANDIDATE", "MEDIUM_MOMENTUM": "PROMOTION_CANDIDATE"},
        "execution_effect": "NONE",
        "ready_allowed": False,
        "outcome_used_for_arbitration": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }


def _planner(path: Path, *, detection_id="DET-1", symbol="AAAUSDT", cell="FAST_MOMENTUM", lane="FAST"):
    payload = {
        "model": "SPOT_V4_ENTRY_PLANNER_SHADOW_V1",
        "schema_version": "1.0.0",
        "current_generation_id": detection_id,
        "symbol": symbol,
        "matrix_cell": cell,
        "lane": lane,
        "side": "LONG",
        "entry_plan_id": "EPL-1",
        "entry_plan_state": "READY_FOR_TIMING",
        "entry_type": "CURRENT_PRICE",
        "entry_reference_price": 1.0,
        "entry_zone_low": 0.99,
        "entry_zone_high": 1.0,
        "entry_condition": "ENTRY_WINDOW_OPEN",
        "fill_price": 0.995,
        "invalidation_price": 0.97,
        "invalidation_source": "15M_BOS_STRUCTURE",
        "risk_pct": 2.512563,
        "rr_to_tp1": 2.0,
        "remaining_room_pct": 8.0,
        "targets": [1.045, 1.08, 1.12],
        "target_sources": ["STRUCTURAL_TP1", "STRUCTURAL_TP2", "RUNNER"],
        "evidence_missing": [],
        "plan_sha256": "plan-sha-1",
        "execution_effect": "NONE",
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def _route(planner_path: Path, *, detection_id="DET-1", signal_id="MSP-SO-1", symbol="AAAUSDT", cell="FAST_MOMENTUM", lane="FAST"):
    return {
        "state": "P4_SHADOW_INTAKE_REVIEWABLE",
        "p4_intake_accepted": True,
        "p4_reviewable": True,
        "canonical_ready_eligible": False,
        "execution_effect": "NONE",
        "detection_id": detection_id,
        "signal_id": signal_id,
        "symbol": symbol,
        "primary_cell": cell,
        "primary_lane": lane,
        "primary_strategy": "MOMENTUM",
        "p3_provenance_sha256": "prov-sha-1",
        "planner_path": str(planner_path),
        "planner": {"plan_sha256": "plan-sha-1", "entry_plan_id": "EPL-1"},
    }


def _p4(routes):
    return {
        "model": "SPOT_V4_P3_P4_SHADOW_INTAKE_V1",
        "schema_version": "1.0.0",
        "observed_at": "2026-09-14T00:00:00Z",
        "integrity": "PASS",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "canonical_ready_eligible": False,
        "historical_structure_reconstruction": False,
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "routes": routes,
    }


def _rise(root: Path, *, detection_id="DET-1", symbol="AAAUSDT", profile="FAST_EXPLOSIVE", confidence="MEDIUM"):
    reg = root / "registrations"
    reg.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": "SPOT_V4_RISE_PROFILE_SHADOW_V3",
        "schema_version": "3.0.0",
        "detection_id": detection_id,
        "symbol": symbol,
        "frozen_at": "2026-09-14T00:00:00Z",
        "execution_effect": "NONE",
        "profile_assignment_uses_outcome": False,
        "decision_profile": {
            "primary_profile": profile,
            "profile_confidence": confidence,
            "profile_subtype": "TEST",
            "entry_model": "CURRENT_PRICE",
            "profile_support": ["TEST_CAUSAL_SUPPORT"],
            "selection_uses_outcome": False,
        },
    }
    (reg / f"{detection_id}.json").write_text(json.dumps(payload), encoding="utf-8")


def test_zero_natural_route_fails_closed(tmp_path: Path):
    result = p12mod.build(_p4([]), _acceptance(ready=False), _arbitrator(), rise_root=tmp_path)
    assert result["integrity"] == "PASS"
    assert result["status"] == "WAIT_SAMPLE"
    assert result["canonical_ready_paper_count"] == 0
    fsc = fscmod.build(result)
    assert fsc["integrity"] == "PASS"
    assert fsc["status"] == "WAIT_SAMPLE"
    assert fsc["canonical_ready_paper_count"] == 0


def test_positive_wave1_generation_becomes_canonical_paper_only(tmp_path: Path):
    planner_path = tmp_path / "planner.json"
    _planner(planner_path)
    route = _route(planner_path)
    _rise(tmp_path)
    result = p12mod.build(_p4([route]), _acceptance(ready=True), _arbitrator(), rise_root=tmp_path)
    assert result["integrity"] == "PASS"
    assert result["canonical_ready_paper_count"] == 1
    decision = result["decisions"][0]
    assert decision["state"] == "TRADEABLE_PAPER"
    assert decision["identity"]["generation_id"] == "MSP-SO-1"
    assert decision["trade_plan"]["targets"] == [1.045, 1.08, 1.12]
    assert decision["fresh_generation_requalifiable"] is True
    assert decision["symbol_blacklist_mutation"] is False
    fsc = fscmod.build(result)
    assert fsc["status"] == "CANONICAL_READY_PAPER_AVAILABLE"
    assert fsc["canonical_ready_paper_count"] == 1
    signal = fsc["signals"][0]
    assert signal["canonical_status"] == "READY"
    assert signal["mode"] == "PAPER"
    assert signal["live_execution"] == "HARD_BLOCKED"
    assert signal["entry_plan"]["entry_price"] == 0.995
    assert signal["invalidation"]["price"] == 0.97
    assert signal["targets"] == [1.045, 1.08, 1.12]


def test_no_edge_profile_soft_blocks_only_current_generation(tmp_path: Path):
    planner_path = tmp_path / "planner.json"
    _planner(planner_path)
    _rise(tmp_path, profile="NO_EDGE_UNCLASSIFIED", confidence="NONE")
    first = p12mod.build(_p4([_route(planner_path)]), _acceptance(ready=True), _arbitrator(), rise_root=tmp_path)
    decision = first["decisions"][0]
    assert decision["state"] == "SOFT_BLOCK_CURRENT_GENERATION"
    assert decision["canonical_ready_paper"] is False
    assert decision["symbol_blacklist_mutation"] is False
    assert decision["fresh_generation_requalifiable"] is True

    planner2 = tmp_path / "planner2.json"
    _planner(planner2, detection_id="DET-2")
    _rise(tmp_path, detection_id="DET-2", profile="FAST_EXPLOSIVE", confidence="HIGH")
    second_route = _route(planner2, detection_id="DET-2", signal_id="MSP-SO-2")
    second = p12mod.build(_p4([second_route]), _acceptance(ready=True), _arbitrator(), rise_root=tmp_path)
    assert second["decisions"][0]["state"] == "TRADEABLE_PAPER"
    assert second["decisions"][0]["identity"]["generation_id"] == "MSP-SO-2"


def test_low_profile_confidence_soft_blocks_current_generation(tmp_path: Path):
    planner_path = tmp_path / "planner.json"
    _planner(planner_path)
    _rise(tmp_path, profile="FAST_EXPLOSIVE", confidence="LOW")
    result = p12mod.build(_p4([_route(planner_path)]), _acceptance(ready=True), _arbitrator(), rise_root=tmp_path)
    assert result["decisions"][0]["state"] == "SOFT_BLOCK_CURRENT_GENERATION"
    assert result["canonical_ready_paper_count"] == 0


def test_acceptance_gate_blocks_even_positive_profile(tmp_path: Path):
    planner_path = tmp_path / "planner.json"
    _planner(planner_path)
    _rise(tmp_path, profile="FAST_EXPLOSIVE", confidence="HIGH")
    result = p12mod.build(_p4([_route(planner_path)]), _acceptance(ready=False), _arbitrator(), rise_root=tmp_path)
    assert result["decisions"][0]["state"] == "WAIT"
    assert result["decisions"][0]["reasons"] == ["P4_ACCEPTANCE_NOT_DESCRIPTIVE_READY"]
    assert result["canonical_ready_paper_count"] == 0


def test_incomplete_trade_plan_waits(tmp_path: Path):
    planner_path = tmp_path / "planner.json"
    payload = _planner(planner_path)
    payload["targets"] = []
    payload["evidence_missing"] = ["TARGET_PROVIDER_EVIDENCE_MISSING"]
    planner_path.write_text(json.dumps(payload), encoding="utf-8")
    _rise(tmp_path)
    result = p12mod.build(_p4([_route(planner_path)]), _acceptance(ready=True), _arbitrator(), rise_root=tmp_path)
    decision = result["decisions"][0]
    assert decision["state"] == "WAIT"
    assert decision["canonical_ready_paper"] is False
    assert any("TARGET" in reason for reason in decision["reasons"])


def test_non_wave1_route_is_not_global_rejected(tmp_path: Path):
    planner_path = tmp_path / "planner.json"
    _planner(planner_path, cell="MEDIUM_TREND_FOLLOWING", lane="MEDIUM")
    route = _route(planner_path, cell="MEDIUM_TREND_FOLLOWING", lane="MEDIUM")
    result = p12mod.build(_p4([route]), _acceptance(ready=True), _arbitrator(), rise_root=tmp_path)
    assert result["integrity"] == "PASS"
    assert result["decisions"] == []
    assert result["status"] == "WAIT_SAMPLE"


def test_upstream_blocked_wave1_route_without_generation_identity_waits(tmp_path: Path):
    route = {
        "state": "UPSTREAM_BLOCKED",
        "p4_intake_accepted": False,
        "p4_reviewable": False,
        "canonical_ready_eligible": False,
        "execution_effect": "NONE",
        "detection_id": "DET-WAIT-1",
        "signal_id": "",
        "symbol": "WAITUSDT",
        "primary_cell": "FAST_MOMENTUM",
        "primary_lane": "FAST",
        "primary_strategy": "MOMENTUM",
        "p3_provenance_sha256": None,
        "upstream_reason": "WAIT_NATIVE_PROVENANCE",
    }
    result = p12mod.build(_p4([route]), _acceptance(ready=False), _arbitrator(), rise_root=tmp_path)
    assert result["integrity"] == "PASS"
    assert result["canonical_ready_paper_count"] == 0
    assert result["decisions"][0]["state"] == "WAIT"
    assert result["decisions"][0]["reasons"] == ["P4_ROUTE_NOT_REVIEWABLE"]
    assert result["decisions"][0]["fresh_generation_requalifiable"] is True
    assert result["decisions"][0]["symbol_blacklist_mutation"] is False
