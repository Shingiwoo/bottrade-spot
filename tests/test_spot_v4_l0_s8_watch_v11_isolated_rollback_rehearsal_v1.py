"""Hermetic WATCH rollback rehearsal positive and fail-closed negative controls."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SRC = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_l0_s8_watch_v11_isolated_rollback_rehearsal_v1.py"
SPEC = importlib.util.spec_from_file_location("watch_isolated_rehearsal", SRC)
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)


class RehearsalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix=R.PREFIX)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        R.init_fixture(self.root)

    def test_end_to_end_is_ephemeral_only(self):
        r = R.run()
        self.assertEqual(r["result"], "PASS_ISOLATED_FIXTURE_RESTORE_ONLY")
        self.assertFalse(r["deployment_authorized"])
        self.assertFalse(r["production_restore_tested"])
        self.assertFalse(r["service_mutated"])
        self.assertFalse(r["orders_created"])

    def test_snapshot_pointer_and_units_restore_byte_exact(self):
        digest = R.checkpoint(self.root, drained=True)
        original = {key: R._read(self.root, key) for key in R.PATHS}
        R._write(self.root, "state/pointer.json", b'{"release":"candidate"}\n', replace=True)
        R._write(self.root, "units/unified.timer", b"changed timer", replace=True)
        result = R.restore(self.root, writers_drained=True)
        self.assertEqual(result["manifest_sha256"], digest)
        for key in R.PATHS:
            self.assertEqual(R._read(self.root, key), original[key])

    def test_snapshot_requires_drained_writer(self):
        with self.assertRaisesRegex(ValueError, "WRITERS_NOT_DRAINED"):
            R.checkpoint(self.root, drained=False)
        self.assertFalse((self.root / "backup").exists())

    def test_restore_requires_drained_writer(self):
        R.checkpoint(self.root, drained=True)
        with self.assertRaisesRegex(ValueError, "WRITERS_NOT_DRAINED"):
            R.restore(self.root, writers_drained=False)

    def test_external_side_effects_fail_closed(self):
        R.checkpoint(self.root, drained=True)
        with self.assertRaisesRegex(ValueError, "EXTERNAL_EFFECTS_UNRECONCILED"):
            R.restore(self.root, writers_drained=True, external_side_effects=True)

    def test_appended_ledger_not_truncated_and_pointer_not_restored(self):
        R.checkpoint(self.root, drained=True)
        R._write(self.root, "state/pointer.json", b"candidate", replace=True)
        ledger = R._read(self.root, "state/native_watch.jsonl")
        R._write(self.root, "state/native_watch.jsonl", ledger + ledger, replace=True)
        with self.assertRaisesRegex(ValueError, "UNRECONCILED_LEDGER_APPENDS"):
            R.restore(self.root, writers_drained=True)
        self.assertEqual(R._read(self.root, "state/pointer.json"), b"candidate")

    def test_tampered_backup_refuses_restore_without_partial_change(self):
        R.checkpoint(self.root, drained=True)
        R._write(self.root, "state/pointer.json", b"candidate", replace=True)
        R._write(self.root, "backup/state/pointer.json", b"tampered", replace=True)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_FILE_TAMPERED"):
            R.restore(self.root, writers_drained=True)
        self.assertEqual(R._read(self.root, "state/pointer.json"), b"candidate")

    def test_ledger_schema_version_mismatch(self):
        row = json.loads(R._read(self.root, "state/native_watch.jsonl"))
        row["schema_version"] = "1.1.0"
        R._write(self.root, "state/native_watch.jsonl",
                 (json.dumps(row) + "\n").encode(), replace=True)
        with self.assertRaisesRegex(ValueError, "LEDGER_CONTRACT_DRIFT"):
            R.checkpoint(self.root, drained=True)

    def test_duplicated_receipts_rejected(self):
        ledger = R._read(self.root, "state/native_watch.jsonl")
        R._write(self.root, "state/native_watch.jsonl", ledger + ledger, replace=True)
        with self.assertRaisesRegex(ValueError, "LEDGER_HASH_OR_DUPLICATE"):
            R.checkpoint(self.root, drained=True)

    def test_production_path_forbidden(self):
        with self.assertRaisesRegex(ValueError, "ROOT_NOT_PRIVATE_EPHEMERAL"):
            R._guard(Path("/home/coin_screener_v4_0_0_rc1_1"))

    def test_symlink_backup_parent_is_rejected(self):
        target = self.root / "outside"
        target.mkdir(mode=0o700)
        (self.root / "backup").symlink_to(target)
        with self.assertRaisesRegex(ValueError, "SYMLINK_PARENT"):
            R.checkpoint(self.root, drained=True)

    def test_tampered_manifest_is_rejected(self):
        R.checkpoint(self.root, drained=True)
        data = json.loads(R._read(self.root, "backup/manifest.json"))
        data["epoch"] = "foreign-epoch"
        R._write(self.root, "backup/manifest.json",
                 (json.dumps(data) + "\n").encode(), replace=True)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_MANIFEST_INVALID"):
            R.restore(self.root, writers_drained=True)

    def test_no_implicit_overwrite_of_checkpoint(self):
        R.checkpoint(self.root, drained=True)
        with self.assertRaisesRegex(ValueError, "EXCLUSIVE_CREATE_REQUIRED"):
            R.checkpoint(self.root, drained=True)


if __name__ == "__main__":
    unittest.main()
