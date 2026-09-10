from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "research" / "spot_v4_causal_provenance_gate_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_causal_provenance_gate_v1", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def arbitrator_route(*, promotable: bool = True) -> dict:
    return {
        "symbol": "TESTUSDT",
        "detection_id": "DET-test",
        "primary_cell": "FAST_MOMENTUM" if promotable else None,
        "primary_lane": "FAST" if promotable else None,
        "primary_strategy": "MOMENTUM" if promotable else None,
        "promotable": promotable,
        "conflict_state": "NONE" if promotable else "LANE_CONFLICT_SHADOW",
        "arbitration_reason": "SINGLE_PROMOTION_CANDIDATE" if promotable else "SAME_STRATEGY_FAMILY_MATCHED_MULTIPLE_LANES",
        "ready_allowed": False,
        "execution_effect": "NONE",
    }


def arbitrator_payload(route: dict | None = None) -> dict:
    return {
        "model": mod.ARBITRATOR_MODEL,
        "integrity": "PASS",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "outcome_used_for_arbitration": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "observed_at": "2026-09-10T09:00:00Z",
        "routes": [route or arbitrator_route()],
    }


def valid_provenance() -> dict:
    return {
        "model": mod.PROVENANCE_MODEL,
        "schema_version": mod.PROVENANCE_SCHEMA,
        "execution_effect": "NONE",
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "native_forward_observability": True,
        "historical_reconstruction": False,
        "decision_at": "2026-09-10T08:20:00Z",
        "identity": {"symbol": "TESTUSDT", "detection_id": "DET-test"},
        "first_choch_tf": "15m",
        "first_choch_at": "2026-09-10T07:00:00Z",
        "first_choch_price": 1.00,
        "first_bos_tf": "15m",
        "first_bos_at": "2026-09-10T07:30:00Z",
        "first_bos_price": 1.02,
        "entry_trigger_tf": "5m",
        "entry_trigger_type": "BULLISH_RECLAIM",
        "entry_trigger_at": "2026-09-10T08:00:00Z",
        "structure_provenance_complete": True,
        "missing_provenance_fields": [],
        "provenance_errors": [],
        "provenance_sha256": "fixture",
    }


class CausalProvenanceGateTests(unittest.TestCase):
    def test_valid_causal_sequence_passes_for_p4_shadow_only(self) -> None:
        verdict = mod.validate_provenance(
            valid_provenance(),
            expected_symbol="TESTUSDT",
            expected_detection_id="DET-test",
            gate_at="2026-09-10T09:00:00Z",
        )
        self.assertEqual(verdict["state"], "PROVENANCE_GATE_PASS_SHADOW")
        self.assertTrue(verdict["p4_shadow_eligible"])

    def test_source_complete_flag_does_not_rescue_missing_trigger_timestamp(self) -> None:
        p = valid_provenance()
        p.pop("entry_trigger_at")
        p["structure_provenance_complete"] = True
        verdict = mod.validate_provenance(p, expected_symbol="TESTUSDT", expected_detection_id="DET-test", gate_at="2026-09-10T09:00:00Z")
        self.assertFalse(verdict["p4_shadow_eligible"])
        self.assertIn("entry_trigger_at", verdict["missing_fields"])

    def test_trigger_before_bos_fails_closed(self) -> None:
        p = valid_provenance()
        p["entry_trigger_at"] = "2026-09-10T07:20:00Z"
        verdict = mod.validate_provenance(p, expected_symbol="TESTUSDT", expected_detection_id="DET-test", gate_at="2026-09-10T09:00:00Z")
        self.assertIn("TRIGGER_BEFORE_BOS", verdict["errors"])

    def test_future_trigger_fails_closed(self) -> None:
        p = valid_provenance()
        p["entry_trigger_at"] = "2026-09-10T08:30:00Z"
        verdict = mod.validate_provenance(p, expected_symbol="TESTUSDT", expected_detection_id="DET-test", gate_at="2026-09-10T09:00:00Z")
        self.assertIn("TRIGGER_AFTER_PROVENANCE_DECISION", verdict["errors"])

    def test_detection_identity_mismatch_fails_closed(self) -> None:
        p = valid_provenance()
        p["identity"]["detection_id"] = "DET-other"
        verdict = mod.validate_provenance(p, expected_symbol="TESTUSDT", expected_detection_id="DET-test", gate_at="2026-09-10T09:00:00Z")
        self.assertIn("DETECTION_IDENTITY_MISMATCH", verdict["errors"])

    def test_historical_reconstruction_is_forbidden(self) -> None:
        p = valid_provenance()
        p["historical_reconstruction"] = True
        verdict = mod.validate_provenance(p, expected_symbol="TESTUSDT", expected_detection_id="DET-test", gate_at="2026-09-10T09:00:00Z")
        self.assertIn("HISTORICAL_RECONSTRUCTION_FORBIDDEN", verdict["errors"])

    def test_outcome_field_inside_provenance_is_forbidden(self) -> None:
        p = valid_provenance()
        p["mfe_pct"] = 99
        verdict = mod.validate_provenance(p, expected_symbol="TESTUSDT", expected_detection_id="DET-test", gate_at="2026-09-10T09:00:00Z")
        self.assertTrue(any(x.startswith("OUTCOME_FIELDS_PRESENT_IN_PROVENANCE") for x in verdict["errors"]))

    def test_non_promotable_p2_route_does_not_advance(self) -> None:
        route = arbitrator_route(promotable=False)
        result = mod.evaluate_route(route, provenance_records=[], gate_at="2026-09-10T09:00:00Z")
        self.assertEqual(result["state"], "BLOCKED_BY_P2_ARBITRATION")
        self.assertFalse(result["p4_shadow_eligible"])
        self.assertFalse(result["ready_allowed"])

    def test_missing_native_provenance_waits_instead_of_reconstructing(self) -> None:
        result = mod.evaluate_route(arbitrator_route(), provenance_records=[], gate_at="2026-09-10T09:00:00Z")
        self.assertEqual(result["state"], "WAIT_NATIVE_PROVENANCE")
        self.assertIn("NATIVE_PROVENANCE_NOT_FOUND", result["errors"])

    def test_multiple_native_records_are_ambiguous(self) -> None:
        record = {"source_file": "one.json", "signal_id": "A", "provenance": valid_provenance()}
        record2 = {"source_file": "two.json", "signal_id": "B", "provenance": valid_provenance()}
        result = mod.evaluate_route(arbitrator_route(), provenance_records=[record, record2], gate_at="2026-09-10T09:00:00Z")
        self.assertEqual(result["state"], "PROVENANCE_AMBIGUOUS")
        self.assertFalse(result["p4_shadow_eligible"])

    def test_arbitrator_safety_failure_blocks_all_routes(self) -> None:
        arb = arbitrator_payload()
        arb["ready_allowed"] = True
        with tempfile.TemporaryDirectory() as td:
            result = mod.run_gate(arb, signal_dir=Path(td), observed_at="2026-09-10T09:00:00Z")
        self.assertEqual(result["source_integrity"], "FAIL")
        self.assertEqual(result["routes"], [])
        self.assertFalse(result["ready_allowed"])

    def test_signal_outcomes_outside_structure_provenance_do_not_change_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            signal_dir = Path(td)
            signal = {
                "signal_id": "MSP-test",
                "symbol": "TESTUSDT",
                "detection_id": "DET-test",
                "highest_tp_hit": 10,
                "mfe_pct": 100.0,
                "mae_pct": -2.0,
                "structure_provenance": valid_provenance(),
            }
            (signal_dir / "signal.json").write_text(json.dumps(signal), encoding="utf-8")
            result_a = mod.run_gate(arbitrator_payload(), signal_dir=signal_dir, observed_at="2026-09-10T09:00:00Z")
            signal["highest_tp_hit"] = 0
            signal["mfe_pct"] = -99.0
            signal["mae_pct"] = -99.0
            (signal_dir / "signal.json").write_text(json.dumps(signal), encoding="utf-8")
            result_b = mod.run_gate(arbitrator_payload(), signal_dir=signal_dir, observed_at="2026-09-10T09:00:00Z")
        route_a = deepcopy(result_a["routes"][0])
        route_b = deepcopy(result_b["routes"][0])
        self.assertEqual(route_a, route_b)
        self.assertTrue(route_a["p4_shadow_eligible"])


if __name__ == "__main__":
    unittest.main()
