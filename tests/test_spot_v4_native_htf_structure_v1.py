from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pandas as pd

from screener_v33.spot_v4.native_htf_structure_v1 import (
    MODEL,
    build_native_htf_structure,
)


AS_OF = datetime(2026, 10, 6, 12, 0, tzinfo=UTC)


class HTFClient:
    def __init__(self, *, future_timeframe: str | None = None):
        self.future_timeframe = future_timeframe

    def get_klines(self, symbol, interval, limit, as_of=None):
        boundary = pd.Timestamp(as_of).to_pydatetime() if as_of is not None else AS_OF
        step = {
            "1h": timedelta(hours=1),
            "4h": timedelta(hours=4),
            "1d": timedelta(days=1),
        }[interval]
        end = boundary - step
        if interval == self.future_timeframe:
            end = boundary + step
        start = end - step * (limit - 1)
        times = [start + step * i for i in range(limit)]

        pattern = [0.0, 1.4, 3.0, 1.2, -0.8, -2.0, -0.2, 0.8]
        closes = [
            100.0 + (i // len(pattern)) * 0.55 + pattern[i % len(pattern)]
            for i in range(limit)
        ]
        opens = [value - 0.10 for value in closes]
        highs = [value + 0.45 for value in closes]
        lows = [value - 0.45 for value in closes]
        volume = [1000.0 + i for i in range(limit)]
        return pd.DataFrame({
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volume,
            "close_time": pd.to_datetime(times, utc=True),
        })


def test_native_htf_packet_is_complete_causal_and_evidence_only():
    state = build_native_htf_structure(
        client=HTFClient(),
        symbol="TESTUSDT",
        as_of=AS_OF,
    )
    assert state["model"] == MODEL
    assert state["status"] == "PASS"
    assert state["complete"] is True
    assert state["causal_boundary_verified"] is True
    assert state["decision_authority"] == "NONE"
    assert state["execution_effect"] == "NONE"
    assert state["lane_decision_used"] is False
    assert state["future_source_read"] is False
    assert state["outcome_source_read"] is False
    assert state["live_order_change"] is False
    assert set(state["timeframes"]) == {"1h", "4h", "1d"}
    assert len(state["structure_signature"]) == 3

    for timeframe in ("1h", "4h", "1d"):
        tf = state["timeframes"][timeframe]
        assert tf["status"] == "PASS"
        assert tf["available"] is True
        assert tf["causal_boundary_verified"] is True
        assert tf["closed_bar_cutoff"] <= state["market_data_as_of"]
        assert tf["structure"]["latest_high"] is not None
        assert tf["structure"]["latest_low"] is not None
        assert tf["structure"]["latest_high_label"] in {"HH", "LH"}
        assert tf["structure"]["latest_low_label"] in {"HL", "LL"}
        assert tf["active_leg"]["direction"] in {
            "UP_FROM_CONFIRMED_LOW",
            "DOWN_FROM_CONFIRMED_HIGH",
        }
        assert tf["pattern_evidence_status"] == "EVALUATED"
        assert set(tf["pattern_evidence"]) == {
            "DOUBLE_BOTTOM", "DOUBLE_TOP", "BULLISH_FLAG", "BEARISH_FLAG",
            "ASCENDING_TRIANGLE", "DESCENDING_TRIANGLE",
            "FALLING_WEDGE", "RISING_WEDGE",
            "INVERSE_HEAD_AND_SHOULDERS", "HEAD_AND_SHOULDERS",
            "CUP_AND_HANDLE", "BEARISH_PENNANT",
            "SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT",
        }
        for label in (
            "DOUBLE_BOTTOM", "DOUBLE_TOP", "BULLISH_FLAG", "BEARISH_FLAG",
            "ASCENDING_TRIANGLE", "DESCENDING_TRIANGLE",
            "FALLING_WEDGE", "RISING_WEDGE",
            "INVERSE_HEAD_AND_SHOULDERS", "HEAD_AND_SHOULDERS",
            "CUP_AND_HANDLE", "BEARISH_PENNANT",
            "SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT",
        ):
            pattern = tf["pattern_evidence"][label]
            assert pattern["pattern_label"] == label
            assert pattern["timeframe"] == timeframe
            assert pattern["pattern_status"] in {
                "FORMING", "CONFIRMED", "FAILED", "UNAVAILABLE"
            }
            assert pattern["source_close_time"] <= tf["closed_bar_cutoff"]
            assert pattern["decision_authority"] == "NONE"
            assert pattern["ready_mutation"] is False
            assert pattern["live_order_change"] is False
            if pattern["pivot_confirmation_time"]:
                assert pattern["pivot_confirmation_time"] <= pattern["source_close_time"]
        assert tf["support_demand"]["causal_boundary_verified"] is True
        assert tf["support_demand"]["policy"] == "MERGED_POINT_IN_TIME_ZONE_ENGINE"
        assert isinstance(tf["support_demand"]["active_zone_count"], int)

    assert state["thesis_roles"]["MEDIUM"]["setup"] == "4h"
    assert state["thesis_roles"]["MEDIUM"]["parent_thesis"] == "1h"
    assert state["thesis_roles"]["SWING"]["bias"] == "1w_existing_conditional_source"
    assert state["thesis_roles"]["SWING"]["confirmation"] == "1d"
    assert state["thesis_roles"]["SWING"]["entry_trigger"] == "4h"
    assert state["thesis_roles"]["SWING"]["sub_4h_precision"] == "NOT_CANONICAL"


def test_native_htf_can_skip_pattern_scan_without_losing_structure_or_sr():
    state = build_native_htf_structure(
        client=HTFClient(),
        symbol="TESTUSDT",
        as_of=AS_OF,
        include_pattern_evidence=False,
    )
    assert state["status"] == "PASS"
    assert state["complete"] is True
    assert state["decision_authority"] == "NONE"
    assert state["execution_effect"] == "NONE"
    for timeframe in ("1h", "4h", "1d"):
        tf = state["timeframes"][timeframe]
        assert tf["available"] is True
        assert tf["structure"]["latest_high_label"] in {"HH", "LH"}
        assert tf["structure"]["latest_low_label"] in {"HL", "LL"}
        assert tf["support_demand"]["causal_boundary_verified"] is True
        assert tf["pattern_evidence"] == {}
        assert tf["pattern_evidence_status"] == "SKIPPED_BY_CALLER"


def test_future_htf_bar_fails_closed_before_structure_derivation():
    state = build_native_htf_structure(
        client=HTFClient(future_timeframe="4h"),
        symbol="TESTUSDT",
        as_of=AS_OF,
    )
    assert state["status"] == "WAIT_INTEGRITY_FUTURE_CLOSED_BAR"
    assert state["complete"] is False
    assert state["causal_boundary_verified"] is False
    assert state["timeframes"] == {}
    assert state["structure_signature"] == []


def test_missing_symbol_fails_closed_without_fetch():
    state = build_native_htf_structure(
        client=HTFClient(),
        symbol="",
        as_of=AS_OF,
    )
    assert state["status"] == "WAIT_SYMBOL_OR_AS_OF"
    assert state["complete"] is False
    assert state["causal_boundary_verified"] is False
