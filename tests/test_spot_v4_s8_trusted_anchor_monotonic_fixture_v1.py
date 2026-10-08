"""S8R-4Q adversarial, synthetic-only stdlib tests."""
import copy
from datetime import timedelta, datetime, timezone
import unittest
from scripts.spot_v4_s8_trusted_anchor_monotonic_fixture_v1 import validate_fixture

SHA = "a" * 40
ID1 = "1" * 32
ID2 = "2" * 32
BOOT = "3" * 32
TS = "2026-10-08T11:00:00+00:00"
TS2 = "2026-10-08T11:01:00+00:00"
H = "f" * 64
H2 = "e" * 64


def sample():
    m = dict(source_sha=SHA, producer_uid=994, stream_id=ID1,
             boot_id=BOOT, release_approved=True)
    p = dict(source_sha=SHA, producer_uid=994, stream_id=ID1,
             boot_id=BOOT, generation=7, receipt_sha256=H,
             invocation_id=ID1, evaluated_at=TS)
    e = dict(source_sha=SHA, producer_uid=994, stream_id=ID1,
             boot_id=BOOT, generation=8, previous_receipt_sha256=H,
             receipt_sha256=H2, invocation_id=ID2, evaluated_at=TS2)
    return m, p, e


class FixtureTests(unittest.TestCase):
    def expect(self, reason, mutate):
        m, p, e = sample()
        mutate(m, p, e)
        result = validate_fixture(m, p, e)
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["status"], "HOLD_UNAUTHENTICATED")
        self.assertFalse(result["ready_authorized"])
        self.assertFalse(result["paper_authorized"])
        self.assertFalse(result["exchange_order_authorized"])
        self.assertFalse(result["deployment_authorized"])

    def test_01_consistent_claims_do_not_attest(self):
        m, p, e = sample()
        result = validate_fixture(m, p, e)
        self.assertTrue(result["sequence_consistent"])
        self.assertFalse(result["independent_manifest_attested"])
        self.assertFalse(result["protected_store_attested"])
        self.assertFalse(result["deployment_authorized"])

    def test_02_replay(self):
        self.expect("REPLAY_ROLLBACK_OR_GENERATION_GAP", lambda m, p, e: e.update(generation=7))

    def test_03_rollback(self):
        self.expect("REPLAY_ROLLBACK_OR_GENERATION_GAP", lambda m, p, e: e.update(generation=6))

    def test_04_gap(self):
        self.expect("REPLAY_ROLLBACK_OR_GENERATION_GAP", lambda m, p, e: e.update(generation=9))

    def test_05_parent_receipt(self):
        self.expect("PREDECESSOR_HASH_MISMATCH",
                    lambda m, p, e: e.update(previous_receipt_sha256="0" * 64))

    def test_06_same_invocation(self):
        self.expect("REUSED_INVOCATION", lambda m, p, e: e.update(invocation_id=ID1))

    def test_07_boot_drift(self):
        self.expect("IDENTITY_DRIFT", lambda m, p, e: e.update(boot_id="4" * 32))

    def test_08_stream_drift(self):
        self.expect("IDENTITY_DRIFT", lambda m, p, e: e.update(stream_id="4" * 32))

    def test_09_source_drift(self):
        self.expect("IDENTITY_DRIFT", lambda m, p, e: e.update(source_sha="b" * 40))

    def test_10_uid_drift(self):
        self.expect("IDENTITY_DRIFT", lambda m, p, e: e.update(producer_uid=991))

    def test_11_root_uid(self):
        self.expect("PRODUCER_UID_INVALID", lambda m, p, e: e.update(producer_uid=0))

    def test_12_boolean_uid(self):
        self.expect("PRODUCER_UID_INVALID", lambda m, p, e: e.update(producer_uid=True))

    def test_13_boolean_generation(self):
        self.expect("GENERATION_INVALID", lambda m, p, e: e.update(generation=True))

    def test_14_naive_timestamp(self):
        self.expect("TIMESTAMP_INVALID_OR_NOT_MONOTONIC",
                    lambda m, p, e: e.update(evaluated_at="2026-10-08T11:01:00"))

    def test_15_nonmonotonic_timestamp(self):
        self.expect("TIMESTAMP_INVALID_OR_NOT_MONOTONIC",
                    lambda m, p, e: e.update(evaluated_at=TS))

    def test_16_invalid_receipt(self):
        self.expect("RECEIPT_HASH_INVALID", lambda m, p, e: e.update(receipt_sha256="ZZ"))

    def test_17_unapproved_manifest(self):
        self.expect("MANIFEST_NOT_APPROVED", lambda m, p, e: m.update(release_approved=False))

    def test_18_unpinned_source(self):
        self.expect("SOURCE_SHA_INVALID", lambda m, p, e: e.update(source_sha="latest"))

    def test_19_reset_flag_cannot_resurrect_lost_checkpoint(self):
        m, p, e = sample()
        result = validate_fixture(m, None, e, allow_epoch_reset=True)
        self.assertEqual(result["reason"], "NO_CONSUMER_OWNED_CHECKPOINT_OR_RESET_NOT_ATTESTED")
        self.assertFalse(result["deployment_authorized"])

    def test_20_missing_manifest(self):
        _, p, e = sample()
        self.assertEqual(validate_fixture(None, p, e)["reason"],
                         "MANIFEST_MISSING_OR_SCHEMA_INVALID")

    def test_21_missing_envelope(self):
        m, p, _ = sample()
        self.assertEqual(validate_fixture(m, p, None)["reason"],
                         "ENVELOPE_MISSING_OR_SCHEMA_INVALID")

    def test_22_extra_order_authority_rejected(self):
        self.expect("ENVELOPE_MISSING_OR_SCHEMA_INVALID",
                    lambda m, p, e: e.update(order_authorized=True))

    def test_23_whole_forged_chain_is_still_unauthenticated(self):
        m, p, e = sample()
        for obj in (m, p, e):
            obj["producer_uid"] = 991
        result = validate_fixture(m, p, e)
        self.assertEqual(result["reason"], "STRUCTURAL_MATCH_NOT_INDEPENDENT_ATTESTATION")
        self.assertFalse(result["producer_identity_attested"])

    def test_24_reset_does_not_grant(self):
        m, p, e = sample()
        self.assertFalse(validate_fixture(m, p, e, allow_epoch_reset=True)["deployment_authorized"])

    def test_25_missing_checkpoint(self):
        m, _, e = sample()
        self.assertEqual(validate_fixture(m, None, e)["status"], "HOLD_UNAUTHENTICATED")

    def test_26_boolean_manifest_approval_only_true(self):
        self.expect("MANIFEST_NOT_APPROVED", lambda m, p, e: m.update(release_approved=1))


if __name__ == "__main__":
    unittest.main()
