from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mod = _load("strategy_owner_native_provenance_v1", ROOT / "research" / "spot_v4_strategy_owner_native_provenance_v1.py")
p3 = _load("causal_provenance_gate_v1", ROOT / "research" / "spot_v4_causal_provenance_gate_v1.py")


def event(at: str, kind: str, direction: str = "BULLISH", close: float = 101.0) -> dict:
    return {
        "event_at": at,
        "kind": kind,
        "direction": direction,
        "close": close,
        "level": close - 0.5 if direction == "BULLISH" else close + 0.5,
        "break_pct": 0.5,
        "pivot_confirmed_at": at,
    }


def route(detection_at: str = "2026-09-12T03:00:00Z") -> dict:
    return {
        "symbol": "TESTUSDT",
        "detection_id": "DET-test123",
        "detection_at": detection_at,
        "primary_cell": "MEDIUM_TREND_FOLLOWING",
        "primary_lane": "MEDIUM",
        "primary_strategy": "TREND_FOLLOWING",
        "promotable": True,
        "ready_allowed": False,
        "execution_effect": "NONE",
    }


def registration() -> dict:
    r = route()
    return {
        "detection_id": r["detection_id"],
        "symbol": r["symbol"],
        "primary_cell": r["primary_cell"],
        "primary_lane": r["primary_lane"],
        "primary_strategy": r["primary_strategy"],
        "registered_at": "2026-09-12T03:05:00Z",
        "source_p2_observed_at": "2026-09-12T03:04:59Z",
        "source_p2_route_sha256": "abc",
    }


class StrategyOwnerNativeProvenanceTests(unittest.TestCase):
    def test_forward_sequence_rejects_pre_registration_events(self):
        rows = [
            event("2026-09-12T03:00:00Z", "CHOCH"),
            event("2026-09-12T03:04:59Z", "BOS"),
        ]
        choch, bos = mod.forward_15m_sequence(rows, "2026-09-12T03:05:00Z")
        self.assertIsNone(choch)
        self.assertIsNone(bos)

    def test_forward_sequence_accepts_post_registration_choch_then_bos(self):
        rows = [
            event("2026-09-12T03:15:00Z", "CHOCH"),
            event("2026-09-12T03:30:00Z", "BOS"),
        ]
        choch, bos = mod.forward_15m_sequence(rows, "2026-09-12T03:05:00Z")
        self.assertEqual(choch["kind"], "CHOCH")
        self.assertEqual(bos["kind"], "BOS")

    def test_bearish_event_retires_prior_bullish_sequence(self):
        rows = [
            event("2026-09-12T03:15:00Z", "CHOCH"),
            event("2026-09-12T03:30:00Z", "BOS"),
            event("2026-09-12T03:45:00Z", "CHOCH", direction="BEARISH"),
        ]
        choch, bos = mod.forward_15m_sequence(rows, "2026-09-12T03:05:00Z")
        self.assertIsNone(choch)
        self.assertIsNone(bos)

    def test_5m_refinement_must_be_at_or_after_15m_bos(self):
        rows = [
            event("2026-09-12T03:29:59Z", "CHOCH"),
            event("2026-09-12T03:35:00Z", "BOS", close=102.0),
        ]
        selected = mod.first_5m_refinement(rows, registered_at="2026-09-12T03:05:00Z", bos_at="2026-09-12T03:30:00Z")
        self.assertEqual(selected["event_at"], "2026-09-12T03:35:00Z")

    def test_build_signal_waits_for_15m_structure(self):
        state, signal = mod.build_signal_from_events(
            route(), registration(),
            structure_5m={"events": []},
            structure_15m={"events": []},
            observed_at="2026-09-12T04:00:00Z",
        )
        self.assertEqual(state, "WAIT_15M_CHOCH")
        self.assertIsNone(signal)

    def test_complete_signal_passes_p3_contract(self):
        state, signal = mod.build_signal_from_events(
            route(), registration(),
            structure_5m={"events": [event("2026-09-12T03:35:00Z", "CHOCH", close=102.0)]},
            structure_15m={"events": [event("2026-09-12T03:15:00Z", "CHOCH"), event("2026-09-12T03:30:00Z", "BOS", close=101.5)]},
            observed_at="2026-09-12T03:36:00Z",
        )
        self.assertEqual(state, "NATIVE_PROVENANCE_FROZEN")
        self.assertIsNotNone(signal)
        provenance = signal["structure_provenance"]
        verdict = p3.validate_provenance(
            provenance,
            expected_symbol="TESTUSDT",
            expected_detection_id="DET-test123",
            gate_at="2026-09-12T03:37:00Z",
        )
        self.assertEqual(verdict["state"], "PROVENANCE_GATE_PASS_SHADOW")
        self.assertTrue(verdict["p4_shadow_eligible"])
        self.assertEqual(provenance["first_choch_tf"], "15m")
        self.assertEqual(provenance["first_bos_tf"], "15m")
        self.assertEqual(provenance["entry_trigger_tf"], "5m")

    def test_equal_timestamp_5m_and_15m_bos_prefers_setup_structure_owner(self):
        same = "2026-09-12T03:30:00Z"
        state, signal = mod.build_signal_from_events(
            route(), registration(),
            structure_5m={"events": [event(same, "BOS", close=101.5)]},
            structure_15m={"events": [event("2026-09-12T03:15:00Z", "CHOCH"), event(same, "BOS", close=101.5)]},
            observed_at="2026-09-12T03:31:00Z",
        )
        self.assertEqual(state, "NATIVE_PROVENANCE_FROZEN")
        self.assertIsNotNone(signal)
        provenance = signal["structure_provenance"]
        self.assertEqual(provenance["first_bos_tf"], "15m")
        self.assertEqual(provenance["first_bos_at"], same)
        self.assertEqual(provenance["entry_trigger_tf"], "5m")
        self.assertEqual(provenance["entry_trigger_at"], same)
        self.assertEqual(provenance["first_event_tie_preferred_channel"], "setup_structure")

    def test_signal_is_research_only_and_contains_no_outcome_fields(self):
        _, signal = mod.build_signal_from_events(
            route(), registration(),
            structure_5m={"events": [event("2026-09-12T03:35:00Z", "BOS", close=102.0)]},
            structure_15m={"events": [event("2026-09-12T03:15:00Z", "CHOCH"), event("2026-09-12T03:30:00Z", "BOS", close=101.5)]},
            observed_at="2026-09-12T03:36:00Z",
        )
        self.assertEqual(signal["signal_plane"], "RESEARCH")
        self.assertEqual(signal["execution_mode_eligibility"], ["SIMULATE"])
        self.assertFalse(signal["canonical_execution_eligible"])
        self.assertFalse(signal["ready_allowed"])
        self.assertFalse(signal["live_order_change"])
        for key in p3.FORBIDDEN_OUTCOME_FIELDS:
            self.assertNotIn(key, signal)
            self.assertNotIn(key, signal["structure_provenance"])

    def test_registration_skips_pre_forward_detection(self):
        arb = {
            "model": mod.ARBITRATOR_MODEL,
            "routes": [route("2026-09-12T02:59:59Z")],
            "observed_at": "2026-09-12T03:10:00Z",
        }
        with tempfile.TemporaryDirectory() as td:
            stats = mod.register_current_routes(
                arb,
                root=Path(td),
                observed_at=datetime(2026, 9, 12, 3, 10, tzinfo=UTC),
                forward_not_before=datetime(2026, 9, 12, 3, 0, tzinfo=UTC),
            )
            self.assertEqual(stats["skipped_pre_forward"], 1)
            self.assertFalse((Path(td) / "registrations").exists())

    def test_registration_freezes_first_observation_time(self):
        arb = {
            "model": mod.ARBITRATOR_MODEL,
            "routes": [route("2026-09-12T03:00:01Z")],
            "observed_at": "2026-09-12T03:10:00Z",
        }
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            now = datetime(2026, 9, 12, 3, 10, tzinfo=UTC)
            stats = mod.register_current_routes(arb, root=root, observed_at=now, forward_not_before=datetime(2026, 9, 12, 3, 0, tzinfo=UTC))
            self.assertEqual(stats["registered"], 1)
            frozen = json.loads((root / "registrations" / "DET-test123.json").read_text())
            self.assertEqual(frozen["registered_at"], "2026-09-12T03:10:00Z")
            self.assertFalse(frozen["historical_backfill"])

    def test_union_uses_symlinks_and_does_not_mutate_sources(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            a = base / "a"
            b = base / "b"
            a.mkdir(); b.mkdir()
            source = a / "MSP-a.json"
            source.write_text('{"x":1}\n')
            before = source.read_bytes()
            result = mod.refresh_union(union_root=base / "union", source_dirs=[a, b])
            link = base / "union" / "signals" / "MSP-a.json"
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), source.resolve())
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(result["signal_count"], 1)
            self.assertFalse(result["source_files_mutated"])

    def test_union_fails_closed_on_filename_collision(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            a = base / "a"; b = base / "b"
            a.mkdir(); b.mkdir()
            (a / "MSP-x.json").write_text('{"a":1}\n')
            (b / "MSP-x.json").write_text('{"b":2}\n')
            with self.assertRaisesRegex(RuntimeError, "UNION_FILENAME_COLLISION"):
                mod.refresh_union(union_root=base / "union", source_dirs=[a, b])


if __name__ == "__main__":
    unittest.main()
