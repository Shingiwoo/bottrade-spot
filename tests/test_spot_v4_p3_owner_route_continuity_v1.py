from __future__ import annotations

import importlib.util
import json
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


p3 = load_module("spot_v4_causal_provenance_gate_v1_1_owner_test", ROOT / "research" / "spot_v4_causal_provenance_gate_v1_1.py")

WATERMARK = "2026-09-14T04:01:16Z"


def arb(routes):
    return {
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
        "observed_at": "2026-09-15T10:30:00Z",
        "routes": routes,
    }


def route(det="DET-QTUM", symbol="QTUMUSDT", cell="FAST_MOMENTUM", lane="FAST", strategy="MOMENTUM"):
    return {
        "detection_id": det,
        "symbol": symbol,
        "primary_cell": cell,
        "primary_lane": lane,
        "primary_strategy": strategy,
        "promotable": True,
        "ready_allowed": False,
        "execution_effect": "NONE",
    }


def registration(det="DET-QTUM", symbol="QTUMUSDT", *, registered_at="2026-09-15T10:00:00Z", cell="FAST_MOMENTUM", lane="FAST", strategy="MOMENTUM"):
    return {
        "model": "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1",
        "schema_version": "1.0.0",
        "detection_id": det,
        "symbol": symbol,
        "primary_cell": cell,
        "primary_lane": lane,
        "primary_strategy": strategy,
        "registered_at": registered_at,
        "owner_persistence_policy": "FROZEN_REGISTRATION_POST_ACTIVATION_V1",
        "owner_persistence_eligible": True,
        "owner_persistence_not_before": WATERMARK,
        "execution_effect": "NONE",
        "canonical_ready_eligible": False,
        "historical_backfill": False,
        "historical_structure_reconstruction": False,
        "live_order_change": False,
        "paper_execution_mutation": False,
        "production_mutation": False,
        "ready_allowed": False,
        "ready_mutation": False,
        "selection_uses_outcome": False,
        "strategy_mutation": False,
        "telegram_mutation": False,
    }


def provenance(det="DET-QTUM", symbol="QTUMUSDT", *, choch="2026-09-15T10:05:00Z", bos="2026-09-15T10:10:00Z", trigger="2026-09-15T10:15:00Z", decision="2026-09-15T10:16:00Z", cell="FAST_MOMENTUM", lane="FAST", strategy="MOMENTUM"):
    return {
        "model": "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1",
        "schema_version": "1.1.0",
        "execution_effect": "NONE",
        "selection_uses_outcome": False,
        "native_forward_observability": True,
        "historical_reconstruction": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "identity": {
            "detection_id": det,
            "symbol": symbol,
            "matrix_cell": cell,
            "lane": lane,
            "strategy_id": strategy,
            "producer": "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1",
        },
        "first_choch_tf": "15m",
        "first_choch_at": choch,
        "first_choch_price": 1.0,
        "first_bos_tf": "15m",
        "first_bos_at": bos,
        "first_bos_price": 1.1,
        "entry_trigger_tf": "5m",
        "entry_trigger_type": "CLOSED_5M_REFINEMENT",
        "entry_trigger_at": trigger,
        "decision_at": decision,
        "missing_provenance_fields": [],
        "provenance_errors": [],
    }


class Harness:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.reg_dir = self.root / "registrations"
        self.sig_dir = self.root / "signals"
        self.reg_dir.mkdir()
        self.sig_dir.mkdir()
        self.watermark = self.root / "FROZEN_OWNER_PERSISTENCE_WATERMARK"
        self.watermark.write_text(WATERMARK + "\n", encoding="utf-8")

    def close(self):
        self.tmp.cleanup()

    def put_reg(self, row):
        (self.reg_dir / f"{row['detection_id']}.json").write_text(json.dumps(row), encoding="utf-8")

    def put_signal(self, prov):
        det = prov["identity"]["detection_id"]
        symbol = prov["identity"]["symbol"]
        payload = {"signal_id": f"SIG-{det}", "detection_id": det, "symbol": symbol, "structure_provenance": prov}
        (self.sig_dir / f"SIG-{det}.json").write_text(json.dumps(payload), encoding="utf-8")

    def run(self, payload, observed_at="2026-09-15T11:00:00Z"):
        return p3.run_gate(
            payload,
            signal_dir=self.sig_dir,
            observed_at=observed_at,
            owner_registration_dir=self.reg_dir,
            owner_persistence_watermark_file=self.watermark,
        )


class OwnerRouteContinuityTests(unittest.TestCase):
    def setUp(self):
        self.h = Harness()

    def tearDown(self):
        self.h.close()

    def test_current_p2_has_precedence_over_same_frozen_owner(self):
        self.h.put_reg(registration())
        result = self.h.run(arb([route()]))
        self.assertEqual(result["route_count"], 1)
        self.assertEqual(result["routes"][0]["p3_route_source"], "CURRENT_P2_ROUTE")
        self.assertEqual(result["owner_route_continuity"]["fallback_route_count"], 0)

    def test_valid_frozen_owner_fallback_reaches_unchanged_p3_validator(self):
        self.h.put_reg(registration())
        self.h.put_signal(provenance())
        result = self.h.run(arb([]))
        self.assertEqual(result["source_integrity"], "PASS")
        self.assertEqual(result["route_count"], 1)
        self.assertEqual(result["p4_shadow_eligible_count"], 1)
        self.assertEqual(result["routes"][0]["state"], "PROVENANCE_GATE_PASS_SHADOW")
        self.assertEqual(result["routes"][0]["p3_route_source"], "FROZEN_OWNER_REGISTRATION")

    def test_qtum_c98_celr_all_get_fallback_routes(self):
        fixtures = [("DET-QTUM", "QTUMUSDT"), ("DET-C98", "C98USDT"), ("DET-CELR", "CELRUSDT")]
        for det, symbol in fixtures:
            self.h.put_reg(registration(det, symbol))
            self.h.put_signal(provenance(det, symbol))
        result = self.h.run(arb([]))
        self.assertEqual(result["route_count"], 3)
        self.assertEqual(result["p4_shadow_eligible_count"], 3)
        self.assertEqual({r["symbol"] for r in result["routes"]}, {"QTUMUSDT", "C98USDT", "CELRUSDT"})

    def test_non_frozen_registration_is_not_revived(self):
        row = registration()
        row["owner_persistence_policy"] = None
        row["owner_persistence_eligible"] = False
        self.h.put_reg(row)
        result = self.h.run(arb([]))
        self.assertEqual(result["route_count"], 0)
        self.assertEqual(result["owner_route_continuity"]["valid_registration_count"], 0)

    def test_current_p2_identity_drift_fails_closed(self):
        self.h.put_reg(registration())
        result = self.h.run(arb([route(symbol="C98USDT")]))
        self.assertEqual(result["source_integrity"], "FAIL")
        self.assertEqual(result["routes"][0]["state"], "P2_OWNER_IDENTITY_MISMATCH")
        self.assertFalse(result["routes"][0]["p4_shadow_eligible"])

    def test_fallback_provenance_exact_identity_mismatch_is_rejected(self):
        self.h.put_reg(registration())
        self.h.put_signal(provenance(cell="FAST_BREAKOUT"))
        result = self.h.run(arb([]))
        self.assertEqual(result["routes"][0]["state"], "FROZEN_OWNER_PROVENANCE_REJECTED")
        self.assertIn("FROZEN_OWNER_PROVENANCE_MATRIX_CELL_MISMATCH", result["routes"][0]["errors"])
        self.assertEqual(result["p4_shadow_eligible_count"], 0)

    def test_stale_pre_registration_provenance_is_rejected(self):
        self.h.put_reg(registration(registered_at="2026-09-15T10:10:00Z"))
        self.h.put_signal(provenance(choch="2026-09-15T10:05:00Z", bos="2026-09-15T10:12:00Z", trigger="2026-09-15T10:15:00Z"))
        result = self.h.run(arb([]))
        self.assertEqual(result["routes"][0]["state"], "FROZEN_OWNER_PROVENANCE_REJECTED")
        self.assertIn("FROZEN_OWNER_PROVENANCE_NOT_POST_REGISTRATION", result["routes"][0]["errors"])

    def test_incomplete_causal_provenance_remains_rejected_by_p3(self):
        self.h.put_reg(registration())
        prov = provenance()
        prov["entry_trigger_at"] = None
        prov["missing_provenance_fields"] = ["entry_trigger_at"]
        self.h.put_signal(prov)
        result = self.h.run(arb([]))
        self.assertEqual(result["routes"][0]["state"], "PROVENANCE_REJECTED")
        self.assertFalse(result["routes"][0]["p4_shadow_eligible"])
        self.assertIn("entry_trigger_at", result["routes"][0]["missing_fields"])

    def test_missing_owner_source_does_not_change_current_p2_semantics(self):
        missing = self.h.root / "missing"
        result = p3.run_gate(
            arb([route()]),
            signal_dir=self.h.sig_dir,
            observed_at="2026-09-15T11:00:00Z",
            owner_registration_dir=missing,
            owner_persistence_watermark_file=missing / "watermark",
        )
        self.assertEqual(result["source_integrity"], "PASS")
        self.assertEqual(result["route_count"], 1)
        self.assertEqual(result["routes"][0]["state"], "WAIT_NATIVE_PROVENANCE")
        self.assertEqual(result["routes"][0]["p3_route_source"], "CURRENT_P2_ROUTE")


if __name__ == "__main__":
    unittest.main()
