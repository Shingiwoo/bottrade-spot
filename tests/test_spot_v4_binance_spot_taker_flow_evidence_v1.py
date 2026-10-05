from datetime import UTC, datetime, timedelta

import pytest

from screener_v33.spot_v4.binance_spot_taker_flow_evidence_v1 import (
    build_cross_section,
    build_symbol_evidence,
    validate_symbol_evidence,
)


BASE = datetime(2026, 10, 5, 10, 0, tzinfo=UTC)


def bar(idx: int, *, quote: float = 100.0, buy: float = 50.0) -> dict:
    open_at = BASE + timedelta(minutes=5 * idx)
    close_at = open_at + timedelta(minutes=5) - timedelta(milliseconds=1)
    return {
        "open_time": int(open_at.timestamp() * 1000),
        "close_time": int(close_at.timestamp() * 1000),
        "open": 1.0,
        "high": 1.0,
        "low": 1.0,
        "close": 1.0,
        "quote_volume": quote,
        "taker_buy_quote": buy,
    }


def decision_after(count: int) -> datetime:
    return BASE + timedelta(minutes=5 * count)


def test_exact_kline_taker_flow_formula():
    rows = [bar(i, quote=100.0, buy=70.0) for i in range(12)]
    out = build_symbol_evidence(
        symbol="AAAUSDT",
        bars_5m=rows,
        decision_at=decision_after(12),
        observed_at=decision_after(12),
        source_snapshot_id="fixture-1",
    )

    w5 = out["windows"]["5m"]
    assert w5["taker_buy_quote_usdt"] == 70.0
    assert w5["taker_sell_quote_usdt"] == 30.0
    assert w5["taker_delta_quote_usdt"] == 40.0
    assert w5["taker_buy_ratio"] == 0.7
    assert w5["taker_imbalance_pct"] == 0.4

    w1h = out["windows"]["1h"]
    assert w1h["quote_volume_usdt"] == 1200.0
    assert w1h["taker_delta_quote_usdt"] == 480.0
    assert w1h["taker_buy_ratio"] == 0.7
    assert out["provenance"]["literal_net_capital_flow"] is False
    assert out["provenance"]["trade_level_cvd"] is False
    validate_symbol_evidence(out)


def test_5m_15m_30m_1h_are_derived_from_same_closed_5m_source():
    rows = [bar(i, quote=100.0, buy=50.0 + i) for i in range(12)]
    out = build_symbol_evidence(
        symbol="AAAUSDT",
        bars_5m=rows,
        decision_at=decision_after(12),
        observed_at=decision_after(12),
    )

    assert out["windows"]["5m"]["bar_count"] == 1
    assert out["windows"]["15m"]["bar_count"] == 3
    assert out["windows"]["30m"]["bar_count"] == 6
    assert out["windows"]["1h"]["bar_count"] == 12
    assert out["new_market_request"] is False
    assert out["new_scheduler"] is False


def test_future_or_still_open_bar_is_not_used():
    rows = [bar(i, quote=100.0, buy=60.0) for i in range(13)]
    cutoff = decision_after(12)
    out = build_symbol_evidence(
        symbol="AAAUSDT",
        bars_5m=rows,
        decision_at=cutoff,
        observed_at=cutoff,
    )

    assert out["persistence"]["observed_bar_count"] == 12
    assert out["provenance"]["source_bar_close"] < out["provenance"]["decision_at"]


def test_invalid_taker_buy_greater_than_quote_fails_closed():
    rows = [bar(i) for i in range(11)] + [bar(11, quote=100.0, buy=101.0)]
    with pytest.raises(ValueError, match="TAKER_FLOW_TAKER_BUY_EXCEEDS_QUOTE_VOLUME"):
        build_symbol_evidence(
            symbol="AAAUSDT",
            bars_5m=rows,
            decision_at=decision_after(12),
            observed_at=decision_after(12),
        )


def test_turning_buy_aggression_candidate_is_research_only():
    rows = []
    for i in range(9):
        rows.append(bar(i, quote=100.0, buy=40.0))
    rows.append(bar(9, quote=100.0, buy=55.0))
    rows.append(bar(10, quote=100.0, buy=55.0))
    rows.append(bar(11, quote=100.0, buy=70.0))

    out = build_symbol_evidence(
        symbol="TURNUSDT",
        bars_5m=rows,
        decision_at=decision_after(12),
        observed_at=decision_after(12),
    )

    assert out["windows"]["1h"]["taker_imbalance_pct"] < 0
    assert out["windows"]["15m"]["taker_imbalance_pct"] > 0
    assert (
        out["windows"]["5m"]["taker_imbalance_pct"]
        > out["windows"]["15m"]["taker_imbalance_pct"]
    )
    assert out["transition"]["turning_buy_aggression_candidate"] is True
    assert out["transition"]["flow_state_research"] == "TURNING_BUY_AGGRESSION"
    assert out["transition"]["strong_state_thresholds_frozen"] is False
    assert out["decision_authority"] == "NONE"
    assert out["changes_entry"] is False
    assert out["ready_mutation"] is False


def test_cross_section_ranks_normalized_acceleration_not_raw_usdt_delta():
    rows_a = [bar(i, quote=100.0, buy=50.0) for i in range(9)]
    rows_a += [
        bar(9, quote=100.0, buy=55.0),
        bar(10, quote=100.0, buy=55.0),
        bar(11, quote=100.0, buy=70.0),
    ]
    a = build_symbol_evidence(
        symbol="AAAUSDT",
        bars_5m=rows_a,
        decision_at=decision_after(12),
        observed_at=decision_after(12),
    )

    # Much larger notional but weakening normalized aggression.
    rows_b = [bar(i, quote=10_000.0, buy=6_000.0) for i in range(9)]
    rows_b += [
        bar(9, quote=10_000.0, buy=5_500.0),
        bar(10, quote=10_000.0, buy=5_000.0),
        bar(11, quote=10_000.0, buy=4_500.0),
    ]
    b = build_symbol_evidence(
        symbol="BBBUSDT",
        bars_5m=rows_b,
        decision_at=decision_after(12),
        observed_at=decision_after(12),
    )

    cross = build_cross_section([a, b], observed_at=decision_after(12))
    by_symbol = {row["symbol"]: row for row in cross["rows"]}

    assert by_symbol["AAAUSDT"]["rotation_rank"] == 1
    assert by_symbol["BBBUSDT"]["rotation_rank"] == 2
    assert by_symbol["AAAUSDT"]["raw_delta_is_primary_rank"] is False
    assert cross["ranking_is_research_telemetry_only"] is True
    assert cross["decision_authority"] == "NONE"
    assert cross["changes_score"] is False


def test_cross_section_requires_same_causal_decision_cutoff():
    a = build_symbol_evidence(
        symbol="AAAUSDT",
        bars_5m=[bar(i, buy=60.0) for i in range(12)],
        decision_at=decision_after(12),
        observed_at=decision_after(12),
    )
    b = build_symbol_evidence(
        symbol="BBBUSDT",
        bars_5m=[bar(i, buy=60.0) for i in range(13)],
        decision_at=decision_after(13),
        observed_at=decision_after(13),
    )

    with pytest.raises(
        ValueError,
        match="TAKER_FLOW_CROSS_SECTION_DECISION_CUTOFF_MISMATCH",
    ):
        build_cross_section([a, b])


def test_validation_rejects_authority_mutation():
    out = build_symbol_evidence(
        symbol="AAAUSDT",
        bars_5m=[bar(i, buy=60.0) for i in range(12)],
        decision_at=decision_after(12),
        observed_at=decision_after(12),
    )
    out["decision_authority"] = "BUY"
    with pytest.raises(ValueError, match="TAKER_FLOW_DECISION_AUTHORITY_INVALID"):
        validate_symbol_evidence(out)
