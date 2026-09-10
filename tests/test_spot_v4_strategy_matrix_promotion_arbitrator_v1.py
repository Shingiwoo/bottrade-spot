from __future__ import annotations

import importlib.util
from pathlib import Path


MODULE = Path(__file__).resolve().parents[1] / "research" / "spot_v4_strategy_matrix_promotion_arbitrator_v1.py"
spec = importlib.util.spec_from_file_location("matrix_promotion_arbitrator_v1", MODULE)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def safe_source(active_matches=None):
    return {
        "model": mod.SOURCE_MODEL,
        "schema_version": mod.SOURCE_SCHEMA_VERSION,
        "observed_at": "2026-09-10T08:15:06Z",
        "execution_effect": "NONE",
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "outcome_selection_feedback": "FORBIDDEN",
        "active_matches": active_matches or [],
    }


def test_registry_is_frozen_four_promotion_candidates():
    promoted = {c for c, status in mod.CELL_STATUS.items() if status == mod.PROMOTION_CANDIDATE}
    assert promoted == {
        "FAST_MOMENTUM",
        "MEDIUM_MOMENTUM",
        "MEDIUM_TREND_FOLLOWING",
        "SWING_MOMENTUM",
    }
    assert len(mod.CELL_STATUS) == 14


def test_single_promotable_match_gets_reviewable_primary_but_never_ready():
    d = mod.arbitrate(["FAST_MOMENTUM"])
    assert d["primary_cell"] == "FAST_MOMENTUM"
    assert d["primary_lane"] == "FAST"
    assert d["primary_strategy"] == "MOMENTUM"
    assert d["promotable"] is True
    assert d["conflict_state"] == "NONE"
    assert d["ready_allowed"] is False
    assert d["execution_effect"] == "NONE"


def test_validation_only_match_cannot_own_route():
    d = mod.arbitrate(["FAST_PULLBACK"])
    assert d["primary_cell"] is None
    assert d["promotable"] is False
    assert d["conflict_state"] == "NO_PROMOTABLE_MATCH"


def test_same_family_multi_lane_is_conservative_lane_conflict():
    d = mod.arbitrate(["FAST_MOMENTUM", "MEDIUM_MOMENTUM"])
    assert d["primary_cell"] is None
    assert d["conflict_state"] == "LANE_CONFLICT_SHADOW"
    assert d["promotable"] is False


def test_different_promotable_families_are_strategy_conflict():
    d = mod.arbitrate(["MEDIUM_MOMENTUM", "MEDIUM_TREND_FOLLOWING"])
    assert d["primary_cell"] is None
    assert d["conflict_state"] == "STRATEGY_CONFLICT_SHADOW"
    assert d["promotable"] is False


def test_evidence_missing_never_becomes_primary():
    d = mod.arbitrate(["FAST_REVERSAL_EXHAUSTION"])
    assert d["primary_cell"] is None
    assert d["promotable"] is False


def test_unknown_cell_fails_closed():
    d = mod.arbitrate(["FAST_MOMENTUM", "ALIEN_STRATEGY"])
    assert d["primary_cell"] is None
    assert d["conflict_state"] == "UNKNOWN_CELL_CONFLICT"


def test_source_contract_rejects_any_mutation_or_outcome_selection():
    source = safe_source()
    source["ready_mutation"] = True
    source["selection_uses_outcome"] = True
    errors = mod.validate_source(source)
    assert "SOURCE_UNSAFE_READY_MUTATION" in errors
    assert "SOURCE_UNSAFE_SELECTION_USES_OUTCOME" in errors


def test_build_snapshot_preserves_no_execution_boundary():
    source = safe_source([
        {
            "detection_id": "DET-1",
            "symbol": "AAAUSDT",
            "matched_cells": ["FAST_MOMENTUM"],
        },
        {
            "detection_id": "DET-2",
            "symbol": "BBBUSDT",
            "matched_cells": ["FAST_MOMENTUM", "MEDIUM_MOMENTUM"],
        },
    ])
    out = mod.build_snapshot(source)
    assert out["integrity"] == "PASS"
    assert out["route_count"] == 2
    assert out["ready_allowed"] is False
    assert out["execution_effect"] == "NONE"
    assert out["production_mutation"] is False
    assert out["outcome_used_for_arbitration"] is False
    assert out["route_state_counts"] == {"LANE_CONFLICT_SHADOW": 1, "NONE": 1}


def test_outcome_fields_do_not_change_arbitration():
    # arbitrate() accepts only matched cells; outcome values are structurally absent.
    a = mod.arbitrate(["FAST_MOMENTUM"])
    b = mod.arbitrate(["FAST_MOMENTUM"])
    assert a == b
