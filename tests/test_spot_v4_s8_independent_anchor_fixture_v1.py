"""S8R-4U: rollback/anchor negative controls using only disposable /tmp."""
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.spot_v4_s8_consumer_checkpoint_crash_model_v1 import Head
from scripts import spot_v4_s8_sandbox_checkpoint_fsync_v1 as ck
from scripts.spot_v4_s8_independent_anchor_fixture_v1 import (
    FixtureAnchor, make_fixture_anchor, verify_against_anchor, reconcile_ambiguous_commit,
)

SOURCE = "a" * 40
OLD = Head(SOURCE, 994, "1" * 32, "2" * 32, 8, "f" * 64,
           "3" * 32, "2026-10-08T11:30:00+00:00")
NEW = Head(SOURCE, 994, "1" * 32, "2" * 32, 9, "e" * 64,
           "4" * 32, "2026-10-08T11:31:00+00:00")


class AnchoredRollbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="s8r4u_", dir="/tmp")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        ck.seed_synthetic(self.path, OLD)
        self.old_anchor = make_fixture_anchor(OLD)

    def probe(self, anchor=None):
        return verify_against_anchor(self.path, self.old_anchor if anchor is None else anchor)

    def assert_holds(self, expected, anchor=None):
        report = self.probe(anchor)
        self.assertEqual(report["reason"], expected)
        self.assertEqual(report["status"], "HOLD_UNAUTHENTICATED")
        for field in (
            "independent_anchor_authenticated", "consumer_store_ownership_attested",
            "rollback_resistance_attested", "durable_commit_attested",
            "producer_identity_attested", "canonical_ready_authorized",
            "paper_mutation_authorized", "exchange_order_authorized",
            "deployment_authorized",
        ):
            self.assertFalse(report[field], field)

    def advance(self, *, crash=None):
        return ck.advance_synthetic(self.path, OLD, NEW,
                                    predecessor_hash=OLD.receipt_sha256,
                                    pin=SOURCE, crash=crash)

    def replace_file(self, head):
        # Deliberately simulates attacker with write permission to this
        # temporary fixture; checksum can be replaced along with bytes.
        self.path.joinpath(ck.NAME).write_bytes(ck._serialize(head))

    def test_01_matching_only_structural_not_trusted(self):
        self.assert_holds("STRUCTURAL_MATCH_NOT_AUTHENTICATED")
        self.assertTrue(self.probe()["structural_match"])

    def test_02_writer_rolls_back_file_with_valid_checksum(self):
        self.advance()
        latest_anchor = make_fixture_anchor(NEW)
        self.replace_file(OLD)
        self.assertEqual(
            verify_against_anchor(self.path, latest_anchor)["reason"],
            "ROLLBACK_BELOW_CONSUMER_ANCHOR",
        )

    def test_03_without_separate_anchor_rolls_back_undetected(self):
        self.advance()
        self.replace_file(OLD)
        self.assert_holds("STRUCTURAL_MATCH_NOT_AUTHENTICATED")

    def test_04_forged_file_and_forged_anchor_still_not_authenticated(self):
        forged = replace(NEW, generation=27, receipt_sha256="b" * 64)
        self.replace_file(forged)
        supplied = make_fixture_anchor(forged)
        report = verify_against_anchor(self.path, supplied)
        self.assertTrue(report["structural_match"])
        self.assertFalse(report["independent_anchor_authenticated"])
        self.assertFalse(report["deployment_authorized"])

    def test_05_new_checkpoint_without_committed_anchor_is_held(self):
        self.advance()
        self.assert_holds("UNANCHORED_GENERATION_ADVANCE")

    def test_06_missing_anchor_is_hold(self):
        self.assertEqual(verify_against_anchor(self.path, None)["reason"],
                         "INDEPENDENT_ANCHOR_MISSING")

    def test_07_anchor_wrong_class_is_hold(self):
        self.assertEqual(verify_against_anchor(self.path, {"generation": 8})["reason"],
                         "INDEPENDENT_ANCHOR_TYPE_INVALID")

    def test_08_anchor_invalid_checksum_format(self):
        bad = FixtureAnchor(OLD, "Z" * 64)
        self.assert_holds("INDEPENDENT_ANCHOR_DIGEST_INVALID", bad)

    def test_09_anchor_self_conflicting_checksum(self):
        bad = FixtureAnchor(OLD, "0" * 64)
        self.assert_holds("ANCHOR_INTERNAL_DIGEST_MISMATCH", bad)

    def test_10_anchor_invalid_head(self):
        bad = FixtureAnchor(replace(OLD, generation=True), self.old_anchor.packet_sha256)
        self.assert_holds("INDEPENDENT_ANCHOR_HEAD_INVALID", bad)

    def test_11_checkpoint_missing(self):
        self.path.joinpath(ck.NAME).unlink()
        self.assert_holds("CHECKPOINT_MISSING_CONSUMER_CHECKPOINT")

    def test_12_checkpoint_corrupt(self):
        self.path.joinpath(ck.NAME).write_bytes(b"{notjson")
        self.assert_holds("CHECKPOINT_CORRUPT_CHECKPOINT")

    def test_13_checkpoint_symlink_blocked(self):
        contents = self.path.joinpath(ck.NAME).read_bytes()
        target = self.path.joinpath("other.json")
        target.write_bytes(contents)
        self.path.joinpath(ck.NAME).unlink()
        self.path.joinpath(ck.NAME).symlink_to(target)
        self.assertIn("CHECKPOINT_", self.probe()["reason"])

    def test_14_producer_uid_drift(self):
        self.replace_file(replace(OLD, producer_uid=993))
        self.assert_holds("CHECKPOINT_IDENTITY_OR_EPOCH_CHANGED")

    def test_15_source_commit_drift(self):
        self.replace_file(replace(OLD, source_sha="b" * 40))
        self.assert_holds("CHECKPOINT_IDENTITY_OR_EPOCH_CHANGED")

    def test_16_boot_epoch_drift(self):
        self.replace_file(replace(OLD, boot_id="b" * 32))
        self.assert_holds("CHECKPOINT_IDENTITY_OR_EPOCH_CHANGED")

    def test_17_stream_drift(self):
        self.replace_file(replace(OLD, stream_id="b" * 32))
        self.assert_holds("CHECKPOINT_IDENTITY_OR_EPOCH_CHANGED")

    def test_18_same_generation_receipt_swap(self):
        self.replace_file(replace(OLD, receipt_sha256="b" * 64))
        self.assert_holds("SAME_GENERATION_RECEIPT_TAMPER")

    def test_19_same_generation_invocation_swap(self):
        self.replace_file(replace(OLD, invocation_id="a" * 32))
        self.assert_holds("SAME_GENERATION_RECEIPT_TAMPER")

    def test_20_same_generation_timestamp_swap(self):
        self.replace_file(replace(OLD, evaluated_at="2026-10-08T11:31:00+00:00"))
        self.assert_holds("SAME_GENERATION_RECEIPT_TAMPER")

    def test_21_below_anchor_without_packet_forgery(self):
        newer = make_fixture_anchor(NEW)
        self.assertEqual(verify_against_anchor(self.path, newer)["reason"],
                         "ROLLBACK_BELOW_CONSUMER_ANCHOR")

    def test_22_crash_before_replace_old_visible(self):
        with self.assertRaises(ck.SimulatedCrash):
            self.advance(crash="after_file_fsync")
        r = reconcile_ambiguous_commit(self.path, self.old_anchor, NEW)
        self.assertEqual(r["reason"], "OLD_HEAD_VISIBLE_ANCHOR_UNCHANGED")
        self.assertFalse(r["durable_commit_attested"])

    def test_23_crash_after_replace_new_visible_unconfirmed(self):
        with self.assertRaises(ck.SimulatedCrash):
            self.advance(crash="after_replace")
        r = reconcile_ambiguous_commit(self.path, self.old_anchor, NEW)
        self.assertEqual(r["reason"], "NEW_HEAD_VISIBLE_DURABILITY_UNCONFIRMED")
        self.assertFalse(r["durable_commit_attested"])

    def test_24_crash_after_directory_fsync_visible_without_identity_proof(self):
        with self.assertRaises(ck.SimulatedCrash):
            self.advance(crash="after_dir_fsync")
        r = reconcile_ambiguous_commit(self.path, self.old_anchor, NEW)
        self.assertEqual(r["reason"], "NEW_HEAD_VISIBLE_DURABILITY_UNCONFIRMED")
        self.assertFalse(r["deployment_authorized"])

    def test_25_reconcile_unexpected_next_proposal(self):
        self.advance()
        bogus = replace(NEW, receipt_sha256="d" * 64)
        self.assertEqual(reconcile_ambiguous_commit(
            self.path, self.old_anchor, bogus)["reason"],
            "RECOVERY_REQUIRES_INDEPENDENT_REVIEW")

    def test_26_reconcile_missing_anchor(self):
        self.assertEqual(reconcile_ambiguous_commit(
            self.path, None, NEW)["reason"], "INDEPENDENT_ANCHOR_MISSING")

    def test_27_reconcile_empty_or_corrupt(self):
        self.path.joinpath(ck.NAME).write_bytes(b"invalid")
        self.assertEqual(reconcile_ambiguous_commit(
            self.path, self.old_anchor, NEW)["reason"],
            "RECOVERY_REQUIRES_INDEPENDENT_REVIEW")

    def test_28_read_does_not_mutate_fixture_data(self):
        before = self.path.joinpath(ck.NAME).read_bytes()
        self.probe()
        self.assertEqual(before, self.path.joinpath(ck.NAME).read_bytes())

    def test_29_host_production_path_refused(self):
        output = verify_against_anchor(
            Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1"),
            self.old_anchor,
        )
        self.assertEqual(output["reason"], "CHECKPOINT_PATH_OR_IO_INVALID")
        self.assertFalse(output["deployment_authorized"])

    def test_30_no_direct_runtime_activation(self):
        from scripts import spot_v4_s8_independent_anchor_fixture_v1 as module
        import inspect
        source = inspect.getsource(module)
        for name in ("subprocess.run(", "os.system(", "requests.get(",
                     "binance_client", "open(", "send_order(", "write_text("):
            self.assertNotIn(name, source)
        self.assertIn("raise SystemExit(4)", source)


if __name__ == "__main__":
    unittest.main()
