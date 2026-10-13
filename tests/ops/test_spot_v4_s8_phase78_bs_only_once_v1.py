"""New S8 Phase7/8 operator: no-root isolated, no systemd/exchange call."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py"


def load():
    spec = importlib.util.spec_from_file_location("s8_phase78_once", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestNewNaturalCycle(unittest.TestCase):
    def test_new_receipts_and_no_legacy_reuse(self):
        m = load()
        self.assertIn("phase78", str(m.REPORT).lower())
        self.assertIn("prior_c4ede", str(m.STAGE_ARCHIVE))
        self.assertNotEqual(m.BS_DROP, m.OLD_BS_ATTEMPT)
        self.assertNotEqual(m.MARKET_DROP, m.OLD_BROKER_ATTEMPT)
        self.assertEqual(len(m.STAGE_NAMES), 13)
        self.assertIn("CANONICAL_BS_PLAN_READY_SIDECAR", m.STAGE_NAMES)
        self.assertIn("LANE_ENTRY_TIMING_SIDECAR", m.STAGE_NAMES)
        self.assertEqual(m.TIMERS.__len__(), 3)

    def test_invalid_sha_never_runs(self):
        m = load()
        for bad in ["main", "0" * 39, "0" * 41, "../etc"]:
            with self.subTest(bad=bad), patch("sys.argv", ["cycle", "--source-sha", bad, "--run"]):
                with patch.object(m, "apply", side_effect=AssertionError("unsafe_apply")):
                    self.assertEqual(m.main(), 2)

    def test_every_required_phase_must_pass(self):
        m = load()
        started = datetime.now(timezone.utc) - timedelta(seconds=10)
        def receipt(name, at):
            return {"status": "PASS", "time_utc": at.isoformat()}
        with patch.object(m, "_one_stage_receipt", side_effect=receipt):
            self.assertEqual(m.stage_evidence(0, started)["s8_bs_natural_cycle"],
                             "PHASE1_TO_8_SUBPROCESS_PASS_READY_UNVERIFIED")
        def missing_parent(name, at):
            return {"status": "FAIL_OPEN" if name == "LANE_PARENT_THESIS_LIFECYCLE_SIDECAR" else "PASS"}
        with patch.object(m, "_one_stage_receipt", side_effect=missing_parent):
            self.assertEqual(m.stage_evidence(0, started)["s8_bs_natural_cycle"],
                             "BLOCKED_PHASE7_8_NOT_PASS")

    def test_source_boundary_pin_not_removed(self):
        source = SCRIPT.read_text()
        required = ("PrivateNetwork\": \"yes", "RestrictAddressFamilies\": \"AF_UNIX",
                    "ProtectHome\": \"yes", "IPAddressDeny\": \"any",
                    "BLOCK_LIVE_ORDER\": \"true", "LIVE_TRADING\": \"false",
                    "KillMode\": \"control-group", "rollback(created_market_dir)",
                    "if PAPER_OLD not in")
        for fragment in required:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)
        self.assertNotIn('"systemctl", "start", PAPER_UNIT', source)
        self.assertNotIn('"systemctl", "start", "spot-s8-telegram-notifier.service"', source)

    def test_pending_artifact_absent_is_not_pass(self):
        m = load()
        with tempfile.TemporaryDirectory() as td:
            m.BS_STATE = Path(td)
            self.assertEqual(m.phase8_pending_artifact(datetime.now(timezone.utc))["status"],
                             "BLOCKED_UNREADABLE")

    def test_phase8_active_ready_rejected_by_source(self):
        m = load()
        original = SCRIPT.read_text()
        self.assertIn('value.get("authority_mode") != "CANONICAL_PENDING"', original)
        self.assertIn('value.get("ready_mutation") is not False', original)
        self.assertIn('len(value.get("ready_registry") or []) != 0', original)
        self.assertIn("phase8_pending_artifact_not_verified", original)
        self.assertIn('operator_not_immutable_release', original)


if __name__ == "__main__":
    unittest.main()
