"""Hermetic negative controls for original L1/L2 native receipt observation."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_l1_l2_pattern_receipt_integrity_audit_v1.py"
SPEC = importlib.util.spec_from_file_location("original_l1_l2_receipt_audit", PATH)
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def rehash(row):
    row = dict(row)
    row.pop("receipt_id", None)
    row["receipt_id"] = hashlib.sha256(
        json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()
    return row


def fixture():
    labels = {name: {
        "pattern_status": "UNAVAILABLE", "direction": "BULLISH",
        "source_close_time": "2026-10-21T04:59:59Z",
        "confirmation_close_time": None,
    } for name in sorted(AUDIT.EXPECTED)}
    labels["DOUBLE_BOTTOM"]["pattern_status"] = "CONFIRMED"
    labels["DOUBLE_BOTTOM"]["confirmation_close_time"] = "2026-10-21T04:59:59Z"
    row = {
        "schema_version": "1.0.0",
        "model": "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
        "status": "PASS_NATIVE_PATTERN_LANE_WATCH_ONLY",
        "opportunity_id": "UO-MOCK", "generation_id": "UG-MOCK",
        "market_context_id": "MC-MOCK", "symbol": "TESTUSDT",
        "episode_index": 1, "market_data_as_of": "2026-10-21T05:00:00Z",
        "evaluated_at": "2026-10-21T05:01:00Z",
        "decision_authority": "NONE", "execution_effect": "NONE",
        "single_canonical_owner_preserved": True,
        "lanes": {lane: {"status": "PASS_OBSERVATIONAL"} for lane in ("FAST","MEDIUM","SWING")},
        "pattern_timeframes": {
            tf: {"closed_bar_cutoff": "2026-10-21T04:59:59Z", "patterns": labels}
            for tf in ("15m","1h","4h","1d")
        },
    }
    for flag in AUDIT.DENIED_FLAGS:
        row[flag] = False
    return rehash(row)


class ReceiptAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "native_pattern_lane_watch_receipts.jsonl"

    def run_audit(self, *rows):
        self.path.write_text("".join(json.dumps(x) + "\n" for x in rows))
        return AUDIT.audit_receipts([self.path])

    def test_one_valid_receipt_all_four_timeframes_and_fourteen_labels(self):
        x = self.run_audit(fixture())
        self.assertEqual(x["receipts"],1)
        self.assertEqual(x["labels_total"],14)
        self.assertEqual(x["labels_with_non_unavailable_evidence"],1)
        self.assertEqual(x["labels_with_confirmed_observations"],1)
        self.assertTrue(x["observational_only_not_qualified"])
        self.assertEqual(x["ready_paper_be_live_authority"],"NONE")

    def test_new_optional_v1_1_geometry_reason_and_old_v1_0_coexist(self):
        old = fixture()
        newest = fixture()
        newest["schema_version"] = "1.1.0"
        newest["generation_id"] = "UG-NEXT"
        for frame in newest["pattern_timeframes"].values():
            for entry in frame["patterns"].values():
                entry["status_reason"] = None
            frame["patterns"]["CUP_AND_HANDLE"]["status_reason"] = (
                "NO_CONFIRMED_ROUNDED_CUP_HANDLE_GEOMETRY"
            )
        result = self.run_audit(old, rehash(newest))
        self.assertEqual(result["receipts"], 2)
        self.assertEqual(result["distinct_generations"], 2)
        self.assertEqual(result["ready_paper_be_live_authority"], "NONE")

    def test_new_reason_invalid_or_missing_fails_closed_with_valid_signature(self):
        for reason in ("buy NOW", "TRADING_ACTION!", 23, "__MISSING__"):
            row = fixture()
            row["schema_version"] = "1.1.0"
            for frame in row["pattern_timeframes"].values():
                for item in frame["patterns"].values():
                    item["status_reason"] = None
                if reason == "__MISSING__":
                    del frame["patterns"]["CUP_AND_HANDLE"]["status_reason"]
                else:
                    frame["patterns"]["CUP_AND_HANDLE"]["status_reason"] = reason
            with self.assertRaisesRegex(ValueError,"GEOMETRY_REASON_NOT_SOURCE_CODE"):
                self.run_audit(rehash(row))

    def test_missing_15m_is_a_legitimate_partial_watch(self):
        x=fixture()
        del x["pattern_timeframes"]["15m"]
        r=self.run_audit(rehash(x))
        self.assertEqual(r["timeframe_counts"],{"1d":1,"1h":1,"4h":1})

    def test_tampered_receipt_sha_fails_even_if_values_parse(self):
        x=fixture()
        x["pattern_timeframes"]["4h"]["patterns"]["DOUBLE_BOTTOM"]["pattern_status"]="FAILED"
        with self.assertRaisesRegex(ValueError,"HASH_OR_DUPLICATE"):
            self.run_audit(x)

    def test_duplicate_same_receipt_across_archive_fails(self):
        x=fixture()
        with self.assertRaisesRegex(ValueError,"HASH_OR_DUPLICATE"):
            self.run_audit(x,x)

    def test_absent_pattern_label_or_forged_label_fails(self):
        for change in ("missing","forged"):
            x=fixture()
            if change=="missing":
                del x["pattern_timeframes"]["1d"]["patterns"]["SYMMETRICAL_PENNANT"]
            else:
                x["pattern_timeframes"]["1d"]["patterns"]["NEW_15TH_PATTERN"]={}
            with self.assertRaisesRegex(ValueError,"14_PATTERN_LABEL"):
                self.run_audit(rehash(x))

    def test_future_bar_and_future_confirmation_fail(self):
        x=fixture()
        x["pattern_timeframes"]["4h"]["closed_bar_cutoff"]="2026-10-21T05:00:01Z"
        with self.assertRaisesRegex(ValueError,"FUTURE_OR_MISSING"):
            self.run_audit(rehash(x))
        x=fixture()
        x["pattern_timeframes"]["4h"]["patterns"]["DOUBLE_BOTTOM"]["confirmation_close_time"]="2026-10-21T05:01:00Z"
        with self.assertRaisesRegex(ValueError,"CONFIRMATION_FROM_FUTURE"):
            self.run_audit(rehash(x))

    def test_future_source_close_or_malformed_state_fails(self):
        x=fixture()
        x["pattern_timeframes"]["4h"]["patterns"]["DOUBLE_BOTTOM"]["source_close_time"]="2026-10-21T05:00:01Z"
        with self.assertRaisesRegex(ValueError,"PATTERN_SOURCE_FROM_FUTURE"):
            self.run_audit(rehash(x))
        x=fixture()
        x["pattern_timeframes"]["4h"]["patterns"]["DOUBLE_BOTTOM"]["pattern_status"]="BUY_NOW"
        with self.assertRaisesRegex(ValueError,"BAD_PATTERN_STATE"):
            self.run_audit(rehash(x))

    def test_ready_or_paper_authority_cannot_be_hidden_by_valid_hash(self):
        for flag in ("ready_mutation","paper_mutation","be_mutation","live_order_change"):
            x=fixture()
            x[flag]=True
            with self.assertRaisesRegex(ValueError,"UNAUTHORIZED_RECEIPT"):
                self.run_audit(rehash(x))

    def test_source_time_and_identity_required(self):
        x=fixture()
        x["market_data_as_of"]="2026-10-21T05:03:00Z"
        with self.assertRaisesRegex(ValueError,"SOURCE_CHRONOLOGY_INVALID"):
            self.run_audit(rehash(x))
        x=fixture()
        x["generation_id"]="WRONG"
        with self.assertRaisesRegex(ValueError,"BAD_EXACT_LINEAGE"):
            self.run_audit(rehash(x))


if __name__ == "__main__":
    unittest.main()
