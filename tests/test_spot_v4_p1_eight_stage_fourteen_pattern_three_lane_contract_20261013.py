"""P1 source-only contract: 8 Stage, 14 real geometry entrypoints, 3 WATCH Lane.

No historical Stage regeneration, no live data, no READY/PAPER/BE authority.
Positive geometry/transition and false-breakout tests remain in existing L1-L4
families. This test pins label/TF/UNAVAILABLE/no-order invariants.
"""
from __future__ import annotations

import pandas as pd
import pytest

from screener_v33 import smc
from screener_v33.spot_v4 import unified_opportunity_v1 as u
from screener_v33.spot_v4 import lane_parent_thesis_lifecycle_v1 as l

STAGES = {
    "PRE_GAINER", "EARLY_IGNITION", "ACTIVE_MOVER", "HEALTHY_PULLBACK",
    "SECOND_LEG_REACCELERATION", "POST_EXPANSION",
    "POST_EXPANSION_REJECTION", "FAILED_IGNITION",
}
PATTERNS = {
    "DOUBLE_BOTTOM": (smc.double_reversal_pattern, "BULLISH"),
    "DOUBLE_TOP": (smc.double_reversal_pattern, "BEARISH"),
    "INVERSE_HEAD_AND_SHOULDERS": (smc.head_shoulders_reversal_pattern, "BULLISH"),
    "HEAD_AND_SHOULDERS": (smc.head_shoulders_reversal_pattern, "BEARISH"),
    "FALLING_WEDGE": (smc.wedge_reversal_pattern, "BULLISH"),
    "RISING_WEDGE": (smc.wedge_reversal_pattern, "BEARISH"),
    "BULLISH_FLAG": (smc.flag_continuation_pattern, "BULLISH"),
    "BEARISH_FLAG": (smc.flag_continuation_pattern, "BEARISH"),
    "ASCENDING_TRIANGLE": (smc.triangle_continuation_pattern, "BULLISH"),
    "DESCENDING_TRIANGLE": (smc.triangle_continuation_pattern, "BEARISH"),
    "CUP_AND_HANDLE": (smc.cup_handle_pattern, "BULLISH"),
    "BEARISH_PENNANT": (smc.bearish_pennant_pattern, "BEARISH"),
    "SYMMETRICAL_TRIANGLE": (smc.symmetrical_consolidation_pattern, "UNRESOLVED"),
    "SYMMETRICAL_PENNANT": (smc.symmetrical_consolidation_pattern, "UNRESOLVED"),
}
TIMES = ("5m", "15m", "1h", "4h", "1d")
SOURCE = "2026-10-13T00:00:00Z"


def test_exact_8_stage_names_and_transitions_not_mandatory_order():
    assert u.MOVEMENT_STAGES_V1 == STAGES
    assert set(u.MOVEMENT_EVENT_STAGE_V1.values()) == STAGES
    assert set(u.MOVEMENT_EVENT_STAGE_V1) == {
        "BASE_CONFIRMED", "FIRST_RECLAIM_ACCEPTED",
        "IMPULSE_CONTINUATION_ACCEPTED", "PULLBACK_SUPPORT_HELD",
        "SECOND_LEG_RECLAIM_ACCEPTED", "EXPANSION_EXTENDED",
        "EXPANSION_REJECTED", "IGNITION_FAILED",
    }
    assert u._MOVEMENT_TRANSITIONS["SECOND_LEG_RECLAIM_ACCEPTED"] == {"HEALTHY_PULLBACK"}
    assert "FAILED_IGNITION" not in u._MOVEMENT_TRANSITIONS["FIRST_RECLAIM_ACCEPTED"]
    assert "ACTIVE_MOVER" in u._MOVEMENT_TRANSITIONS["PULLBACK_SUPPORT_HELD"]


def test_exact_14_pattern_label_catalog_and_no_auto_spot_short():
    assert set(PATTERNS) == l._LANE_PATTERN_LABELS
    assert len(PATTERNS) == 14
    assert "SHORT" not in l._LANE_PATTERN_DIRECTIONS


@pytest.mark.parametrize("label", sorted(PATTERNS))
@pytest.mark.parametrize("timeframe", TIMES)
def test_no_closed_candles_must_be_unavailable_not_buy_or_short(label, timeframe):
    func, expected_dir = PATTERNS[label]
    empty = pd.DataFrame(columns=[
        "open", "high", "low", "close", "volume", "close_time",
    ])
    kwargs = {"pattern_label": label} if "pattern_label" in func.__code__.co_varnames else {}
    observed = func(empty, timeframe=timeframe, as_of=SOURCE, **kwargs)
    assert observed["pattern_label"] == label
    assert observed["timeframe"] == timeframe
    assert observed["direction"] == expected_dir
    assert observed["pattern_status"] == "UNAVAILABLE"
    assert observed["decision_authority"] == "NONE"
    assert observed["execution_effect"] == "NONE"
    assert observed["ready_mutation"] is False
    assert observed["paper_mutation"] is False
    assert observed["live_order_change"] is False
    assert not observed.get("confirmation_close_time")


def test_three_lane_clock_owners_exact_and_source_only():
    assert l.LANE_PATTERN_SOURCE_TIMEFRAMES_V1 == {
        "FAST": ("15m", "1h"),
        "MEDIUM": ("4h", "1h"),
        "SWING": ("1d", "4h"),
    }
    assert l._LANE_PATTERN_STATUSES == {
        "FORMING", "CONFIRMED", "FAILED", "UNAVAILABLE",
    }
    assert l._LANE_PATTERN_DIRECTIONS == {
        "BULLISH", "BEARISH", "UNRESOLVED",
    }


def test_watch_binds_to_real_market_identity_or_stays_wait():
    result = l.build_lane_pattern_confluence_watch_v1(
        native_htf={}, opportunity_id="UO-TEST", market_context_id="MC-TEST",
        episode_index=1, symbol="TESTUSDT", market_data_as_of=SOURCE,
        evaluated_at=SOURCE, generation_id=None,
    )
    assert result["status"] == "WAIT_CAUSAL_SOURCE"
    assert result["lanes"] == {}
    assert result["decision_authority"] == "NONE"
    assert result["ready_mutation"] is False
    assert result["paper_mutation"] is False
    assert result["be_mutation"] is False
    assert result["telegram_mutation"] is False
    assert result["live_order_change"] is False
