"""L6 shadow quality coverage: Pattern observation is not Stage/entry outcome."""
from spot_v4_web.candidate_reconciliation import _native_watch_forward_quality_coverage


def _row(symbol, gen, tfcounts=None):
    return {
        "symbol": symbol, "opportunity_id": "UO-" + symbol,
        "movement_stage_current": None,
        "native_pattern_lane_watch": {
            "generation_id": gen,
            "canonical_ready": False,
            "lane_watch_statuses": {
                "FAST": "PASS_OBSERVATIONAL", "MEDIUM": "PASS_OBSERVATIONAL",
                "SWING": "PASS_OBSERVATIONAL",
            },
            "confirmation_timing_by_timeframe": tfcounts or {},
        },
    }


def test_three_current_watch_observations_are_never_three_trades():
    got = _native_watch_forward_quality_coverage([
        _row("AUSDT", "UG-a", {"15m": {
            "recent_bullish": 1, "recent_bearish": 0,
            "historical_bullish": 2, "historical_bearish": 0,
        }}),
        _row("CAKEUSDT", "UG-b", {"1d": {
            "recent_bullish": 0, "recent_bearish": 0,
            "historical_bullish": 1, "historical_bearish": 1,
        }}),
        _row("XRPUSDT", "UG-c", {}),
    ])
    assert got["status"] == "HOLD_NO_CAUSAL_STAGE_OR_ENTRY_TIMING"
    assert got["native_watch_observation_count"] == 3
    assert got["distinct_exact_generation_count"] == 3
    assert got["signed_pattern_confirmation_by_timeframe"]["15m"]["recent_bullish"] == 1
    assert got["signed_pattern_confirmation_by_timeframe"]["1d"]["historical_bearish"] == 1
    assert got["current_movement_stage_attestation"] == "NOT_PUBLISHED_IN_CURRENT_MODEL"
    assert got["entry_timing_recheck_attestation"] == "NOT_JOINED_IN_CURRENT_MODEL"
    assert got["forward_entry_outcome_sample_count"] == 0
    assert got["forward_entry_performance_claim_allowed"] is False
    assert not any(got[k] for k in ("ready_mutation", "paper_mutation",
                                     "be_mutation", "live_order_change"))


def test_duplicate_generation_not_independent_trade_and_empty_fails_closed():
    row = _row("APTUSDT", "UG-shared")
    got = _native_watch_forward_quality_coverage([row, row])
    assert got["native_watch_observation_count"] == 2
    assert got["distinct_exact_generation_count"] == 1
    assert got["forward_entry_outcome_sample_count"] == 0
    assert got["count_semantics"] == "PATTERN_OBSERVATIONS_NOT_INDEPENDENT_TRADES"
    empty = _native_watch_forward_quality_coverage([])
    assert empty["status"] == "NO_CURRENT_NATIVE_WATCH_OBSERVATIONS"
    assert empty["forward_entry_performance_claim_allowed"] is False


def test_malformed_additional_timing_fields_cannot_claim_entry():
    row = _row("ABCUSDT", "UG-123", {
        "15m": {"recent_bullish": True, "recent_bearish": -5,
                "historical_bullish": 2},
        "5m": {"recent_bullish": 9},
    })
    got = _native_watch_forward_quality_coverage([row])
    assert set(got["signed_pattern_confirmation_by_timeframe"]) == {"15m"}
    assert got["signed_pattern_confirmation_by_timeframe"]["15m"]["recent_bullish"] == 0
    assert got["signed_pattern_confirmation_by_timeframe"]["15m"]["recent_bearish"] == 0
    assert got["forward_entry_outcome_sample_count"] == 0
