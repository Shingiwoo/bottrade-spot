"""Unit tests for read-only Sonar notification filter (presentation only)."""
from datetime import datetime, timezone
import unittest

from spot_v4_web.sonar_notification_filter import (
    FILTER_MODEL,
    build_notification_filter,
    evaluate_row,
)


def _row(symbol, *, score=60, state="BUILDING", pulse_count=1,
         flags=("SOURCE_OVERLAP",), last_seen="2026-12-29T05:00:00Z"):
    return {
        "symbol": symbol,
        "opportunity_id": "UO-" + symbol,
        "attention_score": score,
        "sonar_state": state,
        "sonar_pulse_count": pulse_count,
        "sonar_pulse_label": "x" + str(pulse_count),
        "evidence_flags": list(flags),
        "motion_lane": "UNCLASSIFIED",
        "features": {"change_1h_pct": 1.5, "change_24h_pct": 4.0},
        "last_seen_at": last_seen,
    }


class SonarNotificationFilterTest(unittest.TestCase):
    def test_first_pulse_with_confirmation_and_score_passes_tier_a(self):
        result = evaluate_row(_row("AAAUSDT", score=60, flags=["SOURCE_OVERLAP"]))
        self.assertTrue(result["passed"])
        self.assertEqual(result["tier"], "A")
        self.assertEqual(result["confirmation_flags"], ["SOURCE_OVERLAP"])

    def test_ignition_passes_with_window_alignment(self):
        result = evaluate_row(_row("BBBUSDT", score=10, state="IGNITION",
                                   flags=["WINDOW_ALIGNED_UP"]))
        self.assertTrue(result["passed"])
        self.assertEqual(result["tier"], "A")

    def test_repeat_pulse_rejected(self):
        result = evaluate_row(_row("CCCUSDT", pulse_count=2))
        self.assertFalse(result["passed"])
        self.assertIn("BUKAN_PULSE_PERTAMA", result["reasons"])

    def test_low_score_non_ignition_rejected(self):
        result = evaluate_row(_row("DDDUSDT", score=44, state="WATCH"))
        self.assertFalse(result["passed"])
        self.assertIn("STATE_BUKAN_IGNITION_DAN_SKOR_LT_45", result["reasons"])

    def test_missing_confirmation_rejected(self):
        result = evaluate_row(_row("EEEUSDT", flags=["VOLUME_ACCELERATION"]))
        self.assertFalse(result["passed"])
        self.assertIn("TANPA_SOURCE_OVERLAP_ATAU_WINDOW_ALIGNED_UP", result["reasons"])

    def test_penalty_flag_lowers_tier(self):
        result = evaluate_row(_row("FFFUSDT", flags=["SOURCE_OVERLAP", "VOLUME_ACCELERATION"]))
        self.assertTrue(result["passed"])
        self.assertEqual(result["tier"], "B")
        self.assertEqual(result["penalty_flags"], ["VOLUME_ACCELERATION"])

    def test_max_three_per_wib_day_sorted_by_tier_then_score(self):
        rows = [
            _row("LOWUSDT", score=50),
            _row("HIGHUSDT", score=80),
            _row("MIDUSDT", score=65, flags=["SOURCE_OVERLAP", "TAKER_BUY_DOMINANT"]),
            _row("TOPUSDT", score=70),
            _row("NEXTUSDT", score=60),
        ]
        source = {"evaluated_at": "2026-12-29T05:00:00Z", "rows": rows}
        payload = build_notification_filter(
            source, now_utc=datetime(2026, 12, 29, 5, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(payload["model"], FILTER_MODEL)
        self.assertEqual(payload["counts"]["eligible"], 5)
        self.assertEqual(payload["counts"]["returned"], 3)
        self.assertEqual(payload["counts"]["capped_per_day"], 2)
        symbols = [c["symbol"] for c in payload["candidates"]]
        # Tier A sorted by score first; tier B (MID has penalty flag) is last.
        self.assertEqual(symbols, ["HIGHUSDT", "TOPUSDT", "NEXTUSDT"])
        self.assertEqual([c["rank"] for c in payload["candidates"]], [1, 2, 3])

    def test_daily_cap_resets_per_wib_day(self):
        rows = [
            _row("A1USDT", score=90, last_seen="2026-12-29T05:00:00Z"),
            _row("A2USDT", score=90, last_seen="2026-12-29T05:00:00Z"),
            _row("A3USDT", score=90, last_seen="2026-12-29T05:00:00Z"),
            _row("A4USDT", score=90, last_seen="2026-12-29T05:00:00Z"),
            _row("B1USDT", score=90, last_seen="2026-12-28T10:00:00Z"),  # 28 Dec 17:00 WIB
        ]
        payload = build_notification_filter(
            {"evaluated_at": "2026-12-29T05:00:00Z", "rows": rows},
            now_utc=datetime(2026, 12, 29, 5, 0, tzinfo=timezone.utc),
        )
        returned = {c["symbol"] for c in payload["candidates"]}
        self.assertEqual(len(payload["candidates"]), 4)
        self.assertIn("B1USDT", returned)

    def test_authority_and_preferred_window_flags(self):
        payload = build_notification_filter(
            {"evaluated_at": "2026-12-29T05:00:00Z", "rows": []},
            now_utc=datetime(2026, 12, 29, 20, 0, tzinfo=timezone.utc),  # 03 WIB
        )
        self.assertEqual(payload["decision_authority"], "NONE")
        self.assertEqual(payload["execution_effect"], "NONE")
        self.assertFalse(payload["in_preferred_window"])
        self.assertEqual(payload["evaluated_hour_wib"], 3)
        payload_day = build_notification_filter(
            {"evaluated_at": "2026-12-29T05:00:00Z", "rows": []},
            now_utc=datetime(2026, 12, 29, 5, 0, tzinfo=timezone.utc),  # 12 WIB
        )
        self.assertTrue(payload_day["in_preferred_window"])

    def test_filter_route_declared_before_symbol_wildcard(self):
        from pathlib import Path
        text = Path(__file__).resolve().parents[1].joinpath("spot_v4_web/app.py").read_text(encoding="utf-8")
        filter_pos = text.index('@app.get("/api/v2/sonar/notification-filter")')
        symbol_pos = text.index('@app.get("/api/v2/sonar/{symbol}")')
        self.assertLess(filter_pos, symbol_pos)


if __name__ == "__main__":
    unittest.main()
