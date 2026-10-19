"""Operator manual fallback: SHA-attested calendar is never M1 authority."""
from __future__ import annotations

from datetime import UTC,datetime,timedelta
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from screener_v33.spot_v4.macro_m9b_manual_fallback_v1 import (
    load_operator_calendar,ManualFallbackError,
)

W="2026-10-19/2026-10-25"
T=datetime(2026,10,19,1,tzinfo=UTC)


def one():
    return [{
        "event_id":"M-EVENT-1",
        "event_name":"NAHB Housing Market Index October",
        "event_category":"HOUSING",
        "importance":"UNASSESSED",
        "source_schedule":"https://www.nahb.org/official-release-schedule",
        "scheduled_at_utc":"2026-10-19T14:00:00Z",
        "release_time_wib":"2026-10-19T21:00:00+07:00",
        "schedule_as_of":"2026-10-19T00:00:00Z",
        "retrieved_at":"2026-10-19T00:00:00Z",
        "verification_status":"PARTIAL",
        "consensus":None,
        "source_consensus":None,
        "approval_status":"DISCOVERED_NOT_M9E_APPROVED",
    }]


def prepared(root:Path,*,week=W,rows=None,stamp="2026-10-19T00:00:00Z"):
    folder=root/"automation"/"manual_inputs"
    folder.mkdir(parents=True,exist_ok=True)
    r=one() if rows is None else rows
    raw=(json.dumps(r,sort_keys=True)+"\n").encode()
    name="w43_m9b_calendar_operator_v2_20261019.json"
    receipt_name=name.replace(".json",".receipt.json")
    (folder/name).write_bytes(raw)
    receipt={
        "schema":"SPOT_V4_W43_MANUAL_FALLBACK_SOURCE_V2",
        "week_id":week,
        "created_at_utc":stamp,
        "calendar_input":name,
        "input_sha256":sha256(raw).hexdigest(),
        "events":len(r),
        "consensus_exact_as_of_unverified":True,
        "baseline_published":False,
        "canonical_source_packet_published":False,
        "manual_input_activation":False,
        "full_calendar_verified":False,
        "actual_values_available":False,
    }
    (folder/receipt_name).write_text(json.dumps(receipt))
    return folder/name,folder/receipt_name


class ManualFallbackTests(unittest.TestCase):
    def test_same_week_sha_attested_keeps_partial_readiness(self):
        with TemporaryDirectory() as tmp:
            f,_=prepared(Path(tmp))
            d=load_operator_calendar(state_root=tmp,week_id=W,as_of=T)
            self.assertEqual(d["status"],"MANUAL_CALENDAR_ACCEPTED_SOURCE_ONLY")
            self.assertEqual(d["source_input_sha256"],sha256(f.read_bytes()).hexdigest())
            self.assertEqual(d["event_count"],1)
            self.assertEqual(d["m9b_gate_without_other_sources"],"WAIT_SOURCE")
            self.assertFalse(d["m1_baseline_published"])
            self.assertEqual(d["decision_authority"],"NONE")

    def test_missing_receipt_stays_wait(self):
        with TemporaryDirectory() as tmp:
            out=load_operator_calendar(state_root=tmp,week_id=W,as_of=T)
            self.assertEqual(out["status"],"WAIT_MANUAL_SOURCE")

    def test_wrong_week_is_not_admitted(self):
        with TemporaryDirectory() as tmp:
            prepared(Path(tmp),week="2026-10-12/2026-10-18")
            out=load_operator_calendar(state_root=tmp,week_id=W,as_of=T)
            self.assertEqual(out["status"],"WAIT_MANUAL_SOURCE")

    def test_tampered_input_blocked(self):
        with TemporaryDirectory() as tmp:
            f,_=prepared(Path(tmp))
            f.write_bytes(f.read_bytes()+b" ")
            with self.assertRaisesRegex(ManualFallbackError,"SHA256_MISMATCH"):
                load_operator_calendar(state_root=tmp,week_id=W,as_of=T)

    def test_symlink_file_blocked(self):
        with TemporaryDirectory() as tmp:
            f,_=prepared(Path(tmp))
            real=f.with_name("owned-real.json")
            f.rename(real)
            f.symlink_to(real)
            with self.assertRaisesRegex(ManualFallbackError,"SYMLINK"):
                load_operator_calendar(state_root=tmp,week_id=W,as_of=T)

    def test_future_receipt_blocked(self):
        with TemporaryDirectory() as tmp:
            prepared(Path(tmp),stamp="2026-10-20T00:00:00Z")
            with self.assertRaisesRegex(ManualFallbackError,"FUTURE_SOURCE"):
                load_operator_calendar(state_root=tmp,week_id=W,as_of=T)

    def test_fake_ready_receipt_blocked(self):
        with TemporaryDirectory() as tmp:
            _,p=prepared(Path(tmp))
            d=json.loads(p.read_text());d["baseline_published"]=True
            p.write_text(json.dumps(d))
            with self.assertRaisesRegex(ManualFallbackError,"PRETENDS_TO_PUBLISH"):
                load_operator_calendar(state_root=tmp,week_id=W,as_of=T)

    def test_unverified_consensus_does_not_enter_m9b(self):
        with TemporaryDirectory() as tmp:
            bad=one();bad[0]["consensus"]=30
            prepared(Path(tmp),rows=bad)
            with self.assertRaisesRegex(ManualFallbackError,"UNVERIFIED_NUMERIC"):
                load_operator_calendar(state_root=tmp,week_id=W,as_of=T)

    def test_duplicate_calendar_fails_original_m9b(self):
        with TemporaryDirectory() as tmp:
            prepared(Path(tmp),rows=one()*2)
            with self.assertRaisesRegex(ManualFallbackError,"ORIGINAL_M9B_VALIDATION_FAILED"):
                load_operator_calendar(state_root=tmp,week_id=W,as_of=T)


if __name__=="__main__":
    unittest.main()
