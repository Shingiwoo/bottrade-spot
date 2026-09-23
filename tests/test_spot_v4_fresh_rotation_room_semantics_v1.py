from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SCANNER_PATH = ROOT / "scripts" / "spot_v4_bs_fresh_rotation_top10_v1.py"
SUPPORT_RESISTANCE_PATH = ROOT / "screener_v33" / "support_resistance.py"


def _load_scanner():
    spec = importlib.util.spec_from_file_location("fresh_rotation_room_semantics_test", SCANNER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _frame(count: int, *, close: float, high: float, low: float) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "open": [close] * count,
            "high": [high] * count,
            "low": [low] * count,
            "close": [close] * count,
            "quote_volume": [1_000_000.0] * count,
            "taker_buy_quote": [550_000.0] * count,
        }
    )


class _Client:
    def __init__(self) -> None:
        self.d1 = _frame(70, close=100.0, high=101.0, low=99.0)
        self.h4 = _frame(90, close=100.0, high=100.5, low=99.5)

    def get_klines(self, symbol: str, interval: str, limit: int):
        if interval == "1d":
            return self.d1.copy()
        if interval == "4h":
            return self.h4.copy()
        raise AssertionError((symbol, interval, limit))


def test_sub_4pct_30d_high_distance_is_not_stage1_hard_reject() -> None:
    scanner = _load_scanner()
    client = _Client()
    ticker = {
        "symbol": "TESTUSDT",
        "base_asset": "TEST",
        "quoteVolume": "1000000",
        "priceChangePercent": "0",
    }

    row = scanner.analyze_stage1(
        client,
        ticker,
        _frame(70, close=100.0, high=101.0, low=99.0),
        _frame(90, close=100.0, high=100.5, low=99.5),
    )

    assert row is not None
    assert 0.0 < row.room_to_30d_high_pct < 4.0
    assert scanner.room_score(row.room_to_30d_high_pct) > 0.0
    assert scanner.room_state_for(row.room_to_30d_high_pct) == "NEAR_30D_HIGH"


def test_room_distance_cannot_reuse_tp1_4pct_semantic() -> None:
    scanner_source = SCANNER_PATH.read_text(encoding="utf-8")
    canonical_source = SUPPORT_RESISTANCE_PATH.read_text(encoding="utf-8")

    assert "or room < 4.0" not in scanner_source
    assert "ROOM_GE_4PCT" not in scanner_source
    assert '"room_distance_hard_gate": False' in canonical_source
    assert '"room_gate_policy": "INSIDE_ACTIVE_RESISTANCE_ONLY"' in canonical_source


def test_low_coverage_never_relaxes_thresholds() -> None:
    scanner_source = SCANNER_PATH.read_text(encoding="utf-8")

    assert '"threshold_relaxation_on_low_coverage": False' in scanner_source
    assert '"coverage_status"' in scanner_source
    assert '"stage2_is_hard_gate": False' in scanner_source
