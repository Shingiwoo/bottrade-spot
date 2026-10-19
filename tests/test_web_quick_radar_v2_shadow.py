"""Bounded regression of P8 Quick Radar V2 (no trading authority, no network)."""
import unittest
import json
import tempfile
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch

from spot_v4_web.quick_radar_v2_shadow import (
    QuickRadarUnavailable, _closed, _buyer, _rs, _market,
    build_dual_radar, symbols_from_input, _CACHE
)

TF_MS = {"5m": 300000, "15m": 900000, "1h": 3600000, "4h": 14400000}
NOW = 1800000000000  # deterministic synthetic evaluation time


def kline(t, tf, price, q=1000, buyer=0.58, high=None, low=None):
    interval = TF_MS[tf]
    return {
        "open_time_ms": t, "close_time_ms": t + interval - 1,
        "open": price, "high": high or price*1.001,
        "low": low or price*0.999, "close": price,
        "quote_volume": q, "taker_buy_quote_volume": q*buyer
    }


def make_bars(symbol, tf, *, now=NOW):
    duration = TF_MS[tf]
    latest_open = (now // duration - 1) * duration
    base = 100 if symbol == "BTCUSDT" else 1
    bars = []
    for i in range(120):
        ts = latest_open - (119 - i)*duration
        price = base * (1 + (i/119)*0.003)
        bars.append(kline(ts, tf, price))
    return bars


class FakeSpotCache:
    def __init__(self, future=False):
        self.future = future
        self.calls = []

    def snapshot(self, symbol, *, interval, limit):
        self.calls.append((symbol, interval, limit))
        bars = make_bars(symbol, interval)
        if self.future:
            duration = TF_MS[interval]
            ts = (NOW // duration) * duration
            bars.append(kline(ts, interval, 99999, 1_000_000, 1))
        return {"candles": bars}


class QuickRadarV2Tests(unittest.TestCase):
    def setUp(self):
        _CACHE.update(key=None, at=0.0, value=None)

    def test_operator_symbols_normalized(self):
        self.assertEqual(symbols_from_input("alt, osmo/usdt, SENTUSDT"), (
            "ALTUSDT", "OSMOUSDT", "SENTUSDT"))

    def test_input_rejects_duplicate_coin(self):
        with self.assertRaises(QuickRadarUnavailable):
            symbols_from_input("alt, ALTUSDT")

    def test_input_rejects_btc_as_candidate(self):
        with self.assertRaises(QuickRadarUnavailable):
            symbols_from_input("BTC")

    def test_input_rejects_excessive_universe(self):
        with self.assertRaises(QuickRadarUnavailable):
            symbols_from_input(",".join("TOKEN"+str(i) for i in range(9)))

    def test_input_rejects_invalid_names(self):
        for raw in ("@@@", "AMP,,ENA", "BTCUSDT/ERAUSDT"):
            with self.subTest(raw=raw), self.assertRaises(QuickRadarUnavailable):
                symbols_from_input(raw)

    def test_complete_readonly_contract_and_lanes(self):
        cache = FakeSpotCache()
        packet = build_dual_radar("ALT,AMP", cache, now_ms=NOW)
        self.assertEqual(packet["model"], "SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW")
        self.assertEqual(len(packet["candidates"]), 2)
        self.assertEqual(len(packet["pre_gainer_radar"]) + len(packet["active_momentum_radar"]), 2)
        self.assertEqual(len(cache.calls), 12)
        self.assertEqual(cache.calls[0][2], 120)
        self.assertFalse(packet["ui"]["can_buy"])
        self.assertFalse(packet["ui"]["canonical_ready"])
        self.assertFalse(packet["ui"]["trade_execution_enabled"])
        self.assertFalse(packet["ui"]["scheduler_change"])
        self.assertEqual(packet["ui"]["decision_authority"], "NONE")
        self.assertEqual(packet["ui"]["execution_effect"], "NONE")
        self.assertFalse(packet["market_regime"]["usdt_d"]["available"])
        for row in packet["candidates"]:
            self.assertFalse(row["can_buy"])
            self.assertFalse(row["raw_recheck_candidate"])

    def test_post_expansion_htf_does_not_rebrand_as_pre_gainer(self):
        class RecentlyPumpedCache(FakeSpotCache):
            def snapshot(self, symbol, *, interval, limit):
                packet = super().snapshot(symbol, interval=interval, limit=limit)
                if symbol == "ALTUSDT" and interval == "1h":
                    for bar in packet["candles"][-4:]:
                        bar["close"] *= 1.11
                return packet
        packet = build_dual_radar("ALT", RecentlyPumpedCache(), now_ms=NOW)
        row = packet["candidates"][0]
        self.assertNotEqual(row["stage"], "PRE_GAINER")
        self.assertEqual(row["radar_lane"], "ACTIVE_SECOND_LEG")
        self.assertFalse(row["can_buy"])

    def test_future_open_candle_must_not_change_decision(self):
        baseline = build_dual_radar("ALT", FakeSpotCache(), now_ms=NOW)
        _CACHE.update(key=None, at=0.0, value=None)
        future = build_dual_radar("ALT", FakeSpotCache(future=True), now_ms=NOW)
        self.assertEqual(baseline["candidates"], future["candidates"])

    def test_cache_does_not_duplicate_fetch(self):
        cache = FakeSpotCache()
        first = build_dual_radar("AMP", cache, now_ms=NOW)
        second = build_dual_radar("AMP", cache, now_ms=NOW)
        self.assertIs(first, second)
        self.assertEqual(len(cache.calls), 8)

    def test_avoid_zero_volume_false_buyer(self):
        bars = [kline(i*300000, "5m", 1, 0, 1) for i in range(3)]
        self.assertIsNone(_buyer(bars))

    def test_rs_requires_synchronized_latest_candle(self):
        a = make_bars("ALTUSDT", "5m")
        b = make_bars("BTCUSDT", "5m")[:-1]
        with self.assertRaisesRegex(QuickRadarUnavailable, "RS_NOT_SYNCHRONIZED"):
            _rs(a,b,3)

    def test_stale_input_fail_closed(self):
        old = make_bars("ALTUSDT", "5m")
        with self.assertRaisesRegex(QuickRadarUnavailable, "STALE_SOURCE"):
            _closed(old, "5m", NOW + 3600000)

    def test_duplicate_candle_fails_closed(self):
        bars = make_bars("ALTUSDT", "5m")
        with self.assertRaisesRegex(QuickRadarUnavailable, "DUPLICATE"):
            _closed(bars+[dict(bars[-1])], "5m", NOW)

    def test_btc_shock_regime_is_not_permission(self):
        bars = make_bars("BTCUSDT", "15m")
        bars[-1]["close"] = bars[-2]["close"]*.97
        market = _market({
            "5m": make_bars("BTCUSDT", "5m"),
            "15m": bars,
            "1h": make_bars("BTCUSDT", "1h")
        })
        self.assertTrue(market["btc_shock"])
        self.assertEqual(market["state"], "RISK_OFF")


    def test_empty_input_is_market_only(self):
        self.assertEqual(symbols_from_input(""), ())
        self.assertEqual(symbols_from_input("   "), ())
        cache = FakeSpotCache()
        packet = build_dual_radar("", cache, now_ms=NOW)
        self.assertEqual(packet["candidates"], [])
        self.assertEqual(packet["pre_gainer_radar"], [])
        self.assertEqual(packet["active_momentum_radar"], [])
        self.assertEqual({call[0] for call in cache.calls}, {"BTCUSDT"})
        self.assertEqual(len(cache.calls), 4)
        self.assertGreater(packet["market_regime"]["btc"]["price_usdt"], 0)
        self.assertFalse(packet["ui"]["can_buy"])

    def test_ethbtc_verified_closed_spot_and_no_future_lookahead(self):
        rows = make_bars("ETHBTC", "15m")
        x = list(rows)
        x.append(kline((NOW // TF_MS["15m"]) * TF_MS["15m"],"15m",9999))
        result = build_dual_radar(
            "", FakeSpotCache(), now_ms=NOW, eth_btc_fetcher=lambda: x)
        eth = result["market_regime"]["eth_btc"]
        self.assertTrue(eth["available"])
        self.assertEqual(eth["source"], "BINANCE_SPOT_ETHBTC_KLINES")
        self.assertLess(eth["price"], 2)
        self.assertIsInstance(eth["change_1h_pct"], float)

    def test_ethbtc_failed_source_is_optional_not_fake_value(self):
        def bad():
            raise OSError("offline")
        packet = build_dual_radar("", FakeSpotCache(), now_ms=NOW,
                                  eth_btc_fetcher=bad)
        self.assertEqual(packet["market_regime"]["eth_btc"]["status"], "UNAVAILABLE")
        self.assertEqual(packet["market_regime"]["btc_d"]["status"], "UNAVAILABLE")
        self.assertEqual(packet["candidates"], [])

    def _context_fixture(self, *, stale=False, bad_cutoff=False):
        def iso(t):
            return datetime.fromtimestamp(t / 1000, timezone.utc).isoformat()
        observed = NOW - (1000000 if stale else 60000)
        btc_at = observed - 120000
        sample = observed - 110000
        return {
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "decision_authority": "NONE", "execution_effect": "NONE",
            "observed_at": iso(observed),
            "contexts": [{
                "market_context_id": "MC-test",
                "btc": {"btc_context_complete": True,
                        "btc_closed_bar_cutoff_at": iso(btc_at)},
                "usdt_d": {
                    "usdt_d_available": True, "usdt_d_context_complete": True,
                    "usdt_d_freshness": "FRESH", "usdt_d_maturity": "FULL",
                    "usdt_d_source": "coingecko_global_market_cap_percentage_usdt",
                    "usdt_d_source_mode": "FALLBACK", "usdt_d_pct": 6.6413,
                    "usdt_d_delta_1h_pct_points": -0.0114,
                    "usdt_d_sample_at": iso(sample)},
                "source_cutoffs": {
                    "btc_closed_bar_cutoff_at": iso(btc_at + (5000 if bad_cutoff else 0)),
                    "usdt_d_sample_at": iso(sample)}
            }]
        }

    def test_usdt_market_context_fresh_proxy_with_source(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "latest.json"
            p.write_text(json.dumps(self._context_fixture()))
            result = build_dual_radar(
                "", FakeSpotCache(), now_ms=NOW, market_context_path=p)
        usdt = result["market_regime"]["usdt_d"]
        self.assertTrue(usdt["available"])
        self.assertEqual(usdt["pct"], 6.6413)
        self.assertTrue(usdt["is_proxy"])
        self.assertEqual(usdt["source_mode"], "FALLBACK")
        self.assertEqual(usdt["change_1h_pp"], -0.0114)

    def test_usdt_stale_context_and_mismatched_cutoff_do_not_leak(self):
        for change in ({"stale": True}, {"bad_cutoff": True}):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as td:
                p = Path(td) / "latest.json"
                p.write_text(json.dumps(self._context_fixture(**change)))
                result = build_dual_radar(
                    "", FakeSpotCache(), now_ms=NOW, market_context_path=p)
                self.assertFalse(result["market_regime"]["usdt_d"]["available"])
                self.assertEqual(result["market_regime"]["usdt_d"]["status"], "UNAVAILABLE")
                self.assertFalse(result["ui"]["can_buy"])


    def test_basic_market_summary_is_evidence_bound(self):
        btc = {"5m": make_bars("BTCUSDT", "5m"),
               "15m": make_bars("BTCUSDT", "15m"),
               "1h": make_bars("BTCUSDT", "1h")}
        market = _market(btc)
        from spot_v4_web.quick_radar_v2_shadow import _basic_market
        result = _basic_market(market)
        self.assertIn(result["label"], ("Pasar campuran", "BTC sedang pulih", "Pasar berisiko"))
        self.assertIn("belum", result["eth_direction"].lower())
        self.assertIn("belum", result["usdt_direction"].lower())
        self.assertIn("bukan sinyal BUY", result["action"])

    def test_basic_candidate_must_not_make_up_entry_sl_tp(self):
        result = build_dual_radar("ALT,AMP", FakeSpotCache(), now_ms=NOW)
        for row in result["candidates"]:
            with self.subTest(symbol=row["symbol"]):
                basic = row["basic"]
                self.assertEqual(basic["decision"], "BELUM_ENTRY")
                self.assertIsNone(basic["entry"])
                self.assertIsNone(basic["stop_loss"])
                self.assertEqual(basic["targets"], [])
                self.assertFalse(basic["can_buy"])
                self.assertIsInstance(basic["reason"], str)
                self.assertIsInstance(basic["next_step"], str)
                self.assertEqual(basic["breakout_trigger_5m"], round(row["levels"]["trigger_5m"], 8))
                self.assertIn("belum tersedia", basic["target_reason"].lower())

    def test_basic_dynamic_explanations_follow_actual_evidence(self):
        from spot_v4_web.quick_radar_v2_shadow import _basic_candidate
        weak = _basic_candidate(status="WATCH_COMPRESSION", rs3=-1.28,
                                buyer3=34.9, rvol=1.59, trigger=.00895, low12=.0087)
        self.assertEqual(weak["label"], "Bersiap, belum kuat")
        self.assertIn("Lebih lemah dari BTC", weak["reason"])
        self.assertIn("Penjual lebih dominan", weak["reason"])
        self.assertIn("Volume di atas rata-rata", weak["reason"])
        self.assertIn("5M close", weak["next_step"])
        self.assertFalse(weak["can_buy"])
        strength = _basic_candidate(status="RECHECK_RISK_PENDING", rs3=1.7,
                                    buyer3=68.0, rvol=2.2, trigger=.00902, low12=.0088)
        self.assertIn("Lebih kuat dari BTC", strength["reason"])
        self.assertIn("Pembeli dominan", strength["reason"])
        self.assertIsNone(strength["entry"])
        self.assertNotEqual(strength["decision"], "BUY")

    def test_basic_market_does_not_rename_proxy_as_tradingview(self):
        from spot_v4_web.quick_radar_v2_shadow import _basic_market
        market = _market({"5m": make_bars("BTCUSDT", "5m"),
                          "15m": make_bars("BTCUSDT", "15m"),
                          "1h": make_bars("BTCUSDT", "1h")},
                          usdt_d={"available":True,"change_1h_pp":-.01,"pct":6.6,
                                  "is_proxy":True,"source":"coingecko_global_market_cap_percentage_usdt"},
                          eth_btc={"available":True,"change_1h_pct":-.03,"price":.029})
        basic = _basic_market(market)
        self.assertIn("sedikit mendukung", basic["usdt_direction"])
        self.assertIn("ETH melemah", basic["eth_direction"])
        self.assertNotIn("BUY", basic["meaning"])

    def test_no_runtime_actions_or_api_orders(self):
        import inspect
        import spot_v4_web.quick_radar_v2_shadow as module
        source = inspect.getsource(module)
        for forbidden in ("create_order(", "paper_mutation = True", "send_telegram(",
                          "from binance.client", "api_key", "secret_key", "getenv("):
            self.assertNotIn(forbidden,source)


if __name__ == "__main__":
    unittest.main()
