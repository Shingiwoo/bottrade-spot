"""One pinned Stage builder-only v1.1 candidate, no immutable release cutover."""
from __future__ import annotations

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_l2_watch_v11_single_delta_gate_v1.py"
SPEC = spec_from_file_location("single_delta_gate_tests", SOURCE)
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)

LEGACY = (Path(__file__).resolve().parent / "fixtures" /
          "spot_v4_l2_native_watch_v10_pinned_baseline.py")
LEGACY_SHA256 = "cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20"


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class OneDeltaGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.release_root = self.root / "releases"
        self.release_root.mkdir()
        self.release = self.release_root / ("a" * 40)
        app = self.release / "app"
        (self.release / "venv").mkdir(parents=True)
        self.pin_names = sorted(GATE.EXPECTED_FIVE)
        self.pins = {}
        for name in self.pin_names:
            p = app / name
            p.parent.mkdir(parents=True, exist_ok=True)
            if name == GATE.ACTIVE_STAGE_REL:
                p.write_text('SCHEMA_VERSION = "1.0.0"\n'
                             'def retain(x):\n    return x\n'
                             'def build_native_pattern_lane_watch_source_v1(x):\n'
                             '    return {"legacy": x}\n')
            else:
                p.write_text("ORIGINAL_BS_UNMODIFIED = True\n")
            self.pins[name] = sha(p)
        self.git = self.root / "git"
        for name in self.pin_names:
            p = self.git / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((app / name).read_bytes())
        new_stage = self.git / GATE.ACTIVE_STAGE_REL
        new_stage.write_text('SCHEMA_VERSION = "1.1.0"\n'
                             'def retain(x):\n    return x\n'
                             'def _verified_source_geometry_reason(x):\n'
                             '    return None\n'
                             'def build_native_pattern_lane_watch_source_v1(x):\n'
                             '    return {"new": x}\n')
        self.web = self.git / GATE.WEB_SOURCE_REL
        self.web.parent.mkdir(parents=True, exist_ok=True)
        self.web.write_text('BOTH_NATIVE_WATCH_SCHEMAS = ("1.0.0", "1.1.0")\n')
        self.bridge = self.root / "native_watch_active_bs_bridge_v1.py"
        self.bridge.write_text('RELEASE_SHA = "' + "a" * 40 + '"\n' +
                               "PINS = " + repr(self.pins) + "\n")
        self.bridge_sha = sha(self.bridge)
        self.stage_sha = sha(new_stage)
        self.web_sha = sha(self.web)

    def audit(self, **kwargs):
        args = {
            "bridge_path": self.bridge,
            "active_release_root": self.release_root,
            "git_source_root": self.git,
            "expected_bridge_sha": self.bridge_sha,
            "expected_stage_v11_sha": self.stage_sha,
            "expected_web_dual_sha": self.web_sha,
        }
        args.update(kwargs)
        return GATE.check(**args)

    def test_exact_one_stage_file_review_only(self):
        old_pins = {n: sha(self.release / "app" / n) for n in self.pin_names}
        result = self.audit()
        self.assertEqual(result["status"], "PASS_ONE_PINNED_STAGE_BUILDER_DELTA_REVIEW_ONLY")
        self.assertEqual(result["changed_pinned_files"], [GATE.ACTIVE_STAGE_REL])
        self.assertEqual(len(result["original_pins"]), 5)
        self.assertFalse(result["deployment_authorized"])
        self.assertFalse(result["s8_release_approved"])
        self.assertFalse(result["writer_executed"])
        self.assertEqual(result["market_requests"], 0)
        self.assertEqual(result["order_created"], False)
        self.assertEqual(old_pins, {n: sha(self.release / "app" / n)
                                    for n in self.pin_names})

    def test_any_second_modified_source_fails_closed(self):
        p = self.git / "scripts/spot_v4_unified_opportunity_v1.py"
        p.write_text("FORGED_SECOND_CHANGE = True\n")
        self.assertEqual(self.audit()["status"], "HOLD_MORE_THAN_ONE_PINNED_SOURCE_CHANGED")

    def test_tampered_original_release_or_bridge_sha_fails_closed(self):
        p = self.release / "app/scripts/spot_v4_unified_opportunity_v1.py"
        p.write_text("SOURCE_TAMPERED = True\n")
        self.assertEqual(self.audit()["status"], "HOLD_SINGLE_DELTA_SOURCE_NOT_ATTESTED")
        p.write_text("ORIGINAL_BS_UNMODIFIED = True\n")
        self.assertEqual(self.audit(expected_bridge_sha="0" * 64)["status"],
                         "HOLD_ACTIVE_BRIDGE_SOURCE_HASH_MISMATCH")

    def test_bad_future_stage_schema_and_web_sha_fail(self):
        p = self.git / GATE.ACTIVE_STAGE_REL
        p.write_text(p.read_text().replace('"1.1.0"', '"1.0.0"'))
        self.stage_sha = sha(p)
        self.assertEqual(self.audit()["status"], "HOLD_CANDIDATE_GIT_STAGE_OR_WEB_SOURCE_MISMATCH")
        p.write_text(p.read_text().replace('"1.0.0"', '"1.1.0"'))
        self.stage_sha = sha(p)
        self.web.write_text("WEB_ONLY_LEGACY = True\n")
        self.assertEqual(self.audit()["status"], "HOLD_CANDIDATE_GIT_STAGE_OR_WEB_SOURCE_MISMATCH")

    def test_unexpected_existing_function_mutation_rejected(self):
        p = self.git / GATE.ACTIVE_STAGE_REL
        p.write_text(p.read_text().replace(
            "def retain(x):\n    return x",
            "def retain(x):\n    return -x"
        ))
        self.stage_sha = sha(p)
        self.assertEqual(self.audit()["status"], "HOLD_UNEXPECTED_NATIVE_BUILDER_FUNCTION_DELTA")

    def test_new_extra_function_or_missing_existing_function_rejected(self):
        p = self.git / GATE.ACTIVE_STAGE_REL
        p.write_text(p.read_text() + "\ndef make_order(x):\n    return x\n")
        self.stage_sha = sha(p)
        self.assertEqual(self.audit()["status"], "HOLD_UNEXPECTED_NATIVE_BUILDER_FUNCTION_DELTA")

    def test_cli_output_private_fail_closed_and_no_overwrite(self):
        p = self.git / "scripts/spot_v4_unified_opportunity_v1.py"
        p.write_text("FORGED_SECOND_CHANGE = True\n")
        target = self.root / "receipt.json"
        args = [
            sys.executable, "-B", str(SOURCE),
            "--bridge-path", str(self.bridge),
            "--active-release-root", str(self.release_root),
            "--git-source-root", str(self.git),
            "--expected-bridge-sha", self.bridge_sha,
            "--expected-stage-v11-sha", self.stage_sha,
            "--expected-web-dual-sha", self.web_sha,
            "--output", str(target),
        ]
        env = {"PYTHONPATH": str(SOURCE.parent), "PATH": "/usr/bin:/bin"}
        import os
        env["HOME"] = str(self.root)
        first = subprocess.run(args, capture_output=True, text=True, timeout=9, env=env)
        self.assertEqual(first.returncode, 2, first.stderr)
        self.assertEqual(json.loads(target.read_text())["status"],
                         "HOLD_MORE_THAN_ONE_PINNED_SOURCE_CHANGED")
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        second = subprocess.run(args, capture_output=True, text=True, timeout=9, env=env)
        self.assertNotEqual(second.returncode, 0)


def _import(path: Path, name: str):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OriginalWatchParityTests(unittest.TestCase):
    """Original pinned v1.0 vs new v1.1 signed WATCH synthetic fixtures only."""
    @classmethod
    def setUpClass(cls):
        assert sha(LEGACY) == LEGACY_SHA256
        # No original writer subprocess or market-fetch call: pure builder only.
        cls.old = _import(LEGACY, "pure_original_immutable_v10_watch")
        cls.new = _import(
            Path(__file__).resolve().parents[1] /
            "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py",
            "pure_merged_git_v11_watch"
        )
        fixtures = Path(__file__).resolve().with_name(
            "test_spot_v4_l2_native_source_geometry_reason_v1_1.py")
        cls.fixture_mod = _import(fixtures, "l2_original_synthetic_geometry_fixture")

    def assert_equivalent_non_diagnostic(self, inp):
        before = deepcopy(inp)
        original = self.old.build_native_pattern_lane_watch_source_v1(**inp)
        future = self.new.build_native_pattern_lane_watch_source_v1(**inp)
        self.assertEqual(before, inp)
        self.assertEqual(original["schema_version"], "1.0.0")
        self.assertEqual(future["schema_version"], "1.1.0")
        self.assertNotEqual(original["receipt_id"], future["receipt_id"])
        original.pop("receipt_id")
        future.pop("receipt_id")
        original.pop("schema_version")
        future.pop("schema_version")
        for frame in future.get("pattern_timeframes", {}).values():
            for row in frame.get("patterns", {}).values():
                self.assertIn("status_reason", row)
                row.pop("status_reason")
        self.assertEqual(original, future)

    def test_valid_htf_same_original_status_lanes_and_geometry(self):
        inp = self.fixture_mod.sample()
        for tf in ("1h", "4h", "1d"):
            inp["native_htf"]["timeframes"][tf]["pattern_evidence"][
                "CUP_AND_HANDLE"]["status_reason"] = (
                    "NO_CONFIRMED_ROUNDED_CUP_HANDLE_GEOMETRY"
                )
        self.assert_equivalent_non_diagnostic(inp)

    def test_generation_ineligible_stays_denied(self):
        inp = self.fixture_mod.sample()
        inp["generation"]["generation_alive"] = False
        self.assert_equivalent_non_diagnostic(inp)

    def test_future_native_d1_excluded_by_both_versions(self):
        inp = self.fixture_mod.sample()
        inp["native_htf"]["timeframes"]["1d"]["closed_bar_cutoff"] = (
            "2026-10-14T00:00:00Z"
        )
        self.assert_equivalent_non_diagnostic(inp)


class LegacyFutureLedgerCoexistenceTests(unittest.TestCase):
    def test_signed_v10_then_v11_sequential_append_in_private_ledger(self):
        # Test ONLY under TemporaryDirectory. Never invoke original Stage,
        # live research root, or production ledger mutation.
        from screener_v33.spot_v4.native_watch_ledger_rotation_v1 import (
            append_native_receipt, load_receipt_ids,
        )
        fixture = _import(
            Path(__file__).resolve().with_name(
                "test_spot_v4_l2_native_source_geometry_reason_v1_1.py"),
            "one_delta_coexistence_fixture"
        )
        old = _import(LEGACY, "one_delta_old_builder")
        new = _import(
            Path(__file__).resolve().parents[1] /
            "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py",
            "one_delta_new_builder"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = fixture.sample()
            packet_old = old.build_native_pattern_lane_watch_source_v1(**inputs)
            packet_new = new.build_native_pattern_lane_watch_source_v1(**inputs)
            self.assertNotEqual(packet_old["receipt_id"], packet_new["receipt_id"])
            self.assertTrue(append_native_receipt(root, packet_old))
            self.assertTrue(append_native_receipt(root, packet_new))
            self.assertFalse(append_native_receipt(root, packet_new))
            seen, meta = load_receipt_ids(root)
            self.assertEqual(seen, {packet_old["receipt_id"], packet_new["receipt_id"]})
            self.assertEqual(meta["active_count"], 2)
            self.assertEqual(meta["archive_count"], 0)
            self.assertEqual((root / "native_pattern_lane_watch_receipts.jsonl").stat().st_mode & 0o777, 0o600)
            self.assertEqual([json.loads(line)["schema_version"] for line in (
                root / "native_pattern_lane_watch_receipts.jsonl").read_text().splitlines()],
                ["1.0.0","1.1.0"])


if __name__ == "__main__":
    unittest.main()
