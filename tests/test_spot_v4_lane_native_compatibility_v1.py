from __future__ import annotations

from unittest.mock import patch

from screener_v33.spot_v4.lane_native_compatibility_v1 import (
    evaluate_lane_native_compatibility,
)
from tests.test_spot_v4_final_qualification_evidence_v1 import _build


def _tf(
    *,
    high="HH",
    low="HL",
    bias="BULLISH",
    direction="BULLISH",
    kind="BOS",
    long_invalid=97.0,
    short_invalid=103.0,
):
    return {
        "status": "PASS",
        "available": True,
        "causal_boundary_verified": True,
        "closed_bar_cutoff": "2026-09-22T11:45:00Z",
        "structure": {
            "latest_high_label": high,
            "latest_low_label": low,
            "bias": bias,
            "last_event": {
                "direction": direction,
                "kind": kind,
                "level": 100.0,
                "event_at": "2026-09-22T11:30:00Z",
            },
        },
        "support_demand": {
            "nearest_support": {
                "origin_at": "2026-09-22T10:00:00Z",
                "available_at": "2026-09-22T10:15:00Z",
            },
            "nearest_resistance": {
                "origin_at": "2026-09-22T10:00:00Z",
                "available_at": "2026-09-22T10:15:00Z",
            },
            "structural_invalid_long": long_invalid,
            "structural_invalid_short": short_invalid,
        },
    }


def _packet(*, one_h=None, four_h=None, one_d=None, complete=True):
    return {
        "model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
        "schema_version": "1.0.0",
        "status": "PASS" if complete else "WAIT_HTF_STRUCTURE",
        "complete": complete,
        "causal_boundary_verified": complete,
        "timeframes": {
            "1h": one_h or _tf(),
            "4h": four_h or _tf(),
            "1d": one_d or _tf(),
        },
        "structure_signature": [],
    }


def _matrix(cell):
    return {
        "FAST_BREAKOUT": {"matched": cell == "FAST_BREAKOUT"},
        "FAST_PULLBACK": {"matched": False},
        "FAST_MOMENTUM": {"matched": cell == "FAST_MOMENTUM"},
        "MEDIUM_BREAKOUT": {"matched": cell == "MEDIUM_BREAKOUT"},
        "MEDIUM_PULLBACK": {"matched": False},
        "MEDIUM_MOMENTUM": {"matched": cell == "MEDIUM_MOMENTUM"},
        "MEDIUM_TREND_FOLLOWING": {"matched": cell == "MEDIUM_TREND_FOLLOWING"},
        "SWING_BREAKOUT": {"matched": cell == "SWING_BREAKOUT"},
        "SWING_PULLBACK": {"matched": False},
        "SWING_MOMENTUM": {"matched": cell == "SWING_MOMENTUM"},
        "SWING_TREND_FOLLOWING": {"matched": False},
    }


def test_fast_lane_does_not_gain_new_htf_blocker():
    result = evaluate_lane_native_compatibility(
        candidate_lane="FAST",
        side="LONG",
        native_htf_structure={"status": "WAIT_HTF_STRUCTURE", "complete": False},
    )
    assert result["compatible"] is True
    assert result["status"] == "PASS_NOT_REQUIRED_FAST"
    assert result["required_timeframes"] == []


def test_medium_requires_supportive_4h_and_1h():
    result = evaluate_lane_native_compatibility(
        candidate_lane="MEDIUM",
        side="LONG",
        native_htf_structure=_packet(),
    )
    assert result["compatible"] is True
    assert result["status"] == "PASS"
    assert result["required_timeframes"] == ["4h", "1h"]
    assert result["timeframe_states"]["4h"]["state"] == "SUPPORTIVE"
    assert result["timeframe_states"]["1h"]["state"] == "SUPPORTIVE"


def test_medium_fails_closed_when_4h_thesis_is_opposed():
    bearish = _tf(high="LH", low="LL", bias="BEARISH", direction="BEARISH")
    result = evaluate_lane_native_compatibility(
        candidate_lane="MEDIUM",
        side="LONG",
        native_htf_structure=_packet(four_h=bearish),
    )
    assert result["compatible"] is False
    assert result["status"] == "WAIT_LANE_STRUCTURE"
    assert "MEDIUM_NATIVE_HTF_THESIS_OPPOSED" in result["reason_codes"]
    assert "OPPOSED_4H" in result["reason_codes"]


def test_swing_requires_supportive_d1_and_4h():
    result = evaluate_lane_native_compatibility(
        candidate_lane="SWING",
        side="LONG",
        native_htf_structure=_packet(),
    )
    assert result["compatible"] is True
    assert result["required_timeframes"] == ["1d", "4h"]


def test_strong_4h_alone_cannot_manufacture_swing():
    mixed_d1 = _tf(high="HH", low="LL", bias="NEUTRAL", direction="", kind="")
    result = evaluate_lane_native_compatibility(
        candidate_lane="SWING",
        side="LONG",
        native_htf_structure=_packet(one_d=mixed_d1),
    )
    assert result["compatible"] is False
    assert result["status"] == "WAIT_LANE_STRUCTURE"
    assert "SWING_NATIVE_HTF_THESIS_NOT_CONFIRMED" in result["reason_codes"]
    assert "MIXED_1D" in result["reason_codes"]


def test_medium_candidate_is_promoted_only_after_native_htf_pass():
    with (
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
            return_value=_matrix("MEDIUM_TREND_FOLLOWING"),
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.build_native_htf_structure",
            return_value=_packet(),
        ),
    ):
        row = _build()["contexts"][0]

    assert row["candidate_lane"] == "MEDIUM"
    assert row["lane"] == "MEDIUM"
    assert row["causal_identity_verified"] is True
    assert row["evidence_status"] == "IDENTITY_EVIDENCE_VERIFIED"
    assert row["lane_structure_compatibility"]["status"] == "PASS"
    assert [item["timeframe"] for item in row["lane_native_invalidation_candidates"]] == [
        "1h",
        "4h",
        "1d",
    ]
    assert all(
        item["provenance"] == "S2_NATIVE_HTF_SNR_BUFFERED_STRUCTURE"
        for item in row["lane_native_invalidation_candidates"]
    )
    assert "LANE_NATIVE_HTF_COMPATIBILITY_PASS" in row["reason_codes"]


def test_medium_candidate_waits_when_native_4h_is_bearish():
    bearish = _tf(high="LH", low="LL", bias="BEARISH", direction="BEARISH")
    with (
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
            return_value=_matrix("MEDIUM_TREND_FOLLOWING"),
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.build_native_htf_structure",
            return_value=_packet(four_h=bearish),
        ),
    ):
        row = _build()["contexts"][0]

    assert row["candidate_lane"] == "MEDIUM"
    assert row["candidate_strategy_id"] == "TREND_FOLLOWING"
    assert row["lane"] is None
    assert row["strategy_id"] is None
    assert row["causal_identity_verified"] is False
    assert row["evidence_status"] == "WAIT_LANE_STRUCTURE"
    assert "MEDIUM_NATIVE_HTF_THESIS_OPPOSED" in row["reason_codes"]


def test_swing_candidate_waits_without_d1_confirmation_even_with_swing_matrix_match():
    mixed_d1 = _tf(high="HH", low="LL", bias="NEUTRAL", direction="", kind="")
    with (
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
            return_value=_matrix("SWING_MOMENTUM"),
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.build_native_htf_structure",
            return_value=_packet(one_d=mixed_d1),
        ),
    ):
        row = _build()["contexts"][0]

    assert row["candidate_lane"] == "SWING"
    assert row["lane"] is None
    assert row["causal_identity_verified"] is False
    assert row["evidence_status"] == "WAIT_LANE_STRUCTURE"
    assert "SWING_NATIVE_HTF_THESIS_NOT_CONFIRMED" in row["reason_codes"]


def test_swing_candidate_promotes_when_d1_and_4h_are_supportive():
    with (
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
            return_value=_matrix("SWING_MOMENTUM"),
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.build_native_htf_structure",
            return_value=_packet(),
        ),
    ):
        row = _build()["contexts"][0]

    assert row["candidate_lane"] == "SWING"
    assert row["lane"] == "SWING"
    assert row["causal_identity_verified"] is True
    assert row["lane_structure_compatibility"]["status"] == "PASS"
