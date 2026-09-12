from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


p3 = load_module("spot_v4_causal_provenance_gate_v1_1", ROOT / "research" / "spot_v4_causal_provenance_gate_v1_1.py")


class P3V11Tests(unittest.TestCase):
    def test_accepts_arbitrator_v2_contract(self):
        payload = {
            "model": p3.ARBITRATOR_V2,
            "schema_version": p3.ARBITRATOR_V2_SCHEMA,
            "registry_mutated_by_v2": False,
            "owner_policy": {},
        }
        self.assertEqual(p3.validate_arbitrator_version(payload), [])

    def test_rejects_arbitrator_v2_schema_drift(self):
        payload = {
            "model": p3.ARBITRATOR_V2,
            "schema_version": "9.9.9",
            "registry_mutated_by_v2": False,
            "owner_policy": {},
        }
        self.assertIn("ARBITRATOR_V2_SCHEMA_MISMATCH", p3.validate_arbitrator_version(payload))

    def test_v2_nonpromotable_route_remains_blocked(self):
        arb = {
            "model": p3.ARBITRATOR_V2,
            "schema_version": p3.ARBITRATOR_V2_SCHEMA,
            "integrity": "PASS",
            "execution_effect": "NONE",
            "ready_allowed": False,
            "outcome_used_for_arbitration": False,
            "production_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "registry_mutated_by_v2": False,
            "owner_policy": {},
            "observed_at": "2026-09-12T03:00:00Z",
            "routes": [{
                "detection_id": "DET-k",
                "symbol": "KERNELUSDT",
                "primary_cell": None,
                "primary_lane": None,
                "primary_strategy": None,
                "promotable": False,
                "ready_allowed": False,
                "execution_effect": "NONE",
                "conflict_state": "NO_PROMOTABLE_MATCH",
                "arbitration_reason": "NO_PROMOTION_CANDIDATE_CELL_MATCHED",
            }],
        }
        with tempfile.TemporaryDirectory() as td:
            result = p3.run_gate(arb, signal_dir=Path(td), observed_at="2026-09-12T03:01:00Z")
        self.assertEqual(result["model"], p3.MODEL)
        self.assertEqual(result["schema_version"], p3.SCHEMA_VERSION)
        self.assertEqual(result["source_arbitrator_model_actual"], p3.ARBITRATOR_V2)
        self.assertEqual(result["routes"][0]["state"], "BLOCKED_BY_P2_ARBITRATION")


if __name__ == "__main__":
    unittest.main()
