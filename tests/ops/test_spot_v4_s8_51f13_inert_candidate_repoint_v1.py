"""Focused S8 exact 51f13 inert BS/PAPER pointer unit tests; no systemd mutation."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_s8_51f13_inert_candidate_repoint_v1.py"
spec = importlib.util.spec_from_file_location("s8_pointer", SOURCE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class S8CandidateReleasePointerTests(unittest.TestCase):
    def test_render_bs_uses_only_new_release(self):
        output = m.render("bs").decode()
        self.assertIn("WorkingDirectory=" + str(m.NEW_ROOT / "app"), output)
        self.assertIn("SPOT_V4_S8_EXACT_MERGED_SHA=" + m.NEW, output)
        self.assertIn("SPOT_V4_S8_TRUSTED_PYTHON=" + str(m.NEW_ROOT / "venv/bin/python"), output)
        self.assertIn("--app-root /var/lib/bottrade-spot-s8/bs", output)
        self.assertNotIn(m.OLD, output)
        self.assertEqual(output.count("ExecStart="), 2)

    def test_render_paper_preserves_candidate_feed_and_no_telegram(self):
        output = m.render("paper").decode()
        self.assertIn("--ready-feed /var/lib/bottrade-spot-s8/bs/research/", output)
        self.assertIn("--state-root /var/lib/bottrade-spot-s8/paper", output)
        self.assertIn("--telegram-mode disabled", output)
        self.assertNotIn("--telegram-mode live", output)
        self.assertNotIn(m.OLD, output)
        self.assertEqual(output.count("ExecStart="), 2)

    def test_exact_release_blobs_are_sha256_pinned(self):
        self.assertEqual(m.NEW, "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46")
        self.assertEqual(m.RELEASE_HASHES["app/scripts/spot_v4_bs_pure_discovery_refresh_v1.py"],
                         "82774d295083ff641d833e7bd104074ba284bd3b787bf1b9c1a73c666f1114d5")
        self.assertTrue(all(len(x) == 64 for x in m.RELEASE_HASHES.values()))

    def test_separate_rollback_does_not_remove_10_20_dropins(self):
        self.assertEqual(m.FILENAME, "30-s8-51f13-release-pointer.conf")
        self.assertEqual(len(m.OLD_DROP_HASHES["bs"]), 1)
        self.assertEqual(len(m.OLD_DROP_HASHES["paper"]), 2)
        self.assertTrue(all(m.FILENAME not in row for row in m.OLD_DROP_HASHES.values()))

    def test_root_gate_denies_side_effects(self):
        with patch.object(m.os, "geteuid", return_value=994), patch.object(m, "check_unit_inert") as check:
            self.assertEqual(m.main(), 4)
            check.assert_not_called()

    def test_invalid_role_denied(self):
        with self.assertRaisesRegex(ValueError, "unrecognized_role"):
            m.render("notifier")

    def test_existing_cutover_marker_refused(self):
        with patch.object(m.os, "geteuid", return_value=0), patch.object(m.Path, "exists", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "paper_cutover_guard_exists"):
                m.preflight()

    def test_inert_transaction_contains_no_services_start_enable(self):
        text = SOURCE.read_text(encoding="utf-8")
        self.assertNotIn('"systemctl", "start"', text)
        self.assertNotIn('"systemctl", "enable"', text)
        self.assertNotIn("telegram.sendMessage", text)
        self.assertNotIn("requests.post", text)
        self.assertNotIn("activation.json", text)
        self.assertIn("daemon-reload", text)
        self.assertIn("path.unlink(missing_ok=True)", text)

    def test_effective_unit_attestation_accepts_safe_new_bs_config(self):
        role = "bs"
        values = {
            "ExecStart": "argv[]=" + m.expected_argv(role),
            "WorkingDirectory": str(m.NEW_ROOT / "app"),
            "Environment": " ".join((
                "PYTHONPATH=" + str(m.NEW_ROOT / "app"),
                "SPOT_V4_S8_TRUSTED_CODE_ROOT=" + str(m.NEW_ROOT / "app"),
                "SPOT_V4_S8_EXACT_MERGED_SHA=" + m.NEW,
                "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT=" + str(m.STATE / role),
                "SPOT_V4_S8_TRUSTED_PYTHON=" + str(m.NEW_ROOT / "venv/bin/python"),
            )),
            "PrivateNetwork": "yes",
            "RestrictAddressFamilies": "AF_UNIX",
            "NoNewPrivileges": "yes",
        }
        with patch.object(m, "show", return_value=values), \\
             patch.object(m, "check_unit_inert") as check:
            m.attest_effective(role)
            check.assert_called_once_with(m.UNITS[role][0], timer=False)

    def test_effective_unit_attestation_rejects_old_and_missing_exact_env(self):
        role = "paper"
        env = " ".join((
            "PYTHONPATH=" + str(m.NEW_ROOT / "app"),
            "SPOT_V4_S8_TRUSTED_CODE_ROOT=" + str(m.NEW_ROOT / "app"),
            "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT=" + str(m.STATE / role),
            "SPOT_V4_S8_TRUSTED_PYTHON=" + str(m.NEW_ROOT / "venv/bin/python"),
        ))
        data = {
            "ExecStart": m.expected_argv(role),
            "WorkingDirectory": str(m.NEW_ROOT / "app"),
            "Environment": env,
            "PrivateNetwork": "yes",
            "RestrictAddressFamilies": "AF_UNIX",
            "NoNewPrivileges": "yes",
        }
        with patch.object(m, "show", return_value=data):
            with self.assertRaisesRegex(RuntimeError, "effective_candidate_env_wrong"):
                m.attest_effective(role)
        data["ExecStart"] = data["ExecStart"] + " " + m.OLD
        with patch.object(m, "show", return_value=data):
            with self.assertRaisesRegex(RuntimeError, "effective_candidate_execstart_wrong"):
                m.attest_effective(role)

    def test_full_render_environment_is_nonsecret(self):
        for role in ("bs", "paper"):
            output = m.render(role).decode()
            self.assertNotIn("API_SECRET=", output)
            self.assertNotIn("BOT_TOKEN=", output)
            self.assertNotIn("PRIVATE_KEY=", output)
            self.assertNotIn("/home/coin_screener_v4_0_0_rc1_1", output)


if __name__ == "__main__":
    unittest.main()
