"""Regression for misleading Sonar current_price source selection.

Tests are isolated from READY, PAPER, Telegram and live orders.
"""
import unittest
from datetime import datetime, timezone
from screener_v33.spot_v4.unified_attention_sonar_v1 import (
    _current_market_price,
    build_snapshot,
)

NOW = "2026-10-09T06:20:20Z"

def sources():
    return {
        "opportunity_id": "UO-CTSI-PRICING",
        "symbol": "CTSIUSDT",
        "source_provenance": [
            {"source":"PURE_BS", "price":0.03134, "observed_at":"2026-10-09T06:20:07Z"},
            {"source":"FAST_STRENGTH", "price":0.03702, "observed_at":"2026-10-09T06:20:15Z"},
        ],
    }

def micro(price=0.037, stamp="2026-10-09T06:20:19Z"):
    return {"symbol": "CTSIUSDT", "price": price, "observed_at": stamp}

class PriceProvenanceTests(unittest.TestCase):
    def test_fresh_micro_price_beats_pure_bs_reference(self):
        price, src, d = _current_market_price(sources(), micro(), observed_at=NOW)
        self.assertEqual(price, 0.037)
        self.assertEqual(src, "MICRO_SONAR_BINANCE_SPOT_1M")
        self.assertEqual(d["legacy_source"], "PURE_BS")
        self.assertTrue(d["source_price_conflict"])
        self.assertEqual(d["status"], "FRESH_MARKET_PRICE")

    def test_fresh_strength_beats_recent_pure_bs_without_micro(self):
        p, src, d = _current_market_price(sources(), None, observed_at=NOW)
        self.assertEqual(p, 0.03702)
        self.assertEqual(src, "FAST_STRENGTH")
        self.assertTrue(d["source_price_conflict"])

    def test_stale_micro_never_rewrites_price(self):
        p, src, d = _current_market_price(
            sources(), micro(0.041, "2026-10-09T06:11:00Z"), observed_at=NOW,
        )
        self.assertEqual((p, src), (0.03702, "FAST_STRENGTH"))

    def test_future_micro_is_not_trusted(self):
        p, src, d = _current_market_price(
            sources(), micro(0.041, "2026-10-09T06:21:00Z"), observed_at=NOW,
        )
        self.assertEqual((p, src), (0.03702, "FAST_STRENGTH"))

    def test_invalid_micro_does_not_pass(self):
        for invalid in (0, -1, float("nan"), float("inf")):
            with self.subTest(invalid=invalid):
                p, src, d = _current_market_price(sources(), micro(invalid), observed_at=NOW)
                self.assertEqual((p, src), (0.03702, "FAST_STRENGTH"))

    def test_no_timestamps_preserves_legacy_with_unverified_flag(self):
        row = {"source_provenance": [{"source":"PURE_BS","price":0.03134}]}
        p, src, d = _current_market_price(row, None, observed_at=NOW)
        self.assertEqual((p,src),(0.03134,"PURE_BS"))
        self.assertEqual(d["status"],"REFERENCE_PRICE_NOT_MARKET_VERIFIED")

    def test_only_pure_bs_recent_is_still_not_market_verified(self):
        row = {"source_provenance": [{"source":"PURE_BS","price":0.03134,"observed_at":NOW}]}
        p, src, d = _current_market_price(row, None, observed_at=NOW)
        self.assertEqual(p,0.03134)
        self.assertEqual(d["status"],"REFERENCE_PRICE_NOT_MARKET_VERIFIED")

    def test_snapshot_publishes_correct_price_without_buy_authority(self):
        now = datetime(2026,10,9,6,20,20,tzinfo=timezone.utc)
        snapshot, state, raw_events, pulse_events = build_snapshot(
            {"opportunities":[sources()]},
            micro_sonar_payload={
                "evaluated_at":NOW,
                "rows":[micro()]
            },
            now=now,
        )
        row = next(x for x in snapshot["rows"] if x["symbol"]=="CTSIUSDT")
        self.assertEqual(row["current_price"],0.037)
        self.assertTrue(row["price_diagnostics"]["source_price_conflict"])
        self.assertEqual(row["decision_authority"],"NONE")
        self.assertFalse(row["paper_mutation"])
        self.assertFalse(row["live_order_change"])

if __name__ == "__main__":
    unittest.main()
