from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research" / "spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_preregister.py"
V31 = ROOT / "research" / "fixtures" / "spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json"

spec = importlib.util.spec_from_file_location("eplr_bridge_preregister", SCRIPT)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_preregister_exact_identity_contract():
    result = MOD.build_preregistration(V31, observed_at="2026-09-20T04:55:00Z")
    assert result["summary"]["planner_row_count"] == 37
    assert result["summary"]["unique_eplr_count"] == 37
    assert result["summary"]["planner_admissible_count"] == 10
    assert result["summary"]["diagnostic_only_count"] == 27
    assert result["summary"]["entry_type_counts"] == {
        "CURRENT_PRICE": 19,
        "PENDING_PULLBACK": 8,
        "PENDING_RETEST": 10,
    }
    assert result["summary"]["plan_state_counts"] == {
        "EVIDENCE_MISSING": 26,
        "WAITING_FOR_FILL": 11,
    }


def test_admissible_means_reviewable_waiting_plan_only():
    result = MOD.build_preregistration(V31, observed_at="2026-09-20T04:55:00Z")
    admitted = [row for row in result["rows"] if row["planner_admissible"]]
    assert len(admitted) == 10
    assert all(row["entry_plan_state"] == "WAITING_FOR_FILL" for row in admitted)
    assert all(row["p4_reviewable"] is True for row in admitted)
    assert all(row["route_state"] == "P4_SHADOW_INTAKE_REVIEWABLE" for row in admitted)
    assert all(row["evidence_missing"] == [] for row in admitted)


def test_every_row_pins_eplr_plan_and_file_hash():
    result = MOD.build_preregistration(V31, observed_at="2026-09-20T04:55:00Z")
    ids = [row["entry_plan_id"] for row in result["rows"]]
    assert len(ids) == len(set(ids)) == 37
    assert all(plan_id.startswith("EPLR-") for plan_id in ids)
    assert all(len(str(row["plan_sha256"])) == 64 for row in result["rows"])
    assert all(len(str(row["planner_file_sha256"])) == 64 for row in result["rows"])


def test_preregister_contains_no_outcome_fields():
    result = MOD.build_preregistration(V31, observed_at="2026-09-20T04:55:00Z")
    assert result["outcome_source_read"] is False
    assert result["market_outcome_read"] is False
    assert result["selection_uses_outcome"] is False
    for row in result["rows"]:
        assert MOD.contains_forbidden_outcome_key(row) is None


def test_settlement_policy_is_frozen_and_conservative():
    policy = MOD.SETTLEMENT_POLICY
    assert policy["interval"] == "5m"
    assert policy["horizon_hours"] == 24
    assert policy["prefill_invalidation"] == "INVALIDATED_UNFILLED"
    assert policy["entry_and_invalidation_same_bar"] == "AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR"
    assert policy["fill_bar_terminal_evidence"] == "EXCLUDED"
    assert policy["tp1_and_stop_same_bar_after_fill"] == "AMBIGUOUS_TP1_STOP_SAME_BAR"
    assert policy["target_recompute_from_fill"] is False
    assert policy["no_fill_horizon_is_trade_loss"] is False
    assert policy["swing_24h_nonterminal_is_failure"] is False


def test_v31_fixture_is_pinned():
    assert hashlib.sha256(V31.read_bytes()).hexdigest() == MOD.EXPECTED_V31_FIXTURE_SHA
    data = json.loads(V31.read_text())
    assert data["dataset_sha256"] == MOD.EXPECTED_V31_DATASET_SHA
