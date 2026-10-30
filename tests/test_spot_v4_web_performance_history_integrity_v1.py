from __future__ import annotations

import pytest

from spot_v4_web.adapter import Unavailable, _economic_position_projection


def _base(**overrides):
    row = {
        "fill_at": "2026-10-03T03:45:00Z",
        "state": "INVALID",
        "observed_at": "2026-10-03T07:35:00Z",
        "invalid_at": "2026-10-03T07:35:00Z",
        "first_hit_at": {"TP1": "2026-10-03T03:46:00Z"},
        "exit_plan": {"exit_policy_id": "FULL_TP1_V1"},
    }
    row.update(overrides)
    return row


def test_legacy_full_tp1_before_later_invalid_projects_economic_tp1():
    result = _economic_position_projection(_base())
    assert result["position_state"] == "CLOSED_TP1"
    assert result["position_closed_at"] == "2026-10-03T03:46:00Z"
    assert result["projection_source"] == "LEGACY_DERIVED"
    assert result["economic_terminal"] is True


def test_legacy_invalid_before_tp1_projects_invalid():
    result = _economic_position_projection(_base(
        invalid_at="2026-10-03T03:45:30Z",
        first_hit_at={"TP1": "2026-10-03T03:46:00Z"},
    ))
    assert result["position_state"] == "CLOSED_INVALID"
    assert result["position_closed_at"] == "2026-10-03T03:45:30Z"
    assert result["projection_source"] == "LEGACY_DERIVED"


def test_persisted_modern_state_must_match_projection():
    with pytest.raises(Unavailable, match="PAPER_ECONOMIC_STATE_MISMATCH"):
        _economic_position_projection(_base(
            position_state="CLOSED_INVALID",
            position_closed_at="2026-10-03T07:35:00Z",
        ))


def test_persisted_modern_closed_time_must_match_projection():
    with pytest.raises(Unavailable, match="PAPER_ECONOMIC_CLOSE_TIME_MISMATCH"):
        _economic_position_projection(_base(
            position_state="CLOSED_TP1",
            position_closed_at="2026-10-03T03:47:00Z",
        ))


def test_open_fill_without_close_event_stays_open():
    result = _economic_position_projection(_base(
        state="OPEN",
        observed_at="2026-10-03T03:45:00Z",
        invalid_at=None,
        first_hit_at={},
        exit_plan={"exit_policy_id": "FULL_TP1_V1"},
    ))
    assert result["position_state"] == "OPEN"
    assert result["position_closed_at"] is None
    assert result["economic_terminal"] is False


def test_standard_60_20_partial_tp1_projects_as_active_economic_state():
    result = _economic_position_projection(_base(
        state="TP1_HIT",
        invalid_at=None,
        first_hit_at={"TP1": "2026-10-03T03:46:00Z"},
        exit_plan={"exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1"},
        position_state="PARTIAL_TP1_60",
        position_closed_at=None,
    ))
    assert result["position_state"] == "PARTIAL_TP1_60"
    assert result["position_closed_at"] is None
    assert result["close_reason"] == "STANDARD_60_TP1_REALIZED_REMAINING_40"
    assert result["projection_source"] == "PERSISTED"
    assert result["economic_terminal"] is False


def test_standard_60_20_tp2_projects_runner_active_and_tp3_does_not_close():
    result = _economic_position_projection(_base(
        state="RUNNER_ACTIVE",
        invalid_at=None,
        first_hit_at={
            "TP1": "2026-10-03T03:46:00Z",
            "TP2": "2026-10-03T03:50:00Z",
            "TP3": "2026-10-03T04:10:00Z",
        },
        exit_plan={"exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1"},
        position_state="RUNNER_ACTIVE_20",
        position_closed_at=None,
    ))
    assert result["position_state"] == "RUNNER_ACTIVE_20"
    assert result["position_closed_at"] is None
    assert result["close_reason"] == "STANDARD_60_20_RUNNER_ACTIVE_AFTER_TP2"
    assert result["projection_source"] == "PERSISTED"
    assert result["economic_terminal"] is False


def test_standard_runner_persisted_state_without_tp2_fails_closed():
    with pytest.raises(Unavailable, match="PAPER_ECONOMIC_STATE_MISMATCH"):
        _economic_position_projection(_base(
            state="RUNNER_ACTIVE",
            invalid_at=None,
            first_hit_at={"TP1": "2026-10-03T03:46:00Z"},
            exit_plan={"exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1"},
            position_state="RUNNER_ACTIVE_20",
            position_closed_at=None,
        ))
