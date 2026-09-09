from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_persistent_opportunity_entry_forward_shadow_v12.py"
spec = importlib.util.spec_from_file_location("persistent_entry_forward_shadow_v12", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


class FakeSeries:
    def __init__(self, values):
        self._values = values

    def tolist(self):
        return list(self._values)


class FakeFrame:
    def __init__(self, **columns):
        self.columns = columns

    def __getitem__(self, key):
        return FakeSeries(self.columns[key])


def _frame(closes):
    closes = [float(x) for x in closes]
    highs = [x + 0.2 for x in closes]
    lows = [x - 0.2 for x in closes]
    # Preserve the frozen Early Entry higher-low proxy: latest low > previous low.
    lows[-1] = lows[-2] + 0.05
    return FakeFrame(close=closes, high=highs, low=lows, volume=[100.0 + i for i in range(len(closes))])


def test_horizon_returns_use_closed_5m_3_12_48_bars():
    closes = [100.0 + i for i in range(60)]
    assert mod._horizon_return(closes, 3) == mod.base._pct(closes[-1], closes[-4])
    assert mod._horizon_return(closes, 12) == mod.base._pct(closes[-1], closes[-13])
    assert mod._horizon_return(closes, 48) == mod.base._pct(closes[-1], closes[-49])


def test_market_facts_relative_strength_matches_macro_context_owner():
    coin5 = [100.0 + i * 0.8 for i in range(60)]
    btc5 = [100.0 + i * 0.2 for i in range(60)]
    coin15 = [100.0 + i * 0.7 for i in range(30)]

    result = mod.build_market_facts(
        symbol="TESTUSDT",
        frames={"5m": _frame(coin5), "15m": _frame(coin15)},
        btc_frames={"5m": _frame(btc5)},
        observed_at="2026-09-09T08:30:00Z",
    )
    facts = result["facts"]

    expected_coin_15m = mod.base._pct(coin5[-1], coin5[-4])
    expected_coin_1h = mod.base._pct(coin5[-1], coin5[-13])
    expected_coin_4h = mod.base._pct(coin5[-1], coin5[-49])
    expected_btc_15m = mod.base._pct(btc5[-1], btc5[-4])
    expected_btc_1h = mod.base._pct(btc5[-1], btc5[-13])
    expected_btc_4h = mod.base._pct(btc5[-1], btc5[-49])

    assert facts["coin_ret_15m_pct"] == expected_coin_15m
    assert facts["coin_ret_1h_pct"] == expected_coin_1h
    assert facts["coin_ret_4h_pct"] == expected_coin_4h
    assert facts["rs_15m_vs_btc_pp"] == expected_coin_15m - expected_btc_15m
    assert facts["rs_1h_vs_btc_pp"] == expected_coin_1h - expected_btc_1h
    assert facts["rs_4h_vs_btc_pp"] == expected_coin_4h - expected_btc_4h
    assert result["feature_parity"]["return_1h"] == "CLOSED_5M_HORIZON_12_BARS"
    assert result["feature_parity"]["relative_strength"] == "COIN_RETURN_MINUS_BTC_RETURN_SAME_5M_HORIZON"


def test_scan_frames_fetches_btc_5m_for_macro_owner_parity():
    calls = []

    class Client:
        def get_klines(self, symbol, timeframe, limit, as_of=None):
            calls.append((symbol, timeframe, limit))
            return []

    class PD:
        @staticmethod
        def Timestamp(value):
            return value

    mod._scan_frames(Client(), PD, "TESTUSDT", "2026-09-09T08:30:00Z")
    assert ("BTCUSDT", "5m", 120) in calls
