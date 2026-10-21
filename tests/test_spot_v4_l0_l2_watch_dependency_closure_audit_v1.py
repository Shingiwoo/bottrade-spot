"""Hermetic L0/S8 original Stage WATCH imported-source closure fail-closed tests."""
from __future__ import annotations

from importlib.util import spec_from_file_location, module_from_spec
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_l0_l2_watch_dependency_closure_audit_v1.py"
SPEC = spec_from_file_location("l0_l2_watch_dependency_review", SCRIPT)
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class DependencyClosureReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.releases = self.root / "releases"
        self.releases.mkdir()
        self.release = self.releases / ("a" * 40)
        self.live = self.release / "app"
        (self.release / "venv").mkdir(parents=True)
        self.source = self.root / "candidate"
        self.source.mkdir()
        self.five = sorted([
            GATE.ENTRY,
            GATE.NATIVE,
            "screener_v33/spot_v4/unified_opportunity_v1.py",
            "screener_v33/spot_v4/native_watch_ledger_rotation_v1.py",
            "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
        ])
        originals = {
            GATE.ENTRY: (
                "from screener_v33.client import BinancePublicClient\n"
                "from screener_v33.spot_v4.native_pattern_lane_watch_source_v1 "
                "import build_native_pattern_lane_watch_source_v1\n"
            ),
            GATE.NATIVE: (
                "SCHEMA_VERSION = '1.0.0'\n"
                "def build_native_pattern_lane_watch_source_v1():\n    return None\n"
            ),
            "screener_v33/client.py": (
                "from screener_v33.spot_v4.causal_market_context_v1 import market_features\n"
            ),
            "screener_v33/spot_v4/causal_market_context_v1.py": (
                "def market_features():\n    return None\n"
            ),
        }
        for f in self.five:
            originals.setdefault(f, "ORIGINAL_STATIC_SOURCE = True\n")
        for f, src in originals.items():
            for root in (self.live, self.source):
                p = root / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(src)
        candidate = self.source / GATE.NATIVE
        candidate.write_text(
            "SCHEMA_VERSION = '1.1.0'\n"
            "def build_native_pattern_lane_watch_source_v1():\n    return None\n"
        )
        self.bridge = self.root / "native_watch_active_bs_bridge_v1.py"
        self.bridge.write_text(
            "RELEASE_SHA = '" + "a" * 40 + "'\n" +
            "PINS = " + repr({f: sha(self.live / f) for f in self.five}) + "\n"
        )
        self.bridge_sha = sha(self.bridge)
        self.stage_sha = sha(candidate)

    def check(self, **kwargs):
        args = dict(
            bridge=self.bridge,
            releases=self.releases,
            source=self.source,
            expected_bridge_sha=self.bridge_sha,
            expected_stage_sha=self.stage_sha,
        )
        args.update(kwargs)
        return GATE.check(**args)

    def test_exact_watched_file_only_can_pass_static_review_but_not_release(self):
        result = self.check()
        self.assertEqual(result["result"], "PASS_STATIC_CLOSURE_SOURCE_REVIEW_ONLY")
        self.assertEqual([x["path"] for x in result["changed_python_modules"]],
                         [GATE.NATIVE])
        self.assertEqual(result["unexpected_transitive_drift"], [])
        self.assertEqual(result["added_python_modules"], [])
        self.assertFalse(result["approved_deployment"])
        self.assertFalse(result["release_staged"])
        self.assertEqual(result["trading_effect"], "NONE")

    def test_transitive_client_change_is_detected_even_not_in_bridge_pins(self):
        path = self.source / "screener_v33/client.py"
        path.write_text(path.read_text() + "OTHER_CHANGE = True\n")
        result = self.check()
        self.assertEqual(result["result"], "HOLD_TRANSITIVE_DEPENDENCY_SOURCE_DRIFT")
        self.assertEqual(result["unexpected_transitive_drift"],
                         ["screener_v33/client.py"])
        self.assertEqual(result["bridge_status"], "PASS_ACTIVE_IMMUTABLE_STAGE_BRIDGE_PINS")

    def test_lazy_relative_import_adds_unreviewed_module_to_closure(self):
        client = self.source / "screener_v33/client.py"
        client.write_text(client.read_text() +
                          "def optional():\n"
                          "    from .spot_v4.telemetry_v1 import observe\n"
                          "    return observe()\n")
        telemetry = self.source / "screener_v33/spot_v4/telemetry_v1.py"
        telemetry.write_text("def observe():\n    return None\n")
        result = self.check()
        self.assertEqual(result["result"], "HOLD_TRANSITIVE_IMPORT_CLOSURE_SET_CHANGED")
        self.assertEqual(result["added_python_modules"],
                         ["screener_v33/spot_v4/telemetry_v1.py"])
        self.assertIn("screener_v33/client.py",
                      result["unexpected_transitive_drift"])

    def test_extra_sensitive_egress_module_detected_by_import(self):
        client = self.source / "screener_v33/client.py"
        live_client = self.live / "screener_v33/client.py"
        for p in (client, live_client):
            p.write_text(p.read_text() +
                         "from screener_v33.spot_v4.egress import fetch_public_json\n")
            egress = p.parent / "spot_v4/egress.py"
            egress.write_text("def fetch_public_json():\n    return 1\n")
        (self.source / "screener_v33/spot_v4/egress.py").write_text(
            "def fetch_public_json(x=None):\n    return x\n")
        result = self.check()
        self.assertEqual(result["result"], "HOLD_TRANSITIVE_DEPENDENCY_SOURCE_DRIFT")
        self.assertIn("screener_v33/spot_v4/egress.py",
                      result["unexpected_transitive_drift"])

    def test_missing_original_import_is_a_hold(self):
        (self.source / "screener_v33/client.py").write_text("REPLACEMENT = True\n")
        result = self.check()
        self.assertEqual(result["result"], "HOLD_TRANSITIVE_IMPORT_CLOSURE_SET_CHANGED")
        self.assertIn("screener_v33/spot_v4/causal_market_context_v1.py",
                      result["missing_python_modules"])

    def test_dynamic_import_needs_review_even_if_no_hash_changes_except_stage(self):
        # The original itself dynamically imports the same module; source
        # parity does not imply exhaustive static closure knowledge.
        for root in (self.live, self.source):
            client = root / "screener_v33/client.py"
            client.write_text(client.read_text() +
                              "def dynamic():\n"
                              "    return __import__('random')\n")
        result = self.check()
        self.assertEqual(result["result"], "HOLD_DYNAMIC_IMPORTS_REQUIRE_REVIEW")
        self.assertEqual(result["candidate_dynamic_import_modules"],
                         ["screener_v33/client.py"])

    def test_symlinked_new_dependency_cannot_be_trusted(self):
        path = self.source / "screener_v33/client.py"
        path.unlink()
        real = self.root / "external_untrusted.py"
        real.write_text("UNTRUSTED = True\n")
        path.symlink_to(real)
        result = self.check()
        self.assertEqual(result["result"], "HOLD_DEPENDENCY_SOURCE_INVALID")
        self.assertFalse(result["approved_deployment"])

    def test_wrong_active_bridge_hash_denies_even_same_source(self):
        result = self.check(expected_bridge_sha="0" * 64)
        self.assertEqual(result["result"], "HOLD_ACTIVE_BRIDGE_UNTRUSTED")

    def test_reviewed_commit_head_pin_fails_closed_on_missing_git(self):
        # Synthetic candidate directory deliberately is not a Git worktree.
        result = self.check(expected_head="a" * 40)
        self.assertEqual(result["result"],
                         "HOLD_REVIEWED_GIT_COMMIT_IDENTITY_MISMATCH")
        self.assertFalse(result["head_pin_verified"])

    def test_wrong_reviewed_stage_sha_denies_candidate(self):
        result = self.check(expected_stage_sha="0" * 64)
        self.assertEqual(result["result"], "HOLD_CANDIDATE_WATCH_SOURCE_SHA_DRIFT")


if __name__ == "__main__":
    unittest.main()
