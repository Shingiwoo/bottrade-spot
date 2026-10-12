"""S8 exact-SHA candidate environment: scoped nonroot startup and fail-closed tests."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

SRC = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_s8_exact_release_opt_in_inert_v1.py"
spec = importlib.util.spec_from_file_location("s8_candidate_env", SRC)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class EnvTests(unittest.TestCase):
    def test_both_roles_are_exact_pinned_no_credentials(self):
        for role in ("bs", "paper"):
            x = m.override(role).decode()
            self.assertIn("SPOT_V4_S8_EXACT_MERGED_SHA=" + m.RELEASE_SHA, x)
            self.assertIn("SPOT_V4_S8_MUTABLE_RUNTIME_ROOT=" + str(m.ROOT / role), x)
            self.assertIn("SPOT_V4_S8_TRUSTED_PYTHON=" + str(m.PYTHON), x)
            self.assertNotIn("TOKEN=", x)
            self.assertNotIn("API_KEY=", x)
            self.assertNotIn("ExecStart", x)

    def test_wrong_role_fails(self):
        with self.assertRaises(ValueError):
            m.override("notifier")

    def test_root_gate(self):
        with patch.object(m.os, "geteuid", return_value=994), patch.object(m, "apply") as op:
            self.assertEqual(m.main(), 4)
            op.assert_not_called()

    def test_nonzero_inactive_stdout_accepted(self):
        with patch.object(m.subprocess, "run", return_value=SimpleNamespace(returncode=3, stdout="inactive\n")):
            self.assertEqual(m.systemctl("is-active", "spot-s8-unified-bs-paper.service"), "inactive")

    def test_nonzero_disabled_stdout_accepted(self):
        with patch.object(m.subprocess, "run", return_value=SimpleNamespace(returncode=1, stdout="disabled\n")):
            self.assertEqual(m.systemctl("is-enabled", "spot-s8-signal-dev-paper.service"), "disabled")

    def test_untrusted_unit_owner_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fixture.service"
            p.write_text("candidate")
            with self.assertRaises(RuntimeError):
                m.trusted_regular(p, m.digest(p))

    def test_stage_identity_contracts_static(self):
        self.assertEqual(len(m.IDENTITY_HASHES), 2)
        self.assertNotIn("activation.json", m.IDENTITY_HASHES)
        self.assertNotIn("route.json", m.IDENTITY_HASHES)
        self.assertTrue(all(len(x) == 64 for x in m.IDENTITY_HASHES.values()))


if __name__ == "__main__":
    unittest.main()
