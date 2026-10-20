"""Independent Native rollback: same signed receipts, different code path.

All tests use temp data and never run the live original producer.
"""
import ast
import errno
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from screener_v33.spot_v4 import native_watch_rollback_v1 as recovery
from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as primary


class NativeFunctionalRecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.root.chmod(0o700)

    @staticmethod
    def row(i, padding=80):
        body = {"model":"SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
                "status":"PASS_NATIVE_PATTERN_LANE_WATCH_ONLY",
                "symbol":"TESTUSDT","sequence":i,"payload":"a"*padding,
                "decision_authority":"NONE","ready_mutation":False,
                "paper_mutation":False,"be_mutation":False,"live_order_change":False}
        return dict(body,receipt_id=recovery._sha(body))

    def test_recovery_writer_is_old_writer_with_only_original_native_blocks_changed(self):
        text=Path(__file__).resolve().parents[1].joinpath(
            "scripts/ops/spot_v4_l3_native_functional_rollback_writer_v1.py").read_text()
        self.assertIn("rollback_verify_history(root)",text)
        self.assertIn("rollback_append_signed(root, watch)",text)
        self.assertNotIn("native_ledger.read_text",text)
        self.assertNotIn("NATIVE_LEDGER_MAX_BYTES",text)
        self.assertNotIn("from screener_v33.spot_v4.native_watch_ledger_rotation_v1",text)
        compile(text,"old_original_writer_archival_recovery.py","exec")

    def test_primary_rotation_287_then_recovery_read_duplicate_append_and_primary_resume(self):
        r1=self.row(1,275)
        r2=self.row(2,275)
        r3=self.row(3,275)
        with patch.object(primary,"MAX_BYTES",700),patch.object(recovery,"MAX_BYTES",700):
            self.assertTrue(primary.append_native_receipt(self.root,r1))
            before=(self.root/primary.ACTIVE).read_bytes()
            self.assertTrue(primary.append_native_receipt(self.root,r2))
            ids,meta=recovery.verify_history(self.root)
            self.assertEqual(len(ids),2)
            self.assertEqual(meta["archive_count"],1)
            self.assertEqual((self.root / f"{primary.PREFIX}000001{primary.SUFFIX}").read_bytes(),before)
            self.assertFalse(recovery.append_signed(self.root,r1))
            self.assertFalse(recovery.append_signed(self.root,r2))
            self.assertTrue(recovery.append_signed(self.root,r3))
            ids,meta=primary.load_receipt_ids(self.root)
            self.assertEqual(len(ids),3)
            self.assertTrue(all(x["receipt_id"] in ids for x in (r1,r2,r3)))
            self.assertFalse(primary.append_native_receipt(self.root,r3))

    def test_recovery_itself_rotates_atomically_and_primary_reads_all(self):
        rows=[self.row(i,300) for i in (1,2,3,4)]
        with patch.object(recovery,"MAX_BYTES",700),patch.object(primary,"MAX_BYTES",700):
            for item in rows:
                self.assertTrue(recovery.append_signed(self.root,item))
            ids,a=primary.load_receipt_ids(self.root)
            self.assertEqual(len(ids),4)
            self.assertGreaterEqual(a["archive_count"],2)
            self.assertFalse(a["pending_split"])
            for item in rows:
                self.assertFalse(recovery.append_signed(self.root,item))

    def test_recovery_partial_write_and_enospc_never_tears_active(self):
        one,two=self.row(1),self.row(2)
        recovery.append_signed(self.root,one)
        previous=(self.root/recovery.ACTIVE).read_bytes()
        genuine_write=os.write
        n=0
        def incomplete(fd,data):
            nonlocal n
            n+=1
            if n==1:
                return genuine_write(fd,data[:12])
            raise OSError(errno.ENOSPC,"synthetic disk full")
        with patch.object(recovery.os,"write",side_effect=incomplete):
            with self.assertRaises(OSError):
                recovery.append_signed(self.root,two)
        self.assertEqual((self.root/recovery.ACTIVE).read_bytes(),previous)
        self.assertEqual(len(recovery.verify_history(self.root)[0]),1)

    def test_recovery_failed_file_fsync_and_retry(self):
        a,b=self.row(1),self.row(2)
        recovery.append_signed(self.root,a)
        old=(self.root/recovery.ACTIVE).read_bytes()
        with patch.object(recovery.os,"fsync",side_effect=OSError(errno.ENOSPC,"disk full")):
            with self.assertRaises(OSError):
                recovery.append_signed(self.root,b)
        self.assertEqual((self.root/recovery.ACTIVE).read_bytes(),old)
        self.assertTrue(recovery.append_signed(self.root,b))
        self.assertFalse(recovery.append_signed(self.root,b))

    def test_pending_primary_hardlink_rotates_recovery_and_preserves_signatures(self):
        r1,r2=self.row(1,290),self.row(2,290)
        with patch.object(primary,"MAX_BYTES",700),patch.object(recovery,"MAX_BYTES",700):
            self.assertTrue(primary.append_native_receipt(self.root,r1))
            with patch.object(primary,"_new_empty_active",
                              side_effect=OSError(errno.ENOSPC,"synthetic interrupted split")):
                with self.assertRaises(OSError):
                    primary.append_native_receipt(self.root,r2)
            before,meta=recovery.verify_history(self.root)
            self.assertTrue(meta["pending_split"])
            self.assertEqual(len(before),1)
            self.assertTrue(recovery.append_signed(self.root,r2))
            after,meta=primary.load_receipt_ids(self.root)
            self.assertEqual(len(after),2)
            self.assertFalse(meta["pending_split"])

    @unittest.skipUnless(os.environ.get("L3_READONLY_NATIVE_FIXTURE_PATH"),
                         "Only run when an authorized root-only original fixture is supplied")
    def test_exact_original_ledger_copy_primary_288_recovery_289_primary_290(self):
        from pathlib import Path
        from hashlib import sha256
        source = Path(os.environ["L3_READONLY_NATIVE_FIXTURE_PATH"])
        raw = source.read_bytes()  # NEVER write to the supplied original source.
        self.assertEqual(len(raw), 7_976_305)
        self.assertEqual(sha256(raw).hexdigest(),
                         "431900396d192f202700d181fddbcffe8cd47cbbf1f7b6d32bdef43427bf7893")
        active = self.root / recovery.ACTIVE
        active.write_bytes(raw)
        active.chmod(0o600)
        old, _ = primary.load_receipt_ids(self.root)
        self.assertEqual(len(old), 287)
        seed = json.loads(raw.splitlines()[-1])
        seed.pop("receipt_id")
        def sample(n):
            body = dict(seed, synthetic_copy_only_number=n)
            return dict(body, receipt_id=recovery._sha(body))
        self.assertTrue(primary.append_native_receipt(self.root, sample(288)))
        seen, meta = recovery.verify_history(self.root)
        self.assertEqual(len(seen), 288)
        self.assertEqual(meta["archive_count"], 1)
        self.assertTrue(recovery.append_signed(self.root, sample(289)))
        self.assertFalse(recovery.append_signed(self.root, sample(288)))
        seen2, meta2 = primary.load_receipt_ids(self.root)
        self.assertEqual(len(seen2), 289)
        self.assertTrue(primary.append_native_receipt(self.root, sample(290)))
        final, meta3 = recovery.verify_history(self.root)
        self.assertEqual(len(final), 290)
        self.assertEqual(meta3["archive_count"], 1)
        self.assertEqual(meta3["archived_count"], 287)
        self.assertEqual(meta3["active_count"], 3)
        archived = self.root / (f"{primary.PREFIX}000001{primary.SUFFIX}")
        self.assertEqual(archived.read_bytes(), raw)
        self.assertEqual(source.read_bytes(), raw)

    def test_corrupt_archive_and_duplicate_cross_segment_fail_closed(self):
        a,b=self.row(1,290),self.row(2,290)
        with patch.object(primary,"MAX_BYTES",700),patch.object(recovery,"MAX_BYTES",700):
            primary.append_native_receipt(self.root,a)
            primary.append_native_receipt(self.root,b)
            archive=self.root/(f"{primary.PREFIX}000001{primary.SUFFIX}")
            original=archive.read_bytes()
            archive.write_bytes(original.replace(b"TESTUSDT",b"FAKEUSDT"))
            with self.assertRaises(ValueError):
                recovery.append_signed(self.root,self.row(3))
            archive.write_bytes(original)
            # Duplicate signature injected into active should be denied.
            active=self.root/recovery.ACTIVE
            active.write_bytes(original)
            with self.assertRaises(ValueError):
                recovery.verify_history(self.root)


if __name__=="__main__":
    unittest.main()
