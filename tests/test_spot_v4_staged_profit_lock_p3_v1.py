from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.lifecycle_v2 import (
    HALF_REACHED_R_LOCK,
    PREVIOUS_MILESTONE_LOCK,
    QUARTER_REACHED_R_LOCK,
    full_tp1_or_stop_benchmark,
    normalized_net_return_pct,
    replay_post_tp1_runner,
)


def ts(minutes: int) -> str:
    return (datetime(2026, 8, 8, tzinfo=UTC) + timedelta(minutes=minutes)).isoformat()


def bar(i: int, *, high: float, low: float, close: float, open_: float | None = None) -> dict:
    # Default the synthetic open to the close so every fixture remains internally
    # valid OHLC unless a test explicitly models a gap.  The earlier fixed
    # open=100 default produced impossible bars such as open < low and caused the
    # conservative gap-through path to fire for the wrong reason.
    effective_open = close if open_ is None else open_
    assert low <= effective_open <= high
    assert low <= close <= high
    return {
        "open_time": ts(i * 5),
        "close_time": ts((i + 1) * 5),
        "open": effective_open,
        "high": high,
        "low": low,
        "close": close,
    }


def targets() -> list[dict]:
    return [
        {"level": 1, "price": 104.0},
        {"level": 2, "price": 108.0},
        {"level": 3, "price": 112.0},
    ]


def test_tp1_arms_break_even_only_from_next_bar() -> None:
    result = replay_post_tp1_runner(
        [
            bar(0, high=104.5, low=99.0, close=103.5),
            bar(1, high=104.2, low=99.8, close=100.5),
        ],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=PREVIOUS_MILESTONE_LOCK,
    )
    assert result.state == "RUNNER_LOCK_EXIT"
    assert result.tp1_bar_index == 0
    assert result.runner_exit_price == 100.0
    assert result.highest_tp_reached == 1


def test_previous_milestone_policy_handles_first_target_and_locks_tp1_after_tp2() -> None:
    result = replay_post_tp1_runner(
        [
            bar(0, high=104.5, low=99.0, close=104.0),
            bar(1, high=108.5, low=100.5, close=108.0),
            bar(2, high=108.0, low=103.5, close=104.0),
        ],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=PREVIOUS_MILESTONE_LOCK,
    )
    assert result.state == "RUNNER_LOCK_EXIT"
    assert result.highest_tp_reached == 2
    assert result.runner_exit_price == 104.0


def test_half_reached_r_lock_tightens_monotonically() -> None:
    result = replay_post_tp1_runner(
        [
            bar(0, high=104.5, low=99.0, close=104.0),
            bar(1, high=112.5, low=100.5, close=112.0),
            bar(2, high=112.0, low=105.5, close=106.0),
        ],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=HALF_REACHED_R_LOCK,
    )
    assert result.highest_tp_reached == 3
    assert result.runner_exit_price == 106.0


def test_quarter_reached_r_lock_after_tp2_is_above_break_even() -> None:
    result = replay_post_tp1_runner(
        [
            bar(0, high=104.5, low=99.0, close=104.0),
            bar(1, high=108.5, low=100.5, close=108.0),
            bar(2, high=108.0, low=101.5, close=102.0),
        ],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=QUARTER_REACHED_R_LOCK,
    )
    assert result.highest_tp_reached == 2
    assert result.runner_exit_price == 102.0


def test_existing_lock_wins_over_same_bar_new_target_and_marks_ambiguity() -> None:
    result = replay_post_tp1_runner(
        [
            bar(0, high=104.5, low=99.0, close=104.0),
            bar(1, high=108.5, low=100.5, close=108.0),
            bar(2, high=112.5, low=103.5, close=110.0),
        ],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=PREVIOUS_MILESTONE_LOCK,
    )
    assert result.state == "RUNNER_LOCK_EXIT"
    assert result.runner_exit_price == 104.0
    assert result.highest_tp_reached == 2
    assert result.same_bar_ambiguity_count == 1


def test_gap_through_active_lock_uses_bar_open_conservatively() -> None:
    result = replay_post_tp1_runner(
        [
            bar(0, high=104.5, low=99.0, close=104.0),
            bar(1, high=108.5, low=100.5, close=108.0),
            # TP2 has armed a 104 lock for this bar, but price gaps through it.
            # A stop-market cannot be assumed to fill at the skipped 104 level.
            bar(2, high=103.0, low=99.0, close=101.0, open_=100.0),
        ],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=PREVIOUS_MILESTONE_LOCK,
    )
    assert result.state == "RUNNER_LOCK_EXIT"
    assert result.highest_tp_reached == 2
    assert result.active_lock == 104.0
    assert result.runner_exit_price == 100.0


def test_window_end_marks_runner_to_last_close() -> None:
    result = replay_post_tp1_runner(
        [
            bar(0, high=104.5, low=99.0, close=104.0),
            bar(1, high=108.5, low=100.5, close=108.0),
            bar(2, high=110.0, low=104.5, close=109.0),
        ],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=PREVIOUS_MILESTONE_LOCK,
    )
    assert result.state == "WINDOW_END"
    assert result.runner_exit_price == 109.0
    assert result.highest_tp_reached == 2


def test_stop_before_tp1_never_activates_runner() -> None:
    result = replay_post_tp1_runner(
        [bar(0, high=103.0, low=97.5, close=98.0)],
        entry=100.0,
        stop=98.0,
        targets=targets(),
        policy=HALF_REACHED_R_LOCK,
    )
    assert result.state == "STOP_BEFORE_TP1"
    assert result.highest_tp_reached == 0
    assert result.tp1_bar_index is None


def test_partial_runner_net_return_compares_against_full_tp1_reference() -> None:
    benchmark = full_tp1_or_stop_benchmark(
        entry=100.0, stop=98.0, tp1=104.0, canonical_outcome="TP1_FIRST", fee_rate=0.001
    )
    runner = normalized_net_return_pct(
        entry=100.0,
        stop=98.0,
        tp1=104.0,
        canonical_outcome="TP1_FIRST",
        runner_exit=112.0,
        tp1_fraction=0.5,
        fee_rate=0.001,
    )
    assert benchmark["scored"] is True
    assert runner["scored"] is True
    assert runner["net_return_pct"] > benchmark["net_return_pct"]
