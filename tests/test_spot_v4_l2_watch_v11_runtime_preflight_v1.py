"""No-network L0/S8 WAIT gate for v1.1 original Stage/Bottrade read model."""
import hashlib
from importlib.util import spec_from_file_location, module_from_spec
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

FILE = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_l2_watch_v11_runtime_preflight_v1.py"
SPEC = spec_from_file_location("watch_v11_preflight", FILE)
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def signed(version="1.0.0", **kwargs):
    base = {
        "model": "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
        "schema_version": version,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "evaluated_at": "2026-10-21T06:42:00Z",
    }
    base.update(kwargs)
    base["receipt_id"] = hashlib.sha256(json.dumps(
        base, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()
    return base


class WatchRuntimeGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.stage = root / "native_pattern_lane_watch_source_v1.py"
        self.stage.write_text('SCHEMA_VERSION = "1.1.0"\n')
        self.reader = root / "native_watch_read_model.py"
        self.reader.write_text('ACCEPTED = ("1.0.0", "1.1.0")\n')
        self.ledger = root / "native_pattern_lane_watch_receipts.jsonl"
        self.ledger.write_text(json.dumps(signed()) + "\n")
        self.stage_sha = sha(self.stage)
        self.reader_sha = sha(self.reader)
        self.root = root

    def eval(self):
        return GATE.evaluate(self.stage, self.reader, self.ledger,
                             self.stage_sha, self.reader_sha)

    def test_verified_both_pins_and_legacy_receipt_review_not_release(self):
        before = (sha(self.stage), sha(self.reader), sha(self.ledger))
        r = self.eval()
        self.assertEqual(r["result"], "SOURCE_RUNTIME_PINS_PASS_L0_S8_REVIEW_ONLY")
        self.assertEqual(r["existing_native_receipt"]["schema_version"], "1.0.0")
        self.assertFalse(r["deployment_authorized"])
        self.assertFalse(r["security_release_gate_satisfied"])
        self.assertFalse(r["bottrade_service_mutation"])
        self.assertFalse(r["ready_paper_be_live_mutation"])
        self.assertEqual(r["network_calls"], 0)
        self.assertEqual((sha(self.stage), sha(self.reader), sha(self.ledger)), before)

    def test_missing_runtime_stage_is_hold_even_with_valid_consumer(self):
        self.stage.unlink()
        r = self.eval()
        self.assertEqual(r["result"], "HOLD_DO_NOT_DEPLOY_WATCH_V11")
        self.assertEqual(r["stage_producer"]["status"], "WAIT_RUNTIME_SOURCE_UNRESOLVED")
        self.assertFalse(r["deployment_authorized"])

    def test_runtime_stage_schema_legacy_even_when_sha_matches_is_hold(self):
        self.stage.write_text('SCHEMA_VERSION = "1.0.0"\n')
        self.stage_sha = sha(self.stage)
        r = self.eval()
        self.assertEqual(r["result"], "HOLD_DO_NOT_DEPLOY_WATCH_V11")
        self.assertEqual(r["stage_producer"]["status"], "WAIT_STAGE_SCHEMA_NOT_V11")

    def test_web_source_hash_mismatch_fails_closed(self):
        self.reader.write_text('ACCEPTED = ("1.0.0",)\n')
        r = self.eval()
        self.assertEqual(r["result"], "HOLD_DO_NOT_DEPLOY_WATCH_V11")
        self.assertEqual(r["bottrade_native_reader"]["status"], "WAIT_RUNTIME_GIT_SHA_MISMATCH")

    def test_legacy_and_v11_signed_nonauthority_receipt_supported(self):
        for version in ("1.0.0", "1.1.0"):
            self.ledger.write_text(json.dumps(signed(version)) + "\n")
            r = self.eval()
            self.assertEqual(r["result"], "SOURCE_RUNTIME_PINS_PASS_L0_S8_REVIEW_ONLY")
            self.assertEqual(r["existing_native_receipt"]["schema_version"], version)

    def test_wrong_signature_or_ready_mutation_is_a_hold(self):
        row = signed()
        row["ready_mutation"] = True
        self.ledger.write_text(json.dumps(row) + "\n")
        self.assertEqual(self.eval()["existing_native_receipt"]["status"],
                         "WAIT_NATIVE_RECEIPT_HASH_INVALID")
        self.ledger.write_text(json.dumps(signed(ready_mutation=True)) + "\n")
        self.assertEqual(self.eval()["existing_native_receipt"]["status"],
                         "WAIT_NATIVE_RECEIPT_AUTHORITY_OR_VERSION_INVALID")
        self.assertEqual(self.eval()["result"], "HOLD_DO_NOT_DEPLOY_WATCH_V11")

    def test_partial_active_receipt_tail_fails_closed(self):
        self.ledger.write_bytes((json.dumps(signed()) + "\n{\"incomplete\":").encode())
        self.assertEqual(self.eval()["existing_native_receipt"]["status"],
                         "WAIT_NATIVE_RECEIPT_PARTIAL_TAIL")

    def test_invocation_creates_protected_report_and_nonzero_hold(self):
        out = self.root / "gate.json"
        self.stage.unlink()
        proc = subprocess.run([
            sys.executable, "-B", str(FILE),
            "--stage-source", str(self.stage),
            "--web-reader", str(self.reader),
            "--receipt-ledger", str(self.ledger),
            "--expected-stage-sha", self.stage_sha,
            "--expected-web-sha", self.reader_sha,
            "--output", str(out),
        ], capture_output=True, text=True, timeout=8)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(out.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(out.read_text())["result"], "HOLD_DO_NOT_DEPLOY_WATCH_V11")
        again = subprocess.run([
            sys.executable, "-B", str(FILE),
            "--stage-source", str(self.stage),
            "--web-reader", str(self.reader),
            "--receipt-ledger", str(self.ledger),
            "--expected-stage-sha", self.stage_sha,
            "--expected-web-sha", self.reader_sha,
            "--output", str(out),
        ], capture_output=True, text=True, timeout=8)
        self.assertNotEqual(again.returncode, 0)


if __name__ == "__main__":
    unittest.main()
