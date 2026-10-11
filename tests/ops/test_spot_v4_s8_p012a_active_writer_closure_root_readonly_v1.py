"""Pure fixture tests; never access root crontabs, systemd or real /proc."""
import importlib.util
import io
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import sys

SCRIPT = (Path(__file__).resolve().parents[2] / "scripts" / "ops" /
          "spot_v4_s8_p012a_active_writer_closure_root_readonly_v1.py")
spec = importlib.util.spec_from_file_location("p012a_root_census", SCRIPT)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)


class RootCensusFixtureTests(TestCase):
    def test_deduplicate_source_candidate_roots(self):
        self.assertEqual(
            m.safe_source_domains('spot_v4_alpha_v1 / spot_v4_alpha_v1 / spot_v4_beta_v2'),
            ("spot_v4_alpha_v1", "spot_v4_beta_v2"),
        )

    def test_non_domain_strings_excluded(self):
        self.assertEqual(m.safe_source_domains("BTCUSDT query thing secret"), ())

    def test_timer_parse_ignores_other_service_families(self):
        text = ("Sunday spot-v4-unified-bs-v1.timer spot-v4-unified-bs-v1.service\n"
                "Sunday unrelated.timer unrelated.service\n"
                "Sunday spot-macro-w42-rollover-20261012.timer service")
        self.assertEqual(
            m.timer_names(text),
            ("spot-macro-w42-rollover-20261012.timer",
             "spot-v4-unified-bs-v1.timer"),
        )

    def test_cron_does_not_claim_indirection_closed(self):
        got = m.count_cron_lines(
            "# comment\n* * * * * /usr/local/sbin/some-wrapper\n"
            "0 3 * * * /home/coin_screener_v4_0_0_rc1_1/job\n",
            ("/home/coin_screener_v4_0_0_rc1_1",),
        )
        self.assertEqual(got["total_executable_entries"], 2)
        self.assertEqual(got["direct_sensitive_root_references"], 1)
        self.assertTrue(got["indirection_not_resolved"])

    def test_nonroot_blocks_without_reading(self):
        with patch.object(m.os, "geteuid", return_value=994):
            with patch.object(sys, "argv", ["script"]):
                with patch.object(m, "inspect_root", side_effect=AssertionError("wrong")):
                    with redirect_stdout(io.StringIO()) as sink:
                        rc = m.main()
        self.assertEqual(rc, 40)
        self.assertIn("BLOCKED_ROOT_REQUIRED", sink.getvalue())

    def test_unexpected_args_block_even_root(self):
        with patch.object(m.os, "geteuid", return_value=0):
            with patch.object(sys, "argv", ["script", "--snapshot"]):
                with patch.object(m, "inspect_root", side_effect=AssertionError("wrong")):
                    with redirect_stdout(io.StringIO()) as sink:
                        rc = m.main()
        self.assertEqual(rc, 42)
        self.assertIn("BLOCKED_UNEXPECTED_ARGS", sink.getvalue())

    def test_root_scan_never_returns_go(self):
        data = {"writer_graph_closed": False,
                "consistent_backup_verified": False,
                "isolated_restore_verified": False,
                "s8_paper_cutover_authorized": False}
        with patch.object(m.os, "geteuid", return_value=0):
            with patch.object(sys, "argv", ["script"]):
                with patch.object(m, "inspect_root", return_value=data):
                    with redirect_stdout(io.StringIO()) as sink:
                        rc = m.main()
        self.assertEqual(rc, 4)
        self.assertIn('"s8_paper_cutover_authorized": false', sink.getvalue().lower())

    def test_root_scan_error_redacts_sensitive_paths(self):
        with patch.object(m.os, "geteuid", return_value=0):
            with patch.object(sys, "argv", ["script"]):
                with patch.object(m, "inspect_root", side_effect=RuntimeError("private cron secret")):
                    with redirect_stdout(io.StringIO()) as sink:
                        rc = m.main()
        self.assertEqual(rc, 4)
        self.assertNotIn("secret", sink.getvalue())
        self.assertIn("RuntimeError", sink.getvalue())


if __name__ == "__main__":
    import unittest
    unittest.main()
