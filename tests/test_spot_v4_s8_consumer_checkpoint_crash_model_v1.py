"""S8R-4R: crash/replay model fixture tests; no real filesystem mutations."""
from dataclasses import replace
from scripts.spot_v4_s8_consumer_checkpoint_crash_model_v1 import (
    Head, ModelStore, Proposal, SimulatedCrash,
)
import unittest

SOURCE = "a" * 40
STREAM = "1" * 32
BOOT = "2" * 32
H1 = "f" * 64
H2 = "e" * 64
I1 = "3" * 32
I2 = "4" * 32
T1 = "2026-10-08T11:30:00+00:00"
T2 = "2026-10-08T11:31:00+00:00"


def pair():
    prev = Head(SOURCE, 994, STREAM, BOOT, 8, H1, I1, T1)
    after = Head(SOURCE, 994, STREAM, BOOT, 9, H2, I2, T2)
    return prev, after


class CrashBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.prev, self.after = pair()
        self.store = ModelStore(self.prev)

    def proposal(self, *, next_head=None, prior_hash=H1, pinned=SOURCE):
        return self.store.propose(self.after if next_head is None else next_head,
                                  previous_hash=prior_hash,
                                  pinned_source_sha=pinned)

    def assert_hold(self, reason, *, next_head=None, prior_hash=H1, pinned=SOURCE):
        proposal, status = self.proposal(next_head=next_head, prior_hash=prior_hash,
                                         pinned=pinned)
        self.assertIsNone(proposal)
        self.assertEqual(status["reason"], reason)
        self.assertFalse(status["deployment_authorized"])

    def test_01_good_proposal_still_not_authorized(self):
        p, status = self.proposal()
        self.assertIsInstance(p, Proposal)
        self.assertEqual(status["status"], "HOLD_UNAUTHENTICATED")
        self.assertFalse(status["canonical_ready_authorized"])

    def test_02_commit_model_still_hold(self):
        p, _ = self.proposal()
        outcome = self.store.commit(p)
        self.assertEqual(self.store.head, self.after)
        self.assertTrue(outcome["synthetic_checkpoint_advanced"])
        self.assertFalse(outcome["deployment_authorized"])

    def test_03_crash_before_prepare_preserves_old(self):
        p, _ = self.proposal()
        with self.assertRaises(SimulatedCrash):
            self.store.commit(p, crash_at="before_prepare")
        self.assertIsNone(self.store.prepared)
        self.store.recover()
        self.assertEqual(self.store.head, self.prev)

    def test_04_crash_after_prepare_preserves_old(self):
        p, _ = self.proposal()
        with self.assertRaises(SimulatedCrash):
            self.store.commit(p, crash_at="after_prepare")
        self.assertIsNotNone(self.store.prepared)
        self.store.recover()
        self.assertIsNone(self.store.prepared)
        self.assertEqual(self.store.head, self.prev)

    def test_05_crash_after_commit_persists_new_in_model(self):
        p, _ = self.proposal()
        with self.assertRaises(SimulatedCrash):
            self.store.commit(p, crash_at="after_commit")
        self.store.recover()
        self.assertEqual(self.store.head, self.after)

    def test_06_replay_after_crash_after_commit_rejected(self):
        p, _ = self.proposal()
        with self.assertRaises(SimulatedCrash):
            self.store.commit(p, crash_at="after_commit")
        self.store.recover()
        self.assert_hold("REPLAY_ROLLBACK_OR_GENERATION_GAP")

    def test_07_retry_after_crash_before_commit_is_structural_only(self):
        p, _ = self.proposal()
        with self.assertRaises(SimulatedCrash):
            self.store.commit(p, crash_at="after_prepare")
        self.store.recover()
        again, status = self.proposal()
        self.assertIsNotNone(again)
        self.assertFalse(status["deployment_authorized"])

    def test_08_missing_head_requires_external_genesis(self):
        self.store.head = None
        self.assert_hold("MISSING_CONSUMER_CHECKPOINT_NO_IMPLICIT_GENESIS")

    def test_09_replay_generation(self):
        self.assert_hold("REPLAY_ROLLBACK_OR_GENERATION_GAP",
                         next_head=replace(self.after, generation=8))

    def test_10_rollback_generation(self):
        self.assert_hold("REPLAY_ROLLBACK_OR_GENERATION_GAP",
                         next_head=replace(self.after, generation=7))

    def test_11_gap_generation(self):
        self.assert_hold("REPLAY_ROLLBACK_OR_GENERATION_GAP",
                         next_head=replace(self.after, generation=11))

    def test_12_predecessor_hash_mismatch(self):
        self.assert_hold("PREDECESSOR_CHECKPOINT_LINK_MISMATCH",
                         prior_hash="0" * 64)

    def test_13_wrong_source(self):
        self.assert_hold("SOURCE_CHANGED",
                         next_head=replace(self.after, source_sha="b" * 40))

    def test_14_wrong_pinned_manifest(self):
        self.assert_hold("SOURCE_HEAD_NOT_PINNED", pinned="b" * 40)

    def test_15_unverified_pin(self):
        self.assert_hold("NO_VERIFIED_RELEASE_EXPECTATION", pinned="latest")

    def test_16_uid_changed(self):
        self.assert_hold("IDENTITY_OR_EPOCH_CHANGED",
                         next_head=replace(self.after, producer_uid=991))

    def test_17_stream_changed(self):
        self.assert_hold("IDENTITY_OR_EPOCH_CHANGED",
                         next_head=replace(self.after, stream_id="b" * 32))

    def test_18_boot_changed_reset_is_blocked(self):
        self.assert_hold("IDENTITY_OR_EPOCH_CHANGED",
                         next_head=replace(self.after, boot_id="b" * 32))

    def test_19_same_invocation(self):
        self.assert_hold("INVOCATION_REUSE",
                         next_head=replace(self.after, invocation_id=I1))

    def test_20_timestamp_backwards(self):
        self.assert_hold("CLOCK_NOT_MONOTONIC",
                         next_head=replace(self.after, evaluated_at="2026-10-08T11:29:00+00:00"))

    def test_21_timestamp_equal(self):
        self.assert_hold("CLOCK_NOT_MONOTONIC",
                         next_head=replace(self.after, evaluated_at=T1))

    def test_22_naive_timestamp(self):
        self.assert_hold("INVALID_NEXT_RECEIPT",
                         next_head=replace(self.after, evaluated_at="2026-10-08T11:31:00"))

    def test_23_root_uid_rejected(self):
        self.assert_hold("INVALID_NEXT_RECEIPT",
                         next_head=replace(self.after, producer_uid=0))

    def test_24_boolean_generation_rejected(self):
        self.assert_hold("INVALID_NEXT_RECEIPT",
                         next_head=replace(self.after, generation=True))

    def test_25_unknown_crash_point_fails_without_mutating(self):
        p, _ = self.proposal()
        result = self.store.commit(p, crash_at="unrecognized")
        self.assertEqual(result["reason"], "UNKNOWN_CRASH_POINT")
        self.assertEqual(self.store.head, self.prev)

    def test_26_stale_cas_refuses_second_commit(self):
        p, _ = self.proposal()
        self.store.commit(p)
        result = self.store.commit(p)
        self.assertEqual(result["reason"], "CONSUMER_CHECKPOINT_CAS_CONFLICT")
        self.assertEqual(self.store.head, self.after)

    def test_27_prepare_must_be_recovered_before_retry(self):
        p, _ = self.proposal()
        with self.assertRaises(SimulatedCrash):
            self.store.commit(p, crash_at="after_prepare")
        blocked = self.store.commit(p)
        self.assertEqual(blocked["reason"], "PREPARED_TRANSACTION_UNRESOLVED")

    def test_28_bogus_head_holds(self):
        self.store.head = replace(self.prev, receipt_sha256="oops")
        self.assert_hold("CORRUPT_CONSUMER_CHECKPOINT")

    def test_29_missing_proposal_holds(self):
        result = self.store.commit(None)
        self.assertEqual(result["reason"], "MISSING_PROPOSAL")
        self.assertFalse(result["deployment_authorized"])

    def test_30_no_implicit_head_after_recovery_with_missing_state(self):
        self.store.head = None
        state = self.store.recover()
        self.assertEqual(state["reason"], "RECOVERY_NO_TRUSTED_CHECKPOINT")
        self.assertFalse(state["deployment_authorized"])

    def test_31_valid_timestamp_offset_not_utc_fails(self):
        self.assert_hold("INVALID_NEXT_RECEIPT",
                         next_head=replace(self.after, evaluated_at="2026-10-08T18:31:00+07:00"))

    def test_32_forged_consistent_sequence_remains_unauthenticated(self):
        p, _ = self.proposal()
        r = self.store.commit(p)
        for f in ("independent_manifest_attested", "durability_fsync_attested",
                  "protected_filesystem_attested", "process_isolation_attested",
                  "canonical_ready_authorized", "paper_mutation_authorized",
                  "exchange_order_authorized", "deployment_authorized"):
            self.assertIs(r[f], False)

    def test_33_no_production_io_in_code(self):
        from scripts import spot_v4_s8_consumer_checkpoint_crash_model_v1 as model
        import inspect
        code = inspect.getsource(model)
        for forbidden in ("subprocess.run(", "os.replace(", "os.open(",
                          "requests.get(", "binance_client", "state.json", "latest.json"):
            self.assertNotIn(forbidden, code)
        self.assertIn("raise SystemExit(4)", code)


if __name__ == "__main__":
    unittest.main()
