from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.targets_v2 import (
    build_adaptive_target_ladder_v2,
    replay_as_dict,
    replay_target_ladder_v2,
    target_profile_v2,
)


def ts(minutes: int) -> str:
    return (datetime(2026, 8, 8, 0, 0, tzinfo=UTC) + timedelta(minutes=minutes)).isoformat()


def canonical_row(**updates):
    row = {
        "canonical_ready": True,
        "status": "READY_SIGNAL",
        "entry_reference": 100.0,
        "invalid_below": 98.0,
        "structure_valid": True,
        "trigger_valid": True,
        "atr_15m_pct": 2.0,
        "research_plan": {
            "entry_reference": 100.0,
            "entry_zone": [99.7, 100.3],
            "invalid_below": 98.0,
            "tp1": 104.0,
        },
        "support_resistance": {
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "nearest_resistance": None,
        },
    }
    row.update(updates)
    return row


def bar(open_min: int, close_min: int, *, op: float, high: float, low: float, close: float = 100.0):
    return {
        "open_time": ts(open_min),
        "close_time": ts(close_min),
        "open": op,
        "high": high,
        "low": low,
        "close": close,
    }


def test_continuation_open_room_builds_six_target_shadow_ladder_and_preserves_tp1() -> None:
    ladder = build_adaptive_target_ladder_v2(canonical_row())
    assert ladder["valid"] is True
    assert ladder["canonical_tp1_preserved"] is True
    assert ladder["targets"][0]["price"] == 104.0
    assert ladder["targets"][0]["kind"] == "CANONICAL_TP1"
    assert ladder["target_profile"]["profile"] == "CONTINUATION"
    assert ladder["target_count"] == 6
    assert ladder["runner"]["eligible_shadow"] is True


def test_p1_score_and_tier_are_ignored_by_target_builder() -> None:
    base = build_adaptive_target_ladder_v2(canonical_row())
    polluted = build_adaptive_target_ladder_v2(canonical_row(
        p1_score=99.0,
        p1_tier="P1_HIGH_PRIORITY",
        opportunity_score=1.0,
        opportunity_tier="P1_LOW_EDGE",
    ))
    assert polluted["targets"] == base["targets"]
    assert polluted["target_profile"] == base["target_profile"]
    assert polluted["p1_fields_used"] == []
    assert set(polluted["p1_fields_present_but_ignored"]) == {
        "opportunity_score", "opportunity_tier", "p1_score", "p1_tier"
    }


def test_finite_room_uses_structural_targets_without_synthetic_extension() -> None:
    row = canonical_row(
        support_resistance={
            "room_state": "PASS",
            "nearest_resistance": {"bottom": 108.0, "top": 108.5, "timeframe": "1h", "strength_score": 8},
            "by_timeframe": {
                "1h": {"zones": [
                    {"direction": "RESISTANCE", "state": "ACTIVE", "strength_score": 8, "bottom": 108.0, "top": 108.5},
                    {"direction": "RESISTANCE", "state": "ACTIVE", "strength_score": 9, "bottom": 120.0, "top": 121.0},
                ]},
            },
        }
    )
    ladder = build_adaptive_target_ladder_v2(row)
    assert ladder["open_room_unbounded"] is False
    assert ladder["canonical_tp1_preserved"] is True
    assert ladder["target_count"] >= 3
    assert all(item["kind"] != "MEASUREMENT_EXTENSION" for item in ladder["targets"])
    assert ladder["targets"][0]["price"] == 104.0


def test_non_continuation_profile_does_not_receive_open_room_measurement_extensions() -> None:
    row = canonical_row(structure_valid=False, trigger_valid=False)
    profile = target_profile_v2(row)
    assert profile["profile"] == "NORMAL"
    ladder = build_adaptive_target_ladder_v2(row)
    assert ladder["target_count"] == 1
    assert ladder["runner"]["eligible_shadow"] is False


def test_fill_bar_high_is_excluded_from_target_evidence() -> None:
    targets = [{"level": 1, "price": 104.0}, {"level": 2, "price": 108.0}]
    replay = replay_target_ladder_v2(
        [
            bar(1, 2, op=100.0, high=110.0, low=99.0),
            bar(2, 3, op=100.0, high=101.0, low=97.0),
        ],
        signal_at=ts(0),
        entry_reference=100.0,
        entry_zone=[99.7, 100.3],
        stop=98.0,
        targets=targets,
    )
    out = replay_as_dict(replay)
    assert out["filled"] is True
    assert out["fill_bar_evidence_excluded"] is True
    assert out["highest_tp_hit"] == 0
    assert out["state"] == "STOP_BEFORE_TP1"


def test_same_bar_new_target_and_stop_is_ambiguous_and_not_credited() -> None:
    targets = [{"level": 1, "price": 104.0}, {"level": 2, "price": 108.0}]
    replay = replay_as_dict(replay_target_ladder_v2(
        [
            bar(1, 2, op=100.0, high=101.0, low=99.0),
            bar(2, 3, op=100.0, high=105.0, low=97.5),
        ],
        signal_at=ts(0),
        entry_reference=100.0,
        entry_zone=[99.7, 100.3],
        stop=98.0,
        targets=targets,
    ))
    assert replay["state"] == "TARGET_STOP_SAME_BAR_AMBIGUOUS"
    assert replay["highest_tp_hit"] == 0
    assert replay["same_bar_target_stop_ambiguity_count"] == 1


def test_target_depth_and_post_tp1_next_bar_extension_are_measured() -> None:
    targets = [{"level": 1, "price": 104.0}, {"level": 2, "price": 108.0}]
    replay = replay_as_dict(replay_target_ladder_v2(
        [
            bar(1, 2, op=100.0, high=101.0, low=99.0),
            bar(2, 3, op=101.0, high=105.0, low=99.0),
            bar(3, 4, op=105.0, high=110.0, low=102.0),
            bar(4, 5, op=109.0, high=112.0, low=106.0),
        ],
        signal_at=ts(0),
        entry_reference=100.0,
        entry_zone=[99.7, 100.3],
        stop=98.0,
        targets=targets,
    ))
    assert replay["highest_tp_hit"] == 2
    assert replay["first_hit_at"]["1"] == ts(3)
    assert replay["first_hit_at"]["2"] == ts(4)
    assert replay["post_tp1_next_bar_mfe_pct"] > 5.0
    assert replay["final_target_excess_pct"] > 3.0


def test_invalid_canonical_geometry_fails_closed() -> None:
    ladder = build_adaptive_target_ladder_v2(canonical_row(invalid_below=101.0, research_plan={"invalid_below": 101.0, "tp1": 104.0}))
    assert ladder["valid"] is False
    assert ladder["reason"] == "CANONICAL_GEOMETRY_INVALID"
    assert ladder["targets"] == []
