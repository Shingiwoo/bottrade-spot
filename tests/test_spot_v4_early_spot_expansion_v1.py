from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "scripts" / "spot_v4_bs_fresh_rotation_top10_v1.py"


def load_scanner():
    spec = importlib.util.spec_from_file_location("early_spot_expansion_tested", SCANNER)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def frame(count=120, close=100.0, quote=100.0):
    return pd.DataFrame({
        "open": [close] * count,
        "high": [close + 0.5] * count,
        "low": [close - 0.5] * count,
        "close": [close] * count,
        "quote_volume": [quote] * count,
        "taker_buy_quote": [quote * 0.50] * count,
    })


def watch_frame():
    h15 = frame()
    i = len(h15) - 1
    h15.loc[i, ["open","high","low","close","quote_volume","taker_buy_quote"]] = [
        100.0, 102.4, 99.9, 102.0, 350.0, 220.0
    ]
    return h15


def armed_frame():
    h15 = frame()
    for i, close, qv in [
        (len(h15)-3, 102.0, 400.0),
        (len(h15)-2, 102.2, 250.0),
        (len(h15)-1, 102.4, 250.0),
    ]:
        h15.loc[i, ["open","high","low","close","quote_volume","taker_buy_quote"]] = [
            close - 0.1, close + 0.2, close - 0.4, close, qv, qv * 0.60
        ]
    return h15


def ticker():
    return {
        "symbol": "QIUSDT",
        "base_asset": "QI",
        "lastPrice": "102",
        "quoteVolume": "227202",
        "priceChangePercent": "6.0",
    }


class Client:
    def __init__(self, h15):
        self.h15 = h15
    def get_klines(self, symbol, interval, limit):
        if interval == "15m":
            return self.h15.copy()
        if interval == "4h":
            # No overhead 4H supply => room is considered sufficient.
            h4 = frame(count=90, close=95.0)
            h4["high"] = 99.0
            return h4
        raise AssertionError(interval)


def test_watch_and_futures_unavailable_do_not_reject():
    mod = load_scanner()
    row = mod.analyze_early_spot_expansion(
        Client(watch_frame()),
        ticker(),
        frame(),
        lambda _: False,
    )
    assert row is not None
    assert row.state == "EARLY_HYPER_WATCH"
    assert row.breakout_volume_ratio >= 3.0
    assert row.rs_1h_vs_btc_pct >= 1.5
    assert row.futures_data_state == "UNAVAILABLE"
    assert row.confirmation_path == "SPOT_ONLY"
    assert row.decision_authority == "DISCOVERY_ONLY"


def test_upgrade_to_hyper_armed_after_2_to_4_closed_bars():
    mod = load_scanner()
    row = mod.analyze_early_spot_expansion(
        Client(armed_frame()),
        ticker(),
        frame(),
        lambda _: False,
    )
    assert row is not None
    assert row.state == "HYPER_ARMED"
    assert 2 <= row.hold_candles_15m <= 4
    assert row.post_breakout_volume_ratio >= 2.0


def test_current_fresh_rotation_absolute_liquidity_gate_does_not_block_early_path():
    mod = load_scanner()
    low_vs_standard = ticker()
    low_vs_standard["quoteVolume"] = "227202"
    admitted = mod.choose_stage1_tickers(
        [low_vs_standard],
        min_quote_volume=500_000.0,
        max_count=320,
        is_excluded_spot_symbol=lambda _: False,
    )
    assert admitted == []
    early = mod.analyze_early_spot_expansion(
        Client(watch_frame()),
        low_vs_standard,
        frame(),
        lambda _: False,
    )
    assert early is not None
    assert early.quote_volume_24h >= mod.EARLY_EXPANSION_DISCOVERY_MIN_QUOTE_VOLUME


def test_early_path_still_rejects_chase_and_insufficient_htf_room():
    mod = load_scanner()
    hot = ticker()
    hot["priceChangePercent"] = "18"
    assert mod.analyze_early_spot_expansion(
        Client(watch_frame()), hot, frame(), lambda _: False
    ) is None

    class TightRoomClient(Client):
        def get_klines(self, symbol, interval, limit):
            if interval == "15m":
                return self.h15.copy()
            h4 = frame(count=90, close=100.0)
            h4["high"] = 103.0  # <4% overhead room from ~102.
            return h4

    assert mod.analyze_early_spot_expansion(
        TightRoomClient(watch_frame()), ticker(), frame(), lambda _: False
    ) is None


def test_unified_opportunity_accepts_early_only_as_fresh_rotation_source():
    from screener_v33.spot_v4.unified_opportunity_v1 import normalize_fresh_rotation

    snap = {
        "metadata": {
            "model": "FRESH_ROTATION_TOP10_V1_2",
            "captured_at_utc": "2026-09-25T00:00:00+00:00",
        },
        "candidates": [],
        "early_spot_expansion_candidates": [{
            "symbol": "QIUSDT",
            "price": 0.001542,
            "state": "EARLY_HYPER_WATCH",
            "futures_data_state": "UNAVAILABLE",
            "confirmation_path": "SPOT_ONLY",
            "reasons": ["EARLY_SPOT_EXPANSION_CANDIDATE"],
        }],
        "market_movers": {"model": "SPOT_V4_MARKET_MOVER_ROTATION_V2", "rank_index": {}},
    }
    rows = normalize_fresh_rotation(snap)
    assert len(rows) == 1
    row = rows[0]
    assert row["source"] == "FRESH_ROTATION"
    assert row["rank"] is None
    assert row["payload"]["top10"] is False
    assert row["payload"]["early_spot_expansion_candidate"] is True
    assert row["payload"]["early_spot_expansion_state"] == "EARLY_HYPER_WATCH"
    assert row["payload"]["futures_data_state"] == "UNAVAILABLE"


if __name__ == "__main__":
    test_watch_and_futures_unavailable_do_not_reject()
    test_upgrade_to_hyper_armed_after_2_to_4_closed_bars()
    test_current_fresh_rotation_absolute_liquidity_gate_does_not_block_early_path()
    test_early_path_still_rejects_chase_and_insufficient_htf_room()
    test_unified_opportunity_accepts_early_only_as_fresh_rotation_source()
    print("EARLY_SPOT_EXPANSION_TARGETED_TESTS=5/5 PASS")
