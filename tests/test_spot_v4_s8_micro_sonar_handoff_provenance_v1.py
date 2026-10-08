"""Pure S8R-4P source/chain provenance test-only fixtures."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import subprocess
from pathlib import Path
import unittest

from scripts import spot_v4_s8_micro_sonar_handoff_provenance_v1 as mod

NOW = datetime(2026, 10, 8, 11, 0, 0, tzinfo=timezone.utc)
COMMIT = "a" * 40
STREAM = "1" * 32
BOOT = "2" * 32


def packet(at=NOW):
    row = {
        "symbol": "ONEUSDT", "micro_state": "MICRO_WATCH",
        "observed_at": at.isoformat(), "decision_authority": "NONE",
        "execution_effect": "NONE",
        "be_mutation": False, "buy_sell_imbalance": None,
        "buy_sell_imbalance_status": "UNAVAILABLE",
        "change_1m_pct": 0.1, "changes_admission": False,
        "changes_score": False, "evidence_flags": [],
        "history_sample_count": 10, "live_order_change": False,
        "paper_mutation": False, "persistence_5m": {},
        "price": 0.00125, "prior_rank_1m": 12,
        "quote_volume_1m": 1000.0, "rank_1m": 11,
        "rank_cutoff": 250, "rank_delta_1m": 1,
        "ready_mutation": False, "telegram_mutation": False,
        "volume_median_prior_samples": 900.0,
        "volume_ratio_vs_prior_median": 1.2,
    }
    d = {
        "counts": {"normal": 0, "micro_watch": 1, "building": 0,
                   "early_armed": 0, "total": 1},
        "decision_authority": "NONE", "evaluated_at": at.isoformat(),
        "execution_effect": "NONE",
        "fetch_telemetry": {"decision_authority": "NONE",
                            "execution_effect": "NONE"},
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "policy": {"automatic_promotion": False},
        "rows": [row], "schema_version": "1.0.0",
    }
    return json.dumps(d, separators=(",", ":")).encode()


def anchor():
    return {
        "expected_stream_id": STREAM, "expected_boot_id": BOOT,
        "expected_source_commit": COMMIT, "expected_producer_uid": 994,
    }


def envelope(data, *, generation=1, previous=None, at=NOW):
    e = {
        "model": "SPOT_V4_MICRO_SONAR_HANDOFF_SHADOW_V1",
        "schema_version": "1.0.0",
        "stream_id": STREAM, "boot_id": BOOT, "generation": generation,
        "invocation_id": f"{generation:032x}", "source_commit": COMMIT,
        "producer_uid": 994, "evaluated_at": at.isoformat(),
        "packet_sha256": hashlib.sha256(data).hexdigest(),
        "previous_receipt_sha256": previous["receipt_sha256"]
                                   if previous else mod.GENESIS,
        "receipt_sha256": "0" * 64,
    }
    e["receipt_sha256"] = mod._sha_receipt(e)
    return e


def reseal(e):
    e["receipt_sha256"] = mod._sha_receipt(e)


class S8R4PHandoffTests(unittest.TestCase):
    def setUp(self):
        self.data = packet()
        self.a = anchor()
        self.e = envelope(self.data)

    def runcheck(self, e=None, data=None, a=None, prev=None, now=NOW):
        return mod.inspect_handoff(
            self.e if e is None else e,
            self.data if data is None else data,
            self.a if a is None else a,
            prev, now=now,
        )

    def hold(self, reason, *, e=None, data=None, a=None, prev=None, now=NOW):
        r = self.runcheck(e=e, data=data, a=a, prev=prev, now=now)
        self.assertEqual(r["status"], "HOLD_PROVENANCE_OR_PACKET_INVALID", r)
        self.assertEqual(r["reason"], reason, r)
        self.assertFalse(r["deployment_authorized"])

    def test_01_genesis_structurally_ok_remains_unauthenticated(self):
        r = self.runcheck()
        self.assertEqual(r["status"], "STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED")
        self.assertEqual(r["generation"], 1)
        for f in ("candidate_producer_identity_attested",
                  "independent_anchor_authenticated",
                  "immutable_code_release_attested",
                  "runtime_execution_isolated", "no_order_capability_attested",
                  "canonical_ready_authorized", "paper_mutation_authorized",
                  "exchange_order_authorized", "deployment_authorized"):
            self.assertFalse(r[f])

    def test_02_sequential_second_fixture_ok(self):
        prev = self.runcheck()["receipt"]
        later = NOW + timedelta(seconds=30)
        data = packet(later)
        e = envelope(data, generation=2, previous=prev, at=later)
        r = self.runcheck(e=e, data=data, prev=prev, now=later)
        self.assertEqual(r["status"], "STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED")
        self.assertEqual(r["receipt"]["generation"], 2)
        self.assertFalse(r["deployment_authorized"])

    def test_03_missing_packet_holds(self):
        report = mod.inspect_handoff(self.e, None, self.a, None, now=NOW)
        self.assertEqual(report["status"], "HOLD_PROVENANCE_OR_PACKET_INVALID")
        self.assertEqual(report["reason"], "MISSING_PACKET")
        self.assertFalse(report["deployment_authorized"])

    def test_04_missing_envelope_holds(self):
        self.assertEqual(mod.inspect_handoff(None,self.data,self.a,None,now=NOW)["reason"],
                         "MISSING_ENVELOPE")

    def test_05_missing_anchor_holds(self):
        self.assertEqual(mod.inspect_handoff(self.e,self.data,None,None,now=NOW)["reason"],
                         "MISSING_INDEPENDENT_EXPECTATION")

    def test_06_corrupt_packet_detected(self):
        self.hold("PACKET_INVALID_JSON",data=b"{bad")

    def test_07_same_generation_replay_rejected(self):
        prev = self.runcheck()["receipt"]
        self.hold("REPLAY_ROLLBACK_OR_GENERATION_GAP", prev=prev)

    def test_08_generation_gap_rejected(self):
        prev=self.runcheck()["receipt"]
        later=NOW+timedelta(seconds=30)
        data=packet(later)
        e=envelope(data,generation=3,previous=prev,at=later)
        self.hold("REPLAY_ROLLBACK_OR_GENERATION_GAP",
                  e=e,data=data,prev=prev,now=later)

    def test_09_missing_predecessor_rejected(self):
        e=deepcopy(self.e)
        e["generation"]=2
        reseal(e)
        self.hold("MISSING_PREDECESSOR",e=e)

    def test_10_swapped_payload_digest_rejected(self):
        tampered=self.data.replace(b"ONEUSDT",b"BTCUSDT")
        self.hold("PACKET_DIGEST_MISMATCH",data=tampered)

    def test_11_forged_digest_without_receipt_update_rejected(self):
        e=deepcopy(self.e)
        e["packet_sha256"]="f"*64
        self.hold("PACKET_DIGEST_MISMATCH",e=e)

    def test_12_receipt_hash_corruption_rejected(self):
        e=deepcopy(self.e)
        e["receipt_sha256"]="f"*64
        self.hold("RECEIPT_CHAIN_HASH_MISMATCH",e=e)

    def test_13_source_mismatch_rejected(self):
        e=deepcopy(self.e)
        e["source_commit"]="b"*40
        reseal(e)
        self.hold("DECLARED_PROVENANCE_ANCHOR_MISMATCH",e=e)

    def test_14_uid_mismatch_rejected(self):
        e=deepcopy(self.e)
        e["producer_uid"]=1001
        reseal(e)
        self.hold("DECLARED_PROVENANCE_ANCHOR_MISMATCH",e=e)

    def test_15_root_uid_not_allowed(self):
        e=deepcopy(self.e)
        e["producer_uid"]=0
        reseal(e)
        self.hold("ROOT_OR_INVALID_PRODUCER_UID",e=e)

    def test_16_bool_generation_rejected(self):
        e=deepcopy(self.e)
        e["generation"]=True
        reseal(e)
        self.hold("GENERATION_INVALID",e=e)

    def test_17_unknown_boot_identity_rejected(self):
        e=deepcopy(self.e)
        e["boot_id"]="c"*32
        reseal(e)
        self.hold("DECLARED_PROVENANCE_ANCHOR_MISMATCH",e=e)

    def test_18_unknown_stream_rejected(self):
        e=deepcopy(self.e)
        e["stream_id"]="c"*32
        reseal(e)
        self.hold("DECLARED_PROVENANCE_ANCHOR_MISMATCH",e=e)

    def test_19_chain_link_tamper_rejected(self):
        prev=self.runcheck()["receipt"]
        later=NOW+timedelta(seconds=30);data=packet(later)
        e=envelope(data,generation=2,previous=prev,at=later)
        e["previous_receipt_sha256"]="f"*64;reseal(e)
        self.hold("CHAIN_LINK_MISMATCH",e=e,data=data,prev=prev,now=later)

    def test_20_reused_invocation_rejected(self):
        prev=self.runcheck()["receipt"]
        later=NOW+timedelta(seconds=30);data=packet(later)
        e=envelope(data,generation=2,previous=prev,at=later)
        e["invocation_id"]=prev["invocation_id"];reseal(e)
        self.hold("INVOCATION_REUSE",e=e,data=data,prev=prev,now=later)

    def test_21_nonmonotonic_evaluated_at_rejected(self):
        prev=self.runcheck()["receipt"]
        e=envelope(self.data,generation=2,previous=prev,at=NOW)
        self.hold("NON_MONOTONIC_EVALUATION",e=e,prev=prev)

    def test_22_previous_producer_identity_drift_rejected(self):
        prev=deepcopy(self.runcheck()["receipt"])
        prev["producer_uid"]=1001
        later=NOW+timedelta(seconds=30);data=packet(later)
        e=envelope(data,generation=2,previous=prev,at=later)
        self.hold("PREDECESSOR_IDENTITY_CHANGED",
                  e=e,data=data,prev=prev,now=later)

    def test_23_previous_receipt_missing_schema_rejected(self):
        prev=deepcopy(self.runcheck()["receipt"])
        del prev["stream_id"]
        later=NOW+timedelta(seconds=30);data=packet(later)
        e=envelope(data,generation=2,previous=prev,at=later)
        self.hold("PREVIOUS_RECEIPT_SCHEMA_INVALID",
                  e=e,data=data,prev=prev,now=later)

    def test_24_epoch_reset_requires_independent_approval(self):
        old=self.runcheck()["receipt"]
        new_anchor=anchor();new_anchor["expected_boot_id"]="9"*32
        e=deepcopy(self.e)
        e["boot_id"]="9"*32
        reseal(e)
        r=mod.inspect_handoff(e,self.data,new_anchor,old,now=NOW)
        self.assertEqual(r["reason"],"PREDECESSOR_IDENTITY_CHANGED")

    def test_25_no_auth_from_self_matching_fake_anchor(self):
        fake=anchor();fake["expected_producer_uid"]=997
        e=deepcopy(self.e);e["producer_uid"]=997;reseal(e)
        r=mod.inspect_handoff(e,self.data,fake,None,now=NOW)
        self.assertEqual(r["status"],"STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED")
        self.assertFalse(r["candidate_producer_identity_attested"])
        self.assertFalse(r["deployment_authorized"])

    def test_26_unknown_envelope_field_rejected(self):
        e=deepcopy(self.e);e["root_shell"]="true"
        self.hold("ENVELOPE_SCHEMA_MISMATCH",e=e)

    def test_27_anchor_bool_uid_rejected(self):
        a=anchor();a["expected_producer_uid"]=True
        self.hold("ANCHOR_UID_INVALID",a=a)

    def test_28_invalid_sha_rejected(self):
        e=deepcopy(self.e);e["source_commit"]="nothex"
        self.hold("SOURCE_COMMIT_INVALID",e=e)

    def test_29_packet_order_authority_rejected(self):
        p=json.loads(self.data);p["rows"][0]["live_order_change"]=True
        raw=json.dumps(p).encode()
        e=envelope(raw)
        self.hold("PACKET_ROW_MUTATION_FORBIDDEN",e=e,data=raw)

    def test_30_expired_packet_rejected(self):
        self.hold("PACKET_PACKET_STALE",now=NOW+timedelta(seconds=121))

    def test_31_generation_rollback_rejected(self):
        prev=self.runcheck()["receipt"]
        past=deepcopy(prev);past["generation"]=4
        self.hold("REPLAY_ROLLBACK_OR_GENERATION_GAP",prev=past)

    def test_32_genesis_hash_mismatch_rejected(self):
        e=deepcopy(self.e);e["previous_receipt_sha256"]="f"*64;reseal(e)
        self.hold("GENESIS_PREVIOUS_HASH_INVALID",e=e)

    def test_33_missing_prior_is_not_implicitly_recovered(self):
        later=NOW+timedelta(seconds=30);raw=packet(later)
        e=envelope(raw,generation=2,at=later)
        self.hold("MISSING_PREDECESSOR",e=e,data=raw,now=later)

    def test_35_entire_forged_self_matching_chain_still_not_trust(self):
        fake=anchor()
        fake["expected_source_commit"]="b"*40
        fake["expected_producer_uid"]=1001
        raw=packet()
        e=envelope(raw)
        e["source_commit"]="b"*40
        e["producer_uid"]=1001
        reseal(e)
        first=mod.inspect_handoff(e,raw,fake,None,now=NOW)
        self.assertEqual(first["status"],
                         "STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED")
        later=NOW+timedelta(seconds=30)
        raw2=packet(later)
        e2=envelope(raw2,generation=2,previous=first["receipt"],at=later)
        e2["source_commit"]="b"*40
        e2["producer_uid"]=1001
        reseal(e2)
        second=mod.inspect_handoff(e2,raw2,fake,first["receipt"],now=later)
        self.assertEqual(second["status"],
                         "STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED")
        self.assertFalse(second["independent_anchor_authenticated"])
        self.assertFalse(second["deployment_authorized"])

    def test_36_unknown_previous_receipt_hash_rejected(self):
        prev=self.runcheck()["receipt"]
        later=NOW+timedelta(seconds=30)
        raw=packet(later)
        e=envelope(raw,generation=2,previous=prev,at=later)
        prev=dict(prev)
        prev["receipt_sha256"]="f"*64
        self.hold("CHAIN_LINK_MISMATCH",e=e,data=raw,prev=prev,now=later)

    def test_37_envelope_packet_time_diverges(self):
        e=deepcopy(self.e)
        e["evaluated_at"]=(NOW+timedelta(seconds=1)).isoformat()
        reseal(e)
        self.hold("ENVELOPE_PACKET_TIMESTAMP_MISMATCH",e=e)

    def test_34_no_exec_or_io_paths_in_module(self):
        code=Path(mod.__file__).read_text()
        for forbidden in ("subprocess.run(", "subprocess.Popen(", "os.system(",
                          "open(", "Path.read_bytes(", "requests.get(",
                          "from screener_v33", "binance_client"):
            self.assertNotIn(forbidden,code)
        self.assertIn('raise SystemExit(4)',code)


if __name__ == "__main__":
    unittest.main()
