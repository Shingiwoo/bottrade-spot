"""Validity fields for read-only SnR Alerts panel (stdlib only)."""
import json
from pathlib import Path
import tempfile
import unittest

from spot_v4_web.snr_alerts_panel import build_snr_alerts_panel


def _alert(aid, status, created, resolved=None):
    return {
        "alert_id": aid,
        "symbol": "BTCUSDT",
        "timeframe": "15m",
        "direction": "UP",
        "arrow": "▲",
        "label": "BREAKOUT",
        "bar_open_time": "2026-12-28T00:00:00Z",
        "bar_open_time_ms": 1798416000000,
        "signal_close": 100.0,
        "entry_price": 100.0,
        "cur_upper_tl": 99.0,
        "cur_lower_tl": 101.0,
        "status": status,
        "mfe_pct": 0.0,
        "mae_pct": 0.0,
        "bars_evaluated": 1,
        "max_bars": 24,
        "profit_pct": 3.0,
        "false_pct": 2.0,
        "telegram_sent": False,
        "created_at": created,
        "resolved_at": resolved,
    }


class SnrAlertsPanelValidityTest(unittest.TestCase):
    def _build(self, alerts):
        tmp = Path(tempfile.mkdtemp())
        total = len(alerts)
        profit = sum(1 for a in alerts if a["status"] == "PROFIT_VALID")
        false = sum(1 for a in alerts if a["status"] == "FALSE_SIGNAL")
        summary = {
            "generated_at": "2026-12-29T00:00:00Z",
            "status": "OK",
            "fixed_symbols": ["BTCUSDT"],
            "timeframes": ["15m"],
            "thresholds": {"profit_pct": 3.0, "false_pct": 2.0, "max_bars": 24},
            "alerts": alerts,
            "stats": {"overall": {
                "total_signals": total,
                "profit_valid": profit,
                "profit_valid_pct": round(profit / total * 100.0, 2) if total else 0.0,
                "false_signal": false,
                "false_signal_pct": round(false / total * 100.0, 2) if total else 0.0,
                "expired_flat": sum(1 for a in alerts if a["status"] == "EXPIRED_FLAT"),
                "tracking": sum(1 for a in alerts if a["status"] == "TRACKING"),
                "resolved": total - sum(1 for a in alerts if a["status"] == "TRACKING"),
            }},
            "last_cycle": {},
        }
        (tmp / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        return build_snr_alerts_panel(tmp)

    def test_decided_percentages_exclude_expired_and_tracking(self):
        payload = self._build([
            _alert("a1", "PROFIT_VALID", "2026-12-28T00:15:00Z", "2026-12-28T01:00:00Z"),
            _alert("a2", "FALSE_SIGNAL", "2026-12-28T00:15:00Z", "2026-12-28T00:30:00Z"),
            _alert("a3", "EXPIRED_FLAT", "2026-12-28T00:15:00Z", "2026-12-28T02:00:00Z"),
            _alert("a4", "TRACKING", "2026-12-28T03:00:00Z"),
        ])
        overall = payload["stats"]["overall"]
        self.assertEqual(overall["total_signals"], 4)
        self.assertEqual(overall["profit_valid"], 1)
        self.assertEqual(overall["false_signal"], 1)
        self.assertEqual(overall["decided"], 2)
        self.assertEqual(overall["profit_valid_decided_pct"], 50.0)
        self.assertEqual(overall["false_signal_decided_pct"], 50.0)

    def test_decided_zero_when_nothing_resolved(self):
        payload = self._build([_alert("a1", "TRACKING", "2026-12-28T00:15:00Z")])
        overall = payload["stats"]["overall"]
        self.assertEqual(overall["decided"], 0)
        self.assertEqual(overall["profit_valid_decided_pct"], 0.0)

    def test_data_changed_at_uses_latest_created_or_resolved(self):
        payload = self._build([
            _alert("a1", "PROFIT_VALID", "2026-12-28T00:15:00Z", "2026-12-28T01:00:00Z"),
            _alert("a2", "TRACKING", "2026-12-28T03:00:00Z"),
        ])
        self.assertEqual(payload["data_changed_at"], "2026-12-28T03:00:00Z")
        self.assertNotEqual(payload["data_changed_at"], payload["source_generated_at"])

    def test_empty_payload_has_data_changed_at_none(self):
        payload = build_snr_alerts_panel(Path(tempfile.mkdtemp()))
        self.assertIsNone(payload["data_changed_at"])

    def test_ui_times_use_wib(self):
        static = Path(__file__).resolve().parents[1] / "spot_v4_web" / "static"
        html = (static / "snr-alerts.html").read_text(encoding="utf-8")
        js = (static / "snr-alerts.js").read_text(encoding="utf-8")
        self.assertIn("Bar Close (WIB)", html)
        self.assertNotIn("Bar Close (UTC)", html)
        self.assertIn('+ " WIB"', js)
        self.assertNotIn('+ " UTC"', js)
        self.assertIn("7 * 3600 * 1000", js)


if __name__ == "__main__":
    unittest.main()
