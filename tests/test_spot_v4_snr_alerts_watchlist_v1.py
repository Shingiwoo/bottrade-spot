"""SnR alerts watchlist add/remove controls (max 20 coins)."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from spot_v4_web.snr_alerts_panel import build_snr_alerts_panel
from spot_v4_web.snr_watchlist import (
    MAX_SYMBOLS,
    WatchlistError,
    read_watchlist,
    update_watchlist,
)

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "spot_v4_web/static"
TEN = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
    "SUIUSDT", "ZECUSDT", "STRKUSDT", "DOGEUSDT", "PEPEUSDT",
]


def make_root(symbols=None):
    root = Path(tempfile.mkdtemp())
    payload = {
        "model": "TEST",
        "symbols": list(symbols if symbols is not None else TEN),
        "timeframes": ["15m", "1h", "4h", "1d"],
        "telegram_enabled": False,
    }
    (root / "config.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.chmod(root / "config.json", 0o640)
    return root


class SnrWatchlistTest(unittest.TestCase):
    def test_read_watchlist_lists_config_symbols(self):
        root = make_root()
        payload = read_watchlist(root)
        self.assertEqual(payload["symbols"], TEN)
        self.assertEqual(payload["max_symbols"], 20)

    def test_add_and_remove_symbol(self):
        root = make_root()
        added = update_watchlist("add", "adausdt", root)
        self.assertIn("ADAUSDT", added["symbols"])
        self.assertEqual(added["count"], 11)
        removed = update_watchlist("remove", "ADAUSDT", root)
        self.assertNotIn("ADAUSDT", removed["symbols"])
        self.assertEqual(removed["symbols"], TEN)
        raw = json.loads((root / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(raw["symbols"], TEN)
        self.assertEqual(raw["timeframes"], ["15m", "1h", "4h", "1d"])

    def test_max_total_twenty(self):
        root = make_root(TEN + [f"TEST{i}USDT" for i in range(10)])
        self.assertEqual(len(read_watchlist(root)["symbols"]), MAX_SYMBOLS)
        with self.assertRaises(WatchlistError) as ctx:
            update_watchlist("add", "EXTRAUSDT", root)
        self.assertEqual(ctx.exception.code, "LIMIT_REACHED")

    def test_rejects_bad_input(self):
        root = make_root()
        with self.assertRaises(WatchlistError) as ctx:
            update_watchlist("add", "btc", root)
        self.assertEqual(ctx.exception.code, "FORMAT_TIDAK_VALID")
        with self.assertRaises(WatchlistError) as ctx:
            update_watchlist("add", "BTCUSDT", root)
        self.assertEqual(ctx.exception.code, "ALREADY_EXISTS")
        with self.assertRaises(WatchlistError) as ctx:
            update_watchlist("remove", "NOPEUSDT", root)
        self.assertEqual(ctx.exception.code, "NOT_FOUND")
        with self.assertRaises(WatchlistError) as ctx:
            update_watchlist("remove", "BTCUSDT", make_root(["BTCUSDT"]))
        self.assertEqual(ctx.exception.code, "MIN_REQUIRED")
        with self.assertRaises(WatchlistError) as ctx:
            update_watchlist("drop", "BTCUSDT", root)
        self.assertEqual(ctx.exception.code, "ACTION_INVALID")

    def test_config_permissions_preserved(self):
        root = make_root()
        path = root / "config.json"
        before = path.stat()
        update_watchlist("add", "ADAUSDT", root)
        after = path.stat()
        self.assertEqual(after.st_uid, before.st_uid)
        self.assertEqual(after.st_gid, before.st_gid)
        self.assertEqual(after.st_mode & 0o777, before.st_mode & 0o777)

    def test_panel_exposes_watchlist_metadata(self):
        root = make_root()
        summary = {
            "status": "OK",
            "generated_at": "2026-12-29T00:00:00Z",
            "fixed_symbols": TEN,
            "extra_tracking_symbols": [],
            "timeframes": ["15m", "1h", "4h", "1d"],
            "thresholds": {"profit_pct": 3.0, "false_pct": 2.0, "max_bars": 24},
            "stats": {"overall": {}},
            "alerts": [],
        }
        (root / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        update_watchlist("add", "ADAUSDT", root)
        panel = build_snr_alerts_panel(root)
        self.assertEqual(panel["config_symbols"], TEN + ["ADAUSDT"])
        self.assertEqual(panel["watchlist_max_symbols"], 20)
        self.assertIn("ADAUSDT", panel["symbols"])

    def test_public_post_allowed_in_middleware(self):
        app_src = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
        self.assertIn("path == \"/api/snr-alerts/watchlist\" and request.method == \"POST\"", app_src)

    def test_static_controls_present(self):
        html = (STATIC / "snr-alerts.html").read_text(encoding="utf-8")
        js = (STATIC / "snr-alerts.js").read_text(encoding="utf-8")
        css = (STATIC / "snr-alerts.css").read_text(encoding="utf-8")
        self.assertIn('id="snrWatchForm"', html)
        self.assertIn('id="snrWatchInput"', html)
        self.assertIn('id="snrWatchCount"', html)
        self.assertIn("maksimal 20 koin", html)
        self.assertIn("/api/snr-alerts/watchlist", js)
        self.assertIn("snr-chip-remove", js)
        self.assertIn("snr-chip-remove", css)


if __name__ == "__main__":
    unittest.main()
