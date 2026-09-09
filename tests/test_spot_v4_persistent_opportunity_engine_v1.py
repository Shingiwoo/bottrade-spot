from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "spot_v4_persistent_opportunity_engine_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_persistent_opportunity_engine_v1", MODULE_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_vet_like_delayed_ignition_keeps_lineage_across_generation_changes():
    opportunity = MODULE.new_opportunity(
        opportunity_id="VET-13AUG",
        symbol="VETUSDT",
        detected_at="2026-08-13T12:19:00Z",
        detected_price=0.00448,
        generation_id="g1",
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-08-14T00:00:00Z",
            "generation_id": "g2",
            "dormant": True,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-08-19T13:00:00Z",
            "pre_ignition": True,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
    )
    assert opportunity.opportunity_id == "VET-13AUG"
    assert opportunity.lineage_id == "VET-13AUG"
    assert set(opportunity.generation_ids) == {"g1", "g2"}
    assert opportunity.state == "PRE_IGNITION"


def test_persistent_acceptance_is_soft_evidence_not_universal_entry_veto():
    opportunity = MODULE.new_opportunity(
        opportunity_id="x",
        symbol="XUSDT",
        detected_at="2026-09-01T00:00:00Z",
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-09-01T01:00:00Z",
            "structure_15m": True,
            "execution_5m": True,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
    )
    assert opportunity.state == "ENTRY_WINDOW"
    assert opportunity.active_execution_blockers == []
    assert opportunity.soft_evidence_blockers == ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"]


def test_severe_chase_blocks_entry_window_but_does_not_kill_opportunity():
    opportunity = MODULE.new_opportunity(
        opportunity_id="x",
        symbol="XUSDT",
        detected_at="2026-09-01T00:00:00Z",
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-09-01T01:00:00Z",
            "structure_15m": True,
            "execution_5m": True,
            "blockers": ["SEVERE_CHASE"],
        },
    )
    assert opportunity.state == "STRUCTURE_FORMING"
    assert opportunity.invalidated_at is None
    assert opportunity.active_execution_blockers == ["SEVERE_CHASE"]


def test_1h_confirmation_is_secondary_and_does_not_move_first_entry_window():
    opportunity = MODULE.new_opportunity(
        opportunity_id="x",
        symbol="XUSDT",
        detected_at="2026-09-01T00:00:00Z",
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-09-01T01:00:00Z",
            "structure_15m": True,
            "execution_5m": True,
            "confirmation_1h": False,
            "blockers": [],
        },
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-09-01T02:00:00Z",
            "structure_15m": True,
            "execution_5m": True,
            "confirmation_1h": True,
            "blockers": [],
        },
    )
    assert opportunity.first_entry_window_at == "2026-09-01T01:00:00Z"
    assert opportunity.first_1h_confirmation_at == "2026-09-01T02:00:00Z"


def test_structural_invalidation_is_terminal_and_sticky():
    opportunity = MODULE.new_opportunity(
        opportunity_id="x",
        symbol="XUSDT",
        detected_at="2026-09-01T00:00:00Z",
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-09-01T01:00:00Z",
            "structural_invalidated": True,
            "blockers": ["STRUCTURAL_INVALIDATION"],
        },
    )
    assert opportunity.state == "INVALIDATED"
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-09-02T01:00:00Z",
            "structure_15m": True,
            "execution_5m": True,
            "blockers": [],
        },
    )
    assert opportunity.state == "INVALIDATED"


def test_observation_before_detection_is_rejected():
    opportunity = MODULE.new_opportunity(
        opportunity_id="x",
        symbol="XUSDT",
        detected_at="2026-09-01T00:00:00Z",
    )
    with pytest.raises(ValueError, match="OBSERVED_BEFORE_DETECTION"):
        MODULE.requalify(
            opportunity,
            {"observed_at": "2026-08-31T23:59:00Z"},
        )


def test_contract_is_research_only_and_non_mutating():
    contract = MODULE.engine_contract()
    assert contract["primary_structure_tf"] == "15m"
    assert contract["execution_precision_tf"] == "5m"
    assert contract["secondary_confirmation_tf"] == "1h"
    assert contract["secondary_confirmation_blocks_entry"] is False
    assert contract["persistent_acceptance_is_universal_hard_blocker"] is False
    assert all(value is False for value in contract["mutation_contract"].values())
