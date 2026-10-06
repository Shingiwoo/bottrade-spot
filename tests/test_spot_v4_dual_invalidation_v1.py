from __future__ import annotations

import pytest

from screener_v33.spot_v4.dual_invalidation_v1 import (
    LANE_EXECUTION_TIMEFRAMES,
    LANE_THESIS_TIMEFRAMES,
    build_native_htf_invalidation_candidates,
    risk_pct,
    select_candidate,
    select_thesis_invalidation,
)


def _snapshot(*, long_invalid, short_invalid=None, cutoff="2026-10-06T12:00:00Z"):
    return {
        "status": "PASS",
        "available": True,
        "causal_boundary_verified": True,
        "closed_bar_cutoff": cutoff,
        "structure": {
            "last_event": {
                "kind": "BOS",
                "direction": "BULLISH",
                "event_at": cutoff,
            }
        },
        "support_demand": {
            "nearest_support": {
                "origin_at": "2026-10-06T08:00:00Z",
                "available_at": "2026-10-06T10:00:00Z",
            },
            "nearest_resistance": {
                "origin_at": "2026-10-06T08:00:00Z",
                "available_at": "2026-10-06T10:00:00Z",
            },
            "structural_invalid_long": long_invalid,
            "structural_invalid_short": short_invalid,
        },
    }


def _packet():
    return {
        "status": "PASS",
        "complete": True,
        "causal_boundary_verified": True,
        "timeframes": {
            "1h": _snapshot(long_invalid=97.0, short_invalid=103.0),
            "4h": _snapshot(long_invalid=95.0, short_invalid=105.0),
            "1d": _snapshot(long_invalid=90.0, short_invalid=110.0),
        },
    }


def test_native_htf_candidates_persist_timeframe_anchor_and_provenance():
    candidates = build_native_htf_invalidation_candidates(
        native_htf_structure=_packet(),
        side="LONG",
    )
    assert [item["timeframe"] for item in candidates] == ["1h", "4h", "1d"]
    assert [item["anchor"]["price"] for item in candidates] == [97.0, 95.0, 90.0]
    assert all(item["scope"] == "NATIVE_HTF_STRUCTURE" for item in candidates)
    assert all(item["causal_boundary_verified"] is True for item in candidates)
    assert all(item["stop_widening"] == "FORBIDDEN" for item in candidates)
    assert all(item["automatic_stop_widening"] is False for item in candidates)
    assert candidates[0]["anchor"]["confirmed_at"] == "2026-10-06T10:00:00Z"
    assert candidates[0]["provenance"] == "S2_NATIVE_HTF_SNR_BUFFERED_STRUCTURE"


def test_native_htf_candidates_support_short_without_reusing_long_boundary():
    candidates = build_native_htf_invalidation_candidates(
        native_htf_structure=_packet(),
        side="SHORT",
    )
    assert [item["anchor"]["price"] for item in candidates] == [103.0, 105.0, 110.0]
    assert risk_pct(entry=100.0, anchor=103.0, side="SHORT") == pytest.approx(3.0)


def test_medium_execution_and_thesis_timeframes_are_distinct():
    assert LANE_EXECUTION_TIMEFRAMES["MEDIUM"] == ("15m", "5m")
    assert LANE_THESIS_TIMEFRAMES["MEDIUM"] == ("1h", "4h")
    assert LANE_EXECUTION_TIMEFRAMES["SWING"] == ("1h", "15m", "5m")
    assert LANE_THESIS_TIMEFRAMES["SWING"] == ("4h", "1d")


def test_medium_thesis_prefers_1h_and_passes_within_lane_cap():
    selected, meta = select_thesis_invalidation(
        lane="MEDIUM",
        candidates=build_native_htf_invalidation_candidates(
            native_htf_structure=_packet(), side="LONG"
        ),
        entry_reference=100.0,
        side="LONG",
        risk_ceiling_pct=3.5,
    )
    assert selected is not None
    assert selected["timeframe"] == "1h"
    assert selected["scope"] == "THESIS"
    assert selected["source_scope"] == "NATIVE_HTF_STRUCTURE"
    assert selected["anchor"]["price"] == pytest.approx(97.0)
    assert meta["selected_risk_pct"] == pytest.approx(3.0)
    assert meta["status"] == "PASS"
    assert meta["risk_gate_pass"] is True
    assert meta["automatic_stop_widening"] is False
    assert meta["economic_stop_mutation"] is False


def test_medium_thesis_too_far_waits_for_better_entry_without_widening_stop():
    packet = _packet()
    packet["timeframes"]["1h"] = _snapshot(long_invalid=94.0, short_invalid=106.0)
    selected, meta = select_thesis_invalidation(
        lane="MEDIUM",
        candidates=build_native_htf_invalidation_candidates(
            native_htf_structure=packet, side="LONG"
        ),
        entry_reference=100.0,
        side="LONG",
        risk_ceiling_pct=3.5,
    )
    assert selected is not None
    assert selected["timeframe"] == "1h"
    assert selected["risk_pct_from_entry"] == pytest.approx(6.0)
    assert meta["status"] == "WAIT_BETTER_ENTRY"
    assert meta["risk_gate_pass"] is False
    assert meta["reason"] == "THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP"
    assert selected["canonical_sl"] is False
    assert selected["stop_widening"] == "FORBIDDEN"


def test_swing_thesis_prefers_4h_and_d1_is_only_fallback():
    candidates = build_native_htf_invalidation_candidates(
        native_htf_structure=_packet(), side="LONG"
    )
    selected, meta = select_thesis_invalidation(
        lane="SWING",
        candidates=candidates,
        entry_reference=100.0,
        side="LONG",
        risk_ceiling_pct=5.0,
    )
    assert selected is not None
    assert selected["timeframe"] == "4h"
    assert selected["anchor"]["price"] == pytest.approx(95.0)
    assert meta["status"] == "PASS"
    assert meta["fallback_used"] is False

    d1_only = [item for item in candidates if item["timeframe"] == "1d"]
    fallback, fallback_meta = select_thesis_invalidation(
        lane="SWING",
        candidates=d1_only,
        entry_reference=100.0,
        side="LONG",
        risk_ceiling_pct=12.0,
    )
    assert fallback is not None
    assert fallback["timeframe"] == "1d"
    assert fallback_meta["fallback_used"] is True


def test_execution_selector_does_not_use_4h_as_medium_execution_stop():
    candidates = [
        {
            "scope": "EXECUTION",
            "timeframe": "5m",
            "anchor": {"price": 99.0, "timeframe": "5m"},
            "causal_boundary_verified": True,
        },
        {
            "scope": "EXECUTION",
            "timeframe": "15m",
            "anchor": {"price": 98.0, "timeframe": "15m"},
            "causal_boundary_verified": True,
        },
        {
            "scope": "LANE_THESIS_STRUCTURE",
            "timeframe": "4h",
            "anchor": {"price": 95.0, "timeframe": "4h"},
            "causal_boundary_verified": True,
        },
    ]
    selected, meta = select_candidate(
        candidates=candidates,
        allowed_timeframes=LANE_EXECUTION_TIMEFRAMES["MEDIUM"],
        entry_reference=100.0,
        side="LONG",
    )
    assert selected is not None
    assert selected["timeframe"] == "15m"
    assert meta["available_timeframes"] == ["15m", "5m"]
