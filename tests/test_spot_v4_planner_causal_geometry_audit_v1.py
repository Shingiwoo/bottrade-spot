from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "research" / "spot_v4_planner_causal_geometry_audit_v1.py"
spec = importlib.util.spec_from_file_location("planner_geometry_audit_test", PATH)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def route():
    return {
        "detection_id": "DET-1",
        "signal_id": "SIG-1",
        "symbol": "TESTUSDT",
        "primary_cell": "FAST_MOMENTUM",
        "primary_lane": "FAST",
        "primary_strategy": "MOMENTUM",
        "provenance_sha256": "prov1",
    }


def signal():
    return {
        "detection_id": "DET-1",
        "signal_id": "SIG-1",
        "symbol": "TESTUSDT",
        "strategy_id": "MOMENTUM",
        "decision_at": "2026-09-15T12:56:02Z",
        "entry_reference": 10.0,
    }


def geometry(*, bottom=9.9, top=10.1, available="2026-09-15T12:00:00Z"):
    return {
        "status": "EVIDENCE_MISSING",
        "evidence_missing": [mod.BLOCKER],
        "support_resistance": {
            "policy": "MERGED_POINT_IN_TIME_ZONE_ENGINE",
            "room_gate_policy": "INSIDE_ACTIVE_RESISTANCE_ONLY",
            "room_distance_hard_gate": False,
            "room_gate_pass": False,
            "inside_active_resistance": True,
            "nearest_resistance": {
                "zone_id": "15m:RESISTANCE:PIVOT:1:10",
                "direction": "RESISTANCE",
                "bottom": bottom,
                "top": top,
                "base_price": 10.0,
                "timeframe": "15m",
                "method": "PIVOT",
                "origin_at": "2026-09-15T11:45:00Z",
                "available_at": available,
                "last_touch_at": "2026-09-15T12:45:00Z",
                "state": "ACTIVE",
                "mitigated_at": None,
                "strength_score": 20.0,
                "touch_episodes": 2,
                "sweep_episodes": 0,
                "accepted_retest": True,
                "maturity_pass": True,
            },
        },
    }


def plan(g):
    h = mod._sha(g)
    return {
        "model": mod.PLANNER_MODEL,
        "current_generation_id": "DET-1",
        "source_signal_id": "SIG-1",
        "source_provenance_sha256": "prov1",
        "symbol": "TESTUSDT",
        "matrix_cell": "FAST_MOMENTUM",
        "lane": "FAST",
        "geometry_cutoff_at": "2026-09-15T12:56:02Z",
        "market_fetch_scope": "BINANCE_SPOT_CLOSED_CANDLES_AT_OR_BEFORE_SIGNAL_DECISION",
        "geometry_snapshot_sha256": h,
        "plan_sha256": "plan1",
        "evidence_missing": [mod.BLOCKER],
    }


class PlannerCausalGeometryAuditV1Tests(unittest.TestCase):
    def test_causal_inside_resistance_is_confirmed(self):
        g = geometry()
        p = plan(g)
        out = mod.evaluate(route=route(), signal=signal(), persisted_plan=p, replay_plan=p, geometry=g)
        self.assertEqual(out["verdict"], "CAUSAL_BLOCK_CONFIRMED")
        self.assertTrue(out["entry_inside_blocking_zone"])
        self.assertEqual(out["blocking_resistance"]["timeframe"], "15m")
        self.assertFalse(out["room_distance_hard_gate"])
        self.assertEqual(out["be_authority"], "NO_CHANGE")

    def test_geometry_hash_mismatch_is_contradiction(self):
        g = geometry()
        p = plan(g)
        p["geometry_snapshot_sha256"] = "wrong"
        out = mod.evaluate(route=route(), signal=signal(), persisted_plan=p, replay_plan=plan(g), geometry=g)
        self.assertEqual(out["verdict"], "CAUSAL_BLOCK_CONTRADICTION")
        self.assertIn("GEOMETRY_HASH_MISMATCH", out["integrity_errors"])

    def test_zone_available_after_cutoff_is_contradiction(self):
        g = geometry(available="2026-09-15T13:00:00Z")
        p = plan(g)
        out = mod.evaluate(route=route(), signal=signal(), persisted_plan=p, replay_plan=p, geometry=g)
        self.assertEqual(out["verdict"], "CAUSAL_BLOCK_CONTRADICTION")
        self.assertIn("BLOCKING_ZONE_AVAILABLE_AT_AFTER_CUTOFF", out["integrity_errors"])

    def test_entry_outside_zone_is_contradiction(self):
        g = geometry(bottom=10.2, top=10.4)
        p = plan(g)
        out = mod.evaluate(route=route(), signal=signal(), persisted_plan=p, replay_plan=p, geometry=g)
        self.assertEqual(out["verdict"], "CAUSAL_BLOCK_CONTRADICTION")
        self.assertIn("ENTRY_NOT_INSIDE_BLOCKING_ZONE", out["integrity_errors"])

    def test_room_distance_never_becomes_hard_gate(self):
        g = geometry(bottom=9.999, top=10.01)
        p = plan(g)
        out = mod.evaluate(route=route(), signal=signal(), persisted_plan=p, replay_plan=p, geometry=g)
        self.assertEqual(out["room_gate_policy"], "INSIDE_ACTIVE_RESISTANCE_ONLY")
        self.assertFalse(out["room_distance_hard_gate"])

    def test_identity_mismatch_is_contradiction(self):
        g = geometry()
        p = plan(g)
        p["source_signal_id"] = "OTHER"
        out = mod.evaluate(route=route(), signal=signal(), persisted_plan=p, replay_plan=plan(g), geometry=g)
        self.assertEqual(out["verdict"], "CAUSAL_BLOCK_CONTRADICTION")
        self.assertIn("IDENTITY_MISMATCH:signal_id", out["integrity_errors"])


if __name__ == "__main__":
    unittest.main()
