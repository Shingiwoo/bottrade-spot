"""Bounded regression of P8 Quick Radar V2 (no trading authority, no network)."""
import unittest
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
        for raw in ("@@@", "", "AMP,,ENA", "BTCUSDT/ERAUSDT"):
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
        self.assertEqual(packet["market_regime"]["usdt_d"], "UNAVAILABLE")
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

    def test_no_runtime_actions_or_api_orders(self):
        import inspect
        import spot_v4_web.quick_radar_v2_shadow as module
        source = inspect.getsource(module)
        for forbidden in ("create_order(", "paper_mutation = True", "send_telegram(",
                          "from binance.client", "api_key", "secret_key", "getenv("):
            self.assertNotIn(forbidden,source)


if __name__ == "__main__":
    unittest.main()
