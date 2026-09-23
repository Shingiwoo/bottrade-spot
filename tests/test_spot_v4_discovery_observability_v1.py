from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "scripts" / "spot_v4_bs_fresh_rotation_top10_v1.py"
PURE = ROOT / "scripts" / "spot_v4_bs_pure_discovery_refresh_v1.py"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _frame(count: int, *, close: float = 100.0, high: float = 101.0, low: float = 99.0,
           quote_volume: float = 1_000_000.0, taker_ratio: float = 0.50) -> pd.DataFrame:
    return pd.DataFrame({
        "open": [close] * count,
        "high": [high] * count,
        "low": [low] * count,
        "close": [close] * count,
        "quote_volume": [quote_volume] * count,
        "taker_buy_quote": [quote_volume * taker_ratio] * count,
    })


def test_prefilter_evidence_does_not_change_selection_semantics() -> None:
    mod = _load(SCANNER, "fresh_obs_prefilter")
    tickers = [
        {"symbol": "AAAUSDT", "base_asset": "AAA", "quoteVolume": "1000000",
         "priceChangePercent": "5", "lastPrice": "1"},
        {"symbol": "HOTUSDT", "base_asset": "HOT", "quoteVolume": "2000000",
         "priceChangePercent": "12", "lastPrice": "2"},
        {"symbol": "LOWUSDT", "base_asset": "LOW", "quoteVolume": "100000",
         "priceChangePercent": "0", "lastPrice": "3"},
    ]
    selected, evidence = mod.choose_stage1_tickers_with_evidence(
        tickers,
        min_quote_volume=500_000.0,
        max_count=320,
        is_excluded_spot_symbol=lambda _: False,
    )
    legacy = mod.choose_stage1_tickers(
        tickers,
        min_quote_volume=500_000.0,
        max_count=320,
        is_excluded_spot_symbol=lambda _: False,
    )

    assert [x["symbol"] for x in selected] == ["AAAUSDT"]
    assert selected == legacy
    reasons = {x["symbol"]: x["reason_codes"] for x in evidence}
    assert reasons["HOTUSDT"] == ["CHANGE24_GT_10PCT"]
    assert reasons["LOWUSDT"] == ["LOW_QUOTE_VOLUME"]


class _Stage1Client:
    def __init__(self, d1: pd.DataFrame, h4: pd.DataFrame) -> None:
        self.d1 = d1
        self.h4 = h4

    def get_klines(self, symbol: str, interval: str, limit: int):
        return self.d1.copy() if interval == "1d" else self.h4.copy()


def test_stage1_reject_logs_existing_rules_and_never_room_4pct() -> None:
    mod = _load(SCANNER, "fresh_obs_stage1")
    d1 = _frame(70)
    # Create >20% 7D move while prior 30D high remains close enough to prove
    # room is not a rejection code.
    for i in range(63):
        d1.loc[i, "close"] = 80.0
        d1.loc[i, "high"] = 101.0
    d1.loc[63:, "close"] = 100.0
    d1.loc[63:, "high"] = 101.0
    client = _Stage1Client(d1, _frame(90))
    ticker = {
        "symbol": "TESTUSDT",
        "base_asset": "TEST",
        "quoteVolume": "1000000",
        "priceChangePercent": "5",
    }
    row, rejection = mod.analyze_stage1_with_evidence(
        client, ticker, _frame(70), _frame(90)
    )
    assert row is None
    assert rejection is not None
    assert "RET7_GT_20PCT" in rejection["reason_codes"]
    assert all("ROOM" not in code for code in rejection["reason_codes"])
    assert rejection["metrics"]["room_to_30d_high_pct"] < 4.0


def test_flow_reject_is_observability_only() -> None:
    mod = _load(SCANNER, "fresh_obs_flow")
    stage1 = mod.Stage1(
        ticker={},
        symbol="AAAUSDT",
        base_asset="AAA",
        price=100.0,
        quote_volume_24h=1_000_000.0,
        change_24h_pct=1.0,
        return_7d_pct=2.0,
        ema50_d1_distance_pct=1.0,
        room_to_30d_high_pct=2.0,
        rs_24h_vs_btc_pct=-1.0,
        rs_7d_vs_btc_pct=1.0,
        volume_accel_4h=1.0,
        structure_4h="BASE",
        score_freshness=10.0,
        score_relative_strength=5.0,
        score_structure_4h=5.0,
        score_flow_4h=2.0,
        score_room=1.0,
        score_liquidity=1.0,
        preliminary_score=24.0,
    )

    class Client:
        def get_klines(self, symbol: str, interval: str, limit: int):
            return _frame(120, taker_ratio=0.49)

    row, rejection = mod.finalize_candidate_with_evidence(Client(), stage1)
    assert row is None
    assert rejection is not None
    assert rejection["stage"] == "1H_FLOW_QUALIFICATION"
    assert "FLOW_VOTES_LT_2" in rejection["reason_codes"]
    assert "IMMEDIATE_FLOW_MISSING" in rejection["reason_codes"]
    assert rejection["execution_effect"] == "NONE"


def test_append_reject_evidence_is_queryable_and_non_authoritative() -> None:
    mod = _load(SCANNER, "fresh_obs_jsonl")
    rows = [
        mod._reject_evidence(
            stage="PREFILTER",
            symbol="AAAUSDT",
            reason_codes=["CHANGE24_GT_10PCT"],
            price=1.0,
            change_24h_pct=12.0,
        )
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "rejects.jsonl"
        assert mod._append_funnel_evidence(
            path,
            captured_at_utc="2026-09-23T08:00:00+00:00",
            rows=rows,
        ) == 1
        text = path.read_text(encoding="utf-8")
        assert "CHANGE24_GT_10PCT" in text
        assert '"decision_authority":"NONE"' in text
        assert '"execution_effect":"NONE"' in text


def test_pure_active_hours_is_last_seen_recency_not_setup_age() -> None:
    text = PURE.read_text(encoding="utf-8")
    assert '"active_hours_semantics": "LAST_SEEN_RECENCY_NOT_SETUP_AGE"' in text
    assert '"setup_age_timeout": False' in text
    assert '"max_last_seen_age_hours": float(active_hours)' in text
