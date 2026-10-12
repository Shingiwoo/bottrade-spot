"""Isolated, no-root regression for non-secret SentinelX audit receipt helper."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock


HELPER = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_audit_receipt_store_v1.py"
spec = importlib.util.spec_from_file_location("spot_audit_receipt_store_v1", HELPER)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class AuditReceiptStoreTests(unittest.TestCase):
    def test_clean_summary_can_be_written_and_hashed(self):
        with tempfile.TemporaryDirectory() as temp:
            raw = b"AUDIT=PASS\nSOURCE_SHA=abc123\nCOUNT=75\n"
            path, digest = m._write_one(Path(temp), "unified-bs", raw)
            self.assertEqual(path.parent, Path(temp))
            self.assertEqual(path.read_bytes(), raw)
            self.assertEqual(len(digest), 64)
            self.assertEqual(oct(path.stat().st_mode & 0o777), "0o640")
            self.assertTrue(path.name.endswith("-unified-bs-" + path.name.split("-")[-1]))

    def test_secret_like_values_fail_closed(self):
        for payload in (
            b"Authorization: Bearer abcdefghijklmnop",
            b"api_key=abc123",
            b"password=hello",
            b"-----BEGIN RSA PRIVATE KEY-----\nABC",
            b"bot123456:AbCdEfGhIjKlMnOp",
        ):
            with self.subTest(payload=payload[:16]):
                with self.assertRaisesRegex(ValueError, "potential_secret"):
                    m._screen(payload)

    def test_bad_name_and_oversized_bytes_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            for label in ("", "../escape", "Upper", "space name", "a"*49):
                with self.subTest(label=label), self.assertRaisesRegex(ValueError, "invalid_receipt_label"):
                    m._write_one(Path(temp), label, b"ok\n")
            with self.assertRaisesRegex(ValueError, "receipt_too_large"):
                m._screen(b"a" * (m.MAX_BYTES + 1))

    def test_exclusive_file_collision_does_not_remove_prior_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.object(m, "datetime") as fake_datetime, mock.patch.object(
                m.secrets, "token_hex", return_value="12345678"
            ):
                fake_datetime.now.return_value.strftime.return_value = "20261012T190700Z"
                existing, _ = m._write_one(Path(temp), "audit", b"first\n")
                with self.assertRaises(FileExistsError):
                    m._write_one(Path(temp), "audit", b"second\n")
                self.assertEqual(existing.read_bytes(), b"first\n")

    def test_refuses_an_unprovisioned_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.object(m, "BASE", Path(temp)), mock.patch.object(
                m, "ROOT", Path(temp) / "root"
            ), mock.patch.object(m, "AGENT", Path(temp) / "agent"):
                with self.assertRaises((ValueError, FileNotFoundError)):
                    m._validate_tree()


if __name__ == "__main__":
    unittest.main()
