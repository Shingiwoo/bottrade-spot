from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE_PATH = Path(__file__).resolve().parents[1] / "research" / "spot_v4_p3_p4_timing_refresh_v1.py"
spec = importlib.util.spec_from_file_location("timing_refresh", MODULE_PATH)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(MOD)


def safe_p3(route):
    return {
        "model": MOD.P3_MODEL,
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
        "routes": [route],
        "route_count": 1,
        "p4_shadow_eligible_count": int(route.get("p4_shadow_eligible") is True),
    }


def route(**overrides):
    base = {
        "symbol": "SYNUSDT",
        "detection_id": "DET-1",
        "signal_id": "MSP-SO-1",
        "primary_cell": "FAST_MOMENTUM",
        "primary_lane": "FAST",
        "primary_strategy": "MOMENTUM",
        "state": MOD.P3_PASS_STATE,
        "p4_shadow_eligible": True,
        "p2_promotable": True,
        "ready_allowed": False,
        "execution_effect": "NONE",
        "provenance_sha256": "prov-1",
    }
    base.update(overrides)
    return base


def signal(**overrides):
    base = {
        "signal_id": "MSP-SO-1",
        "symbol": "SYNUSDT",
        "detection_id": "DET-1",
        "lane": "FAST",
        "strategy_id": "MOMENTUM",
        "decision_at": "2026-09-15T12:56:02Z",
        "structure_provenance": {
            "model": MOD.STRUCTURE_MODEL,
            "decision_at": "2026-09-15T12:56:02Z",
            "provenance_sha256": "prov-1",
            "identity": {
                "detection_id": "DET-1",
                "symbol": "SYNUSDT",
                "lane": "FAST",
                "matrix_cell": "FAST_MOMENTUM",
                "strategy_id": "MOMENTUM",
            },
        },
    }
    base.update(overrides)
    return base


def pair(state="ENTRY_WINDOW_OPEN", **overrides):
    base = {
        "model": MOD.TIMING_MODEL,
        "execution_effect": "NONE",
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "identity": {
            "signal_id": "MSP-SO-1",
            "detection_id": "DET-1",
            "symbol": "SYNUSDT",
            "matrix_cell": "FAST_MOMENTUM",
        },
        "lane": "FAST",
        "provenance_sha256": "prov-1",
        "alternative": {
            "state": state,
            "candidate_entry_at": "2026-09-15T12:54:59Z" if state == "ENTRY_WINDOW_OPEN" else None,
            "candidate_entry_price": 0.08099 if state == "ENTRY_WINDOW_OPEN" else None,
            "candidate_entry_source": "STRUCTURE_PROVENANCE_5M" if state == "ENTRY_WINDOW_OPEN" else None,
        },
        "shadow_sha256": "shadow-1",
    }
    base.update(overrides)
    return base


class TimingRefreshTests(unittest.TestCase):
    def run_case(self, r, s, built):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            sigroot = tmp / "union"
            (sigroot / "signals").mkdir(parents=True)
            (sigroot / "signals" / f"{s['signal_id']}.json").write_text(json.dumps(s))
            out = tmp / "refresh"
            result = MOD.run_refresh(
                safe_p3(r), signal_root=sigroot, output_root=out,
                build_one=lambda _: built, observed_at="2026-09-16T00:00:00Z"
            )
            pair_path = out / "pairs" / f"{s['signal_id']}.json"
            pair_payload = json.loads(pair_path.read_text()) if pair_path.is_file() else None
            return result, pair_payload

    def test_exact_fast_native_route_opens_and_writes_dedicated_pair(self):
        result, pair_payload = self.run_case(route(), signal(), pair())
        self.assertEqual(result["integrity"], "PASS")
        self.assertEqual(result["timing_refresh_open_count"], 1)
        self.assertIsNotNone(pair_payload)
        self.assertFalse(result["existing_timing_cohort_mutation"])
        self.assertFalse(result["ready_mutation"])
        self.assertFalse(result["live_order_change"])

    def test_missing_timing_evidence_writes_wait_not_ready(self):
        result, pair_payload = self.run_case(route(), signal(), pair("EVIDENCE_MISSING"))
        self.assertEqual(result["integrity"], "PASS")
        self.assertEqual(result["timing_refresh_wait_count"], 1)
        self.assertEqual(pair_payload["alternative"]["state"], "EVIDENCE_MISSING")
        self.assertFalse(result["ready_mutation"])

    def test_non_p4_route_is_ignored(self):
        r = route(p4_shadow_eligible=False, state="WAIT_NATIVE_PROVENANCE", p2_promotable=False)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            result = MOD.run_refresh(
                safe_p3(r), signal_root=tmp/"union", output_root=tmp/"refresh",
                build_one=lambda _: pair(), observed_at="2026-09-16T00:00:00Z"
            )
            self.assertEqual(result["integrity"], "PASS")
            self.assertEqual(result["routes"][0]["state"], "UPSTREAM_BLOCKED")
            self.assertFalse((tmp/"refresh"/"pairs").exists())

    def test_exact_identity_mismatch_fails_closed(self):
        bad = signal(symbol="OTHERUSDT")
        result, pair_payload = self.run_case(route(), bad, pair())
        self.assertEqual(result["integrity"], "FAIL")
        self.assertEqual(result["routes"][0]["state"], "TIMING_REFRESH_REJECTED_SIGNAL_IDENTITY")
        self.assertIn("SIGNAL_IDENTITY_SYMBOL_MISMATCH", result["routes"][0]["errors"])
        self.assertIsNone(pair_payload)

    def test_provenance_mismatch_fails_closed(self):
        bad = signal()
        bad["structure_provenance"]["provenance_sha256"] = "other"
        result, pair_payload = self.run_case(route(), bad, pair())
        self.assertEqual(result["integrity"], "FAIL")
        self.assertIn("SIGNAL_PROVENANCE_SHA256_MISMATCH", result["routes"][0]["errors"])
        self.assertIsNone(pair_payload)

    def test_pair_identity_mismatch_fails_closed(self):
        bad_pair = pair()
        bad_pair["identity"] = dict(bad_pair["identity"], detection_id="DET-X")
        result, pair_payload = self.run_case(route(), signal(), bad_pair)
        self.assertEqual(result["integrity"], "FAIL")
        self.assertIn("TIMING_DETECTION_IDENTITY_MISMATCH", result["routes"][0]["errors"])
        self.assertIsNone(pair_payload)

    def test_p3_unsafe_envelope_fails_without_builder(self):
        payload = safe_p3(route())
        payload["ready_allowed"] = True
        called = {"v": False}
        def builder(_):
            called["v"] = True
            return pair()
        with tempfile.TemporaryDirectory() as tmp:
            result = MOD.run_refresh(
                payload, signal_root=Path(tmp)/"union", output_root=Path(tmp)/"refresh",
                build_one=builder, observed_at="2026-09-16T00:00:00Z"
            )
        self.assertEqual(result["integrity"], "FAIL")
        self.assertIn("P3_READY_ALLOWED_UNSAFE", result["integrity_errors"])
        self.assertFalse(called["v"])

    def test_existing_attempt_is_reused_but_latest_pair_refreshes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            sigroot = tmp/"union"
            (sigroot/"signals").mkdir(parents=True)
            s = signal()
            (sigroot/"signals"/"MSP-SO-1.json").write_text(json.dumps(s))
            out = tmp/"refresh"
            first = MOD.run_refresh(safe_p3(route()), signal_root=sigroot, output_root=out, build_one=lambda _: pair(), observed_at="2026-09-16T00:00:00Z")
            second = MOD.run_refresh(safe_p3(route()), signal_root=sigroot, output_root=out, build_one=lambda _: pair(), observed_at="2026-09-16T00:01:00Z")
            self.assertTrue(first["routes"][0]["attempt_created"])
            self.assertFalse(second["routes"][0]["attempt_created"])
            self.assertEqual(second["integrity"], "PASS")


if __name__ == "__main__":
    unittest.main()
