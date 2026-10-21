"""L2 diagnostic provenance is causal, versioned and never trading authority."""
import copy
from datetime import datetime, timezone
import hashlib
from importlib.util import spec_from_file_location, module_from_spec
import json
from pathlib import Path
import unittest

from screener_v33.spot_v4.native_pattern_lane_watch_source_v1 import (
    build_native_pattern_lane_watch_source_v1 as build,
    _verified_source_geometry_reason,
)

L4 = Path(__file__).resolve().with_name("test_spot_v4_l4_three_lane_pattern_confluence_watch_v1.py")
SPEC = spec_from_file_location("l4_fixture_l2_reason", L4)
MODULE = module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

ASOF="2026-10-12T01:00:00Z"
NOW="2026-10-12T01:00:08Z"


def sample():
    opp={"symbol":"TESTUSDT","opportunity_id":"UO-123","episode_index":3}
    mc={"model":"SPOT_V4_UNIFIED_MARKET_CONTEXT_V1","symbol":"TESTUSDT",
        "opportunity_id":"UO-123","market_context_id":"MC-123","market_data_as_of":ASOF}
    phase={"model":"SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
           "symbol":"TESTUSDT","opportunity_id":"UO-123",
           "market_context_id":"MC-123","market_data_as_of":NOW}
    gen={"model":"SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
         "symbol":"TESTUSDT","opportunity_id":"UO-123",
         "market_context_id":"MC-123","generation_alive":True,
         "generation":{"generation_id":"UG-123","status":"ACTIVE_RESEARCH"}}
    native=MODULE.packet()
    native["decision_authority"]="NONE"
    native["ready_mutation"]=False
    return {"opportunity":opp,"market_context":mc,"phase3":phase,
            "generation":gen,"native_htf":native,"fast_15m":None,
            "evaluated_at":NOW}


def signed(row):
    copy_row=dict(row)
    expected=copy_row.pop("receipt_id")
    actual=hashlib.sha256(json.dumps(copy_row,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()
    return expected==actual


class NativeReasonProjectionTests(unittest.TestCase):

    def test_source_exact_l2_reasons_per_htf_only(self):
        inp=sample()
        original=copy.deepcopy(inp)
        expected={
            "SYMMETRICAL_PENNANT":"NO_CONFIRMED_SYMMETRICAL_GEOMETRY",
            "CUP_AND_HANDLE":"NO_CONFIRMED_ROUNDED_CUP_HANDLE_GEOMETRY",
        }
        for tf in ("1h","4h","1d"):
            for label,reason in expected.items():
                inp["native_htf"]["timeframes"][tf]["pattern_evidence"][label][
                    "status_reason"]=reason
        before=copy.deepcopy(inp)
        receipt=build(**inp)
        self.assertEqual(receipt["status"],"PASS_NATIVE_PATTERN_LANE_WATCH_ONLY")
        self.assertEqual(receipt["schema_version"],"1.1.0")
        self.assertEqual(set(receipt["pattern_timeframes"]),{"1h","4h","1d"})
        for tf in ("1h","4h","1d"):
            patterns=receipt["pattern_timeframes"][tf]["patterns"]
            self.assertEqual(len(patterns),14)
            for label,reason in expected.items():
                self.assertEqual(patterns[label]["status_reason"],reason)
                self.assertEqual(patterns[label]["pattern_status"],"UNAVAILABLE")
            self.assertIsNone(patterns["DOUBLE_BOTTOM"]["status_reason"])
        self.assertEqual(inp,before)
        self.assertNotEqual(inp,original)
        self.assertTrue(signed(receipt))
        self.assertEqual(receipt["decision_authority"],"NONE")
        self.assertFalse(receipt["canonical_ready_authorized"])
        for key in ("ready_mutation","paper_mutation","telegram_mutation",
                    "be_mutation","live_order_change"):
            self.assertIs(receipt[key],False)

    def test_real_causal_15m_projection_keeps_source_reason_separate(self):
        inp=sample()
        frame=copy.deepcopy(inp["native_htf"]["timeframes"]["1h"])
        frame["closed_bar_cutoff"]="2026-10-12T00:45:00Z"
        for row in frame["pattern_evidence"].values():
            row["timeframe"]="15m"
            row["source_close_time"]="2026-10-12T00:45:00Z"
            if row["confirmation_close_time"]:
                row["confirmation_close_time"]="2026-10-12T00:45:00Z"
        frame["pattern_evidence"]["SYMMETRICAL_PENNANT"]["status_reason"]="NO_CONFIRMED_SYMMETRICAL_GEOMETRY"
        inp["fast_15m"]={
            "model":"SPOT_V4_FAST_15M_PATTERN_EVIDENCE_V1",
            "status":"PASS_FAST_15M_WATCH_ONLY",
            "symbol":"TESTUSDT","opportunity_id":"UO-123",
            "market_context_id":"MC-123","episode_index":3,
            "market_data_as_of":ASOF,"snapshot":frame,
            "causal_boundary_verified":True,"decision_authority":"NONE",
            "execution_effect":"NONE","ready_mutation":False,
            "paper_mutation":False,"telegram_mutation":False,
            "be_mutation":False,"live_order_change":False,
        }
        out=build(**inp)
        self.assertEqual(out["status"],"PASS_NATIVE_PATTERN_LANE_WATCH_ONLY")
        self.assertEqual(out["pattern_timeframes"]["15m"]["patterns"][
            "SYMMETRICAL_PENNANT"]["status_reason"],
            "NO_CONFIRMED_SYMMETRICAL_GEOMETRY")
        self.assertTrue(signed(out))
        self.assertFalse(out["canonical_ready_authorized"])
        inp["fast_15m"]["episode_index"]=4
        out=build(**inp)
        self.assertNotIn("15m",out["pattern_timeframes"])
        self.assertEqual(out["lanes"]["FAST"]["status"],"PARTIAL")

    def test_future_native_timeframe_cannot_export_reasons(self):
        inp=sample()
        tf=inp["native_htf"]["timeframes"]["1d"]
        tf["closed_bar_cutoff"]="2026-10-14T00:00:00Z"
        tf["pattern_evidence"]["CUP_AND_HANDLE"]["status_reason"]="NO_CONFIRMED_ROUNDED_CUP_HANDLE_GEOMETRY"
        out=build(**inp)
        self.assertNotIn("1d",out["pattern_timeframes"])
        self.assertEqual(out["lanes"]["SWING"]["status"],"PARTIAL")
        self.assertFalse(out["canonical_ready_authorized"])

    def test_reason_must_be_bounded_source_code_not_text_or_fake_trade(self):
        valid={"causal_boundary_verified":True,
               "source_close_time":"2026-10-12T00:00:00Z"}
        cutoff="2026-10-12T00:00:00Z"
        for bad in (None,"","buy NOW","BUY!", "a"*97,12,{},["BUY"],
                    "lower_case","B"*97):
            self.assertIsNone(_verified_source_geometry_reason(
                dict(valid,status_reason=bad), cutoff))
        self.assertEqual(_verified_source_geometry_reason(
            dict(valid,status_reason="CUP_HANDLE_RIM_UNBROKEN"), cutoff),
            "CUP_HANDLE_RIM_UNBROKEN")
        self.assertIsNone(_verified_source_geometry_reason(
            dict(valid,status_reason="CUP_HANDLE_RIM_UNBROKEN",
                 source_close_time="2026-10-12T00:01:00Z"), cutoff))
        self.assertIsNone(_verified_source_geometry_reason(
            dict(valid,status_reason="CUP_HANDLE_RIM_UNBROKEN",
                 causal_boundary_verified=False), cutoff))
        inp=sample()
        inp["native_htf"]["timeframes"]["4h"]["pattern_evidence"][
            "SYMMETRICAL_PENNANT"]["status_reason"]="BUY NOW"
        out=build(**inp)
        self.assertIsNone(out["pattern_timeframes"]["4h"]["patterns"][
            "SYMMETRICAL_PENNANT"]["status_reason"])
        self.assertTrue(signed(out))

    def test_unqualified_generation_never_exposes_reason_or_promotes(self):
        inp=sample()
        inp["generation"]["generation_alive"]=False
        inp["native_htf"]["timeframes"]["4h"]["pattern_evidence"][
            "CUP_AND_HANDLE"]["status_reason"]="NO_CONFIRMED_ROUNDED_CUP_HANDLE_GEOMETRY"
        out=build(**inp)
        self.assertEqual(out["reason"],"CURRENT_GENERATION_MISSING")
        self.assertEqual(out["pattern_timeframes"],{})
        self.assertTrue(signed(out))
        self.assertIs(out["ready_mutation"],False)


if __name__=="__main__":
    unittest.main()
