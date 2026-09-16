from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE_PATH = Path(__file__).resolve().parents[1] / "research" / "spot_v4_p3_p4_timing_refresh_v1_1.py"
spec = importlib.util.spec_from_file_location("timing_refresh_v1_1", MODULE_PATH)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(MOD)
BASE = MOD.BASE


def safe_p3(routes):
    return {
        "model": BASE.P3_MODEL,
        "source_integrity": "PASS",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "p4_shadow_only": True,
        "selection_uses_outcome": False,
        "historical_structure_reconstruction": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "routes": routes,
        "route_count": len(routes),
        "p4_shadow_eligible_count": sum(1 for r in routes if r.get("p4_shadow_eligible") is True),
    }


class TimingRefreshV11Tests(unittest.TestCase):
    def test_p4_eligible_swing_is_delegated_without_fast_builder(self):
        swing = {
            "symbol": "TESTUSDT",
            "detection_id": "DET-SWING",
            "signal_id": "MSP-SO-SWING",
            "primary_cell": "SWING_BREAKOUT",
            "primary_lane": "SWING",
            "primary_strategy": "BREAKOUT",
            "state": BASE.P3_PASS_STATE,
            "p4_shadow_eligible": True,
            "p2_promotable": True,
            "ready_allowed": False,
            "execution_effect": "NONE",
            "provenance_sha256": "prov-swing",
        }
        called = {"builder": False}
        def builder(_):
            called["builder"] = True
            raise AssertionError("FAST/MEDIUM builder must not receive SWING")
        with tempfile.TemporaryDirectory() as tmp:
            result = MOD.run_refresh(
                safe_p3([swing]),
                signal_root=Path(tmp) / "union",
                output_root=Path(tmp) / "refresh",
                build_one=builder,
                observed_at="2026-09-16T00:00:00Z",
            )
        self.assertEqual(result["integrity"], "PASS")
        self.assertEqual(result["delegated_swing_count"], 1)
        self.assertEqual(result["routes"][0]["state"], "TIMING_REFRESH_DELEGATED_SWING_ADAPTER")
        self.assertFalse(called["builder"])
        self.assertFalse(result["ready_mutation"])
        self.assertFalse(result["live_order_change"])


if __name__ == "__main__":
    unittest.main()
