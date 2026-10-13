"""No-root, no-runtime-mutation negative tests for a privileged S8 probe."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SRC = (Path(__file__).resolve().parents[1] / "scripts" / "ops"
       / "spot_v4_s8_phase78_protected_state_probe_readonly_v1.py")


def _load():
    spec = importlib.util.spec_from_file_location("s8_phase78_probe_under_test", SRC)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RootProbeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.module = _load()
        self.module.STATE = self.base / "bs"
        self.module.DEST = self.base / "receipts"
        (self.module.STATE / "research").mkdir(parents=True)
        self.module.DEST.mkdir()
        self.clock = 1_800_000_000.0

    def _put(self, key: str, data: dict | None = None):
        relative, _ = self.module.INPUTS[key]
        target = self.module.STATE / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data or {"evaluated_at": "2027-01-15T07:59:00Z", "secret": "MUST_NOT_EXPORT",
                                              "contexts": [{"symbol": "PRIVATEUSDT", "generation_id": "private"}]}))
        os.utime(target, (self.clock - 70, self.clock - 70))
        return target

    def test_sanitized_presence_freshness_and_preregister_absent(self):
        self._put("generation", {"evaluated_at": "2027-01-15T07:59:00Z", "secret": "MUST_NOT_EXPORT",
                                 "contexts": [{"symbol": "PRIVATEUSDT", "generation_id": "private"}]})
        # Override time to exact timestamp in fixture.
        from datetime import datetime, timezone
        when = datetime(2027, 1, 15, 8, tzinfo=timezone.utc).timestamp()
        with patch.object(self.module, "_safe_output_dir"), patch.object(self.module.os, "geteuid", return_value=0):
            receipt = self.module.generate("S8_PHASE78_QA_SYNTHETIC", as_of=when)
        self.assertEqual(receipt["status"], "SANITIZED_READ_ONLY_RECEIPT_CREATED")
        report = Path(receipt["path"])
        data = json.loads(report.read_text())
        self.assertEqual(data["paths"]["generation"]["state"], "JSON_OBJECT")
        self.assertTrue(data["paths"]["generation"]["fresh_within_15m"])
        self.assertEqual(data["paths"]["generation"]["context_row_count"], 1)
        self.assertEqual(data["paths"]["strategy_forward_preregister"]["state"], "PARENT_ABSENT_OR_UNTRUSTED")
        self.assertFalse(data["paper_be_live_access"])
        self.assertFalse(data["natural_ready_verified"])
        self.assertNotIn("MUST_NOT_EXPORT", report.read_text())
        self.assertNotIn("PRIVATEUSDT", report.read_text())
        self.assertNotIn("generation_id", report.read_text())

    def test_stale_evaluation_fail_not_fresh(self):
        self._put("qualification", {"evaluated_at": "2027-01-15T06:00:00Z"})
        from datetime import datetime, timezone
        when = datetime(2027, 1, 15, 8, tzinfo=timezone.utc).timestamp()
        result = self.module.inspect_file(self.module.INPUTS["qualification"][0], True, as_of=when)
        self.assertEqual(result["state"], "JSON_OBJECT")
        self.assertFalse(result["fresh_within_15m"])

    def test_missing_required_never_fabricated(self):
        relative, required = self.module.INPUTS["generation"]
        path = self.module.STATE / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        out = self.module.inspect_file(relative, required, as_of=self.clock)
        self.assertEqual(out["state"], "ABSENT")
        self.assertTrue(out["required_upstream_for_fresh_run"])
        self.assertFalse(path.exists())

    def test_symlink_input_rejected_no_follow(self):
        path = self._put("parent", {"evaluated_at": "2027-01-15T08:00:00Z"})
        path.unlink()
        path.symlink_to(self.module.STATE / "research" / "unrelated.json")
        out = self.module.inspect_file(self.module.INPUTS["parent"][0], False, as_of=self.clock)
        self.assertEqual(out["state"], "NON_REGULAR_OR_LINK")

    def test_invalid_json_not_exported(self):
        p = self._put("opportunity")
        p.write_text("{secret: private-not-json}")
        out = self.module.inspect_file(self.module.INPUTS["opportunity"][0], True, as_of=self.clock)
        self.assertEqual(out["state"], "JSON_UNREADABLE_OR_INVALID")
        self.assertNotIn("private", json.dumps(out))

    def test_invalid_report_id_and_nonroot_denied(self):
        with patch.object(self.module.os, "geteuid", return_value=0):
            with self.assertRaisesRegex(ValueError, "INVALID_REPORT_ID"):
                self.module.generate("../../etc")
        with patch.object(self.module.os, "geteuid", return_value=1000):
            with self.assertRaisesRegex(PermissionError, "ROOT_REQUIRED"):
                self.module.generate("S8_PHASE78_QA_TEST")

    def test_exclusive_output_no_clobber(self):
        with patch.object(self.module, "_safe_output_dir"), patch.object(self.module.os, "geteuid", return_value=0):
            self.module.generate("S8_PHASE78_QA_NOREPLAY", as_of=self.clock)
            original = (self.module.DEST / "S8_PHASE78_QA_NOREPLAY.json").read_bytes()
            with self.assertRaises(FileExistsError):
                self.module.generate("S8_PHASE78_QA_NOREPLAY", as_of=self.clock)
            self.assertEqual((self.module.DEST / "S8_PHASE78_QA_NOREPLAY.json").read_bytes(), original)

    def test_output_world_writable_or_symlink_rejected(self):
        with patch.object(self.module.os, "geteuid", return_value=0):
            with patch.object(self.module, "_safe_output_dir", side_effect=RuntimeError("UNSAFE_OUTPUT_DIRECTORY")):
                with self.assertRaisesRegex(RuntimeError, "UNSAFE_OUTPUT_DIRECTORY"):
                    self.module.generate("S8_PHASE78_QA_BADROOT", as_of=self.clock)
        self.assertEqual(list(self.module.DEST.glob("*.json")), [])

    def test_paths_restricted_to_bs_research(self):
        for name, (relative, _) in self.module.INPUTS.items():
            with self.subTest(name=name):
                self.assertTrue(relative.startswith("research/"))
                self.assertNotIn("..", Path(relative).parts)
                self.assertNotIn("/home/", relative)
                self.assertNotIn("paper/", relative)
        self.assertEqual(len(self.module.INPUTS), 15)


if __name__ == "__main__":
    unittest.main()
