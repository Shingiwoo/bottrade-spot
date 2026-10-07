from __future__ import annotations

from screener_v33.spot_v4.confluence_momentum_evidence_v1 import adapt_momentum_packet


def _identity(side="LONG"):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "symbol": "TESTUSDT",
        "lane": "MEDIUM",
        "side": side,
    }


def _packet():
    rows = {}
    for tf in ("D1","12H","8H","6H","4H","1H","15M","5M"):
        rows[tf] = {
            "status": "COMPLETE",
            "rsi14": 60.0,
            "rsi_slope": 1.0,
            "macd_line": 0.5,
            "macd_signal": 0.3,
            "macd_histogram": 0.2,
            "macd_histogram_prev": 0.1,
            "macd_histogram_slope": 0.1,
            "macd_zero_line_state": "ABOVE_ZERO",
            "candle_closed": True,
            "source_event_at": "2026-10-07T12:00:00Z",
        }
    return {
        "model": "SPOT_V4_SOP_MOMENTUM_PACKET_V1",
        "schema_version": "1.0.0",
        "timeframes": rows,
    }


def test_long_bullish_macd_confirms_without_vote_or_score():
    result = adapt_momentum_packet(
        _packet(),
        identity=_identity("LONG"),
        observed_at="2026-10-07T12:01:00Z",
    )
    assert len(result["evidence_items"]) == 8
    assert all(item["state"] == "CONFIRM" for item in result["evidence_items"])
    assert result["all_timeframes_must_agree"] is False
    assert result["score"] is None
    assert result["vote"] is None
    assert result["decision_authority"] == "RESEARCH_SHADOW_ONLY"


def test_short_bullish_macd_is_contradiction_but_never_hard_requirement():
    result = adapt_momentum_packet(
        _packet(),
        identity=_identity("SHORT"),
        observed_at="2026-10-07T12:01:00Z",
    )
    assert all(item["state"] == "CONTRADICT" for item in result["evidence_items"])
    assert all(item["role"] != "HARD_REQUIREMENT" for item in result["evidence_items"])
    assert all(not item["blocking_effect"].startswith("BLOCKING_") for item in result["evidence_items"])


def test_htf_is_context_modifier_and_execution_tfs_are_confirmation():
    result = adapt_momentum_packet(
        _packet(),
        identity=_identity("LONG"),
        observed_at="2026-10-07T12:01:00Z",
    )
    roles = {item["timeframe"]: item["role"] for item in result["evidence_items"]}
    for tf in ("D1","12H","8H","6H"):
        assert roles[tf] == "CONTEXT_RISK_MODIFIER"
    for tf in ("4H","1H","15M","5M"):
        assert roles[tf] == "CONFIRMATION"


def test_partial_tf_is_unavailable_not_contradiction():
    packet = _packet()
    packet["timeframes"]["15M"].update({
        "status": "PARTIAL",
        "macd_line": None,
        "macd_signal": None,
        "macd_histogram": None,
        "macd_histogram_slope": None,
    })
    result = adapt_momentum_packet(
        packet,
        identity=_identity("LONG"),
        observed_at="2026-10-07T12:01:00Z",
    )
    row = next(item for item in result["evidence_items"] if item["timeframe"] == "15M")
    assert row["state"] == "UNAVAILABLE"
    assert row["freshness_status"] == "UNAVAILABLE"
