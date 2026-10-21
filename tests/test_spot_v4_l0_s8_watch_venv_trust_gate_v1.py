"""Hermetic negative controls for root-only WATCH virtualenv static audit."""
from __future__ import annotations

import base64
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

SOURCE = (
    Path(__file__).resolve().parents[1] /
    "scripts/ops/spot_v4_l0_s8_watch_venv_trust_gate_v1.py"
)
SPEC = spec_from_file_location("venv_watch_trust_gate", SOURCE)
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def hashed(payload):
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(payload).digest()).decode().rstrip("=")


class VenvStaticAuditTests(unittest.TestCase):
    def test_empty_wheel_file_with_correct_record_hash_is_valid(self):
        self.assertTrue(GATE._record_integrity(b"", hashed(b""), "0"))
        self.assertTrue(GATE._record_integrity(b"", "", "0"))

    def test_empty_wheel_file_with_bad_record_hash_fails(self):
        self.assertFalse(GATE._record_integrity(b"", hashed(b"x"), "0"))

    def test_record_hash_mismatch_and_wrong_size_fail(self):
        self.assertFalse(GATE._record_integrity(b"clean", hashed(b"tampered"), "5"))
        self.assertFalse(GATE._record_integrity(b"clean", hashed(b"clean"), "6"))

    def test_valid_base64_without_padding_is_not_truncated(self):
        # SHA256 hashes can legitimately end in zero bytes; do not strip them.
        seed = next(x for x in range(4096) if hashlib.sha256(str(x).encode()).digest()[-1] == 0)
        raw = str(seed).encode()
        self.assertTrue(GATE._record_integrity(raw, hashed(raw), str(len(raw))))

    def test_bad_checksum_algorithm_and_malformed_size_fail(self):
        self.assertFalse(GATE._record_integrity(b"abc", "md5=abcd", "3"))
        self.assertFalse(GATE._record_integrity(b"abc", hashed(b"abc"), "not-a-number"))
        self.assertFalse(GATE._record_integrity(b"abc", "no-delimiter", "3"))

    def test_current_venv_python_launcher_passes(self):
        venv = Path("/opt/bottrade-spot/releases/candidate/venv")
        self.assertTrue(GATE._launcher_is_current(
            b"#!/opt/bottrade-spot/releases/candidate/venv/bin/python\n", venv
        ))
        self.assertTrue(GATE._launcher_is_current(b"ELF", venv))

    def test_old_release_launcher_denied_even_when_python_exists(self):
        venv = Path("/opt/bottrade-spot/releases/candidate/venv")
        self.assertFalse(GATE._launcher_is_current(
            b"#!/opt/bottrade-spot/releases/old/venv/bin/python\n", venv
        ))
        self.assertFalse(GATE._launcher_is_current(
            b"#!/usr/bin/env python\n", venv
        ))

    def test_other_release_prefix_collision_denied(self):
        venv = Path("/opt/bottrade-spot/releases/release-a/venv")
        self.assertFalse(GATE._launcher_is_current(
            b"#!/opt/bottrade-spot/releases/release-a/venv-evil/bin/python\n", venv
        ))

    def test_normalize_requirement_names(self):
        self.assertEqual(GATE._norm("charset_normalizer"), "charset-normalizer")
        self.assertEqual(GATE._norm("Python.Dateutil"), "python-dateutil")
        self.assertRegex("requests==2.34.2", GATE.PKG_PIN)

    def test_bad_source_hash_pins_rejected_prior_to_fs_traversal(self):
        with self.assertRaisesRegex(ValueError, "REVIEWED_HASH_PINS_REQUIRED"):
            GATE.audit(Path("/path/that/is/not/a/release"), "bad", "0"*64)

    def test_readonly_gate_has_no_auto_deployment_or_exchange_execution(self):
        src = SOURCE.read_text()
        self.assertIn('"deployment_authorized": False', src)
        self.assertIn('"market_data_calls": 0', src)
        self.assertNotIn("subprocess.run(", src)
        self.assertNotIn("systemctl", src)


if __name__ == "__main__":
    unittest.main()
