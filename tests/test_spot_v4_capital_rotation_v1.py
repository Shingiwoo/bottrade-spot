from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.capital_rotation_v1 import (
    DailySeries,
    build_historical_memory_snapshot,
    historical_memory_row,
    percentile_rank,
    weighted_acceleration,
)


DAY_MS = 24 * 60 * 60 * 1000


def _daily_rows(
    start: datetime,
    days: int,
    *,
    start_close: float = 100.0,
    daily_step: float = 1.0,
):
    rows = []
    for idx in range(days):
        open_at = start + timedelta(days=idx)
        open_ms = int(open_at.timestamp() * 1000)
        close_ms = open_ms + DAY_MS - 1
        close = start_close + daily_step * idx
        rows.append(
            {
                "open_time_ms": open_ms,
                "close_time_ms": close_ms,
                "close": close,
            }
        )
    return rows


def test_four_30d_blocks_are_causal_and_non_overlapping():
    start = datetime(2025, 8, 1, tzinfo=UTC)
    rows = _daily_rows(start, 220, start_close=100.0, daily_step=1.0)
    coin = DailySeries(rows)
    btc = DailySeries(_daily_rows(start, 220, start_close=1000.0, daily_step=0.5))
    observed = int((start + timedelta(days=180)).timestamp() * 1000) - 1

    row = historical_memory_row(
        symbol="AAAUSDT",
        coin_series=coin,
        btc_series=btc,
        observed_at_ms=observed,
    )

    blocks = row["history"]["blocks"]
    assert len(blocks) == 4
    assert row["history"]["periods_available"] == 4
    assert row["history"]["history_coverage"] == 1.0
    assert row["history"]["history_confidence"] == "FULL"
    assert row["provenance"]["no_lookahead"] is True
    assert row["provenance"]["max_source_timestamp_ms"] <= observed

    for idx in range(3):
        assert blocks[idx]["start_target_at"] == blocks[idx + 1]["end_target_at"]
    assert all(block["return_pct"] is not None for block in blocks)


def test_new_listing_does_not_receive_synthetic_history():
    start = datetime(2026, 1, 1, tzinfo=UTC)
    coin = DailySeries(_daily_rows(start, 75, start_close=10.0, daily_step=0.1))
    btc = DailySeries(
        _daily_rows(
            datetime(2025, 8, 1, tzinfo=UTC),
            260,
            start_close=1000.0,
            daily_step=0.5,
        )
    )
    observed = int((start + timedelta(days=74, hours=23)).timestamp() * 1000)

    row = historical_memory_row(
        symbol="NEWUSDT",
        coin_series=coin,
        btc_series=btc,
        observed_at_ms=observed,
    )

    assert row["history"]["periods_available"] < 3
    assert row["history"]["history_confidence"] in {"LOW", "INSUFFICIENT"}
    assert row["history"]["return_30d_3"] is None


def test_future_candle_cannot_change_frozen_snapshot():
    start = datetime(2025, 8, 1, tzinfo=UTC)
    base_coin_rows = _daily_rows(start, 220, start_close=10.0, daily_step=0.05)
    btc_rows = _daily_rows(start, 240, start_close=1000.0, daily_step=0.5)
    observed_dt = start + timedelta(days=180)
    observed = int(observed_dt.timestamp() * 1000) - 1

    base = build_historical_memory_snapshot(
        {
            "BTCUSDT": DailySeries(btc_rows),
            "AAAUSDT": DailySeries(base_coin_rows),
        },
        observed_at_ms=observed,
    )

    future_open = observed_dt + timedelta(days=5)
    future_open_ms = int(future_open.timestamp() * 1000)
    future_row = {
        "open_time_ms": future_open_ms,
        "close_time_ms": future_open_ms + DAY_MS - 1,
        "close": 1_000_000.0,
    }
    with_future = build_historical_memory_snapshot(
        {
            "BTCUSDT": DailySeries(btc_rows),
            "AAAUSDT": DailySeries([*base_coin_rows, future_row]),
        },
        observed_at_ms=observed,
    )

    assert base["rows"] == with_future["rows"]
    assert with_future["no_lookahead"] is True
    assert with_future["max_source_timestamp_ms"] <= observed


def test_inactive_historical_symbol_is_observable_but_not_ranked_active():
    start = datetime(2025, 8, 1, tzinfo=UTC)
    btc = DailySeries(_daily_rows(start, 260, start_close=1000.0, daily_step=1.0))
    old = DailySeries(_daily_rows(start, 150, start_close=5.0, daily_step=0.01))
    active = DailySeries(_daily_rows(start, 260, start_close=20.0, daily_step=0.1))
    observed = int((start + timedelta(days=220)).timestamp() * 1000) - 1

    snapshot = build_historical_memory_snapshot(
        {"BTCUSDT": btc, "OLDUSDT": old, "ACTIVEUSDT": active},
        observed_at_ms=observed,
    )

    rows = {row["symbol"]: row for row in snapshot["rows"]}
    assert rows["OLDUSDT"]["active_at_snapshot"] is False
    assert rows["OLDUSDT"]["history"]["trajectory_score"] is None
    assert rows["ACTIVEUSDT"]["active_at_snapshot"] is True
    assert any(
        gap["symbol"] == "OLDUSDT"
        and gap["reason"] == "INACTIVE_OR_STALE_AT_SNAPSHOT"
        for gap in snapshot["coverage_gaps"]
    )


def test_weighted_acceleration_supports_three_blocks_but_not_two():
    assert weighted_acceleration([30.0, 20.0, 10.0, None]) is not None
    assert weighted_acceleration([30.0, 20.0, None, None]) is None


def test_percentile_rank_is_deterministic_with_ties_and_missing_values():
    scores = percentile_rank([10.0, 20.0, 20.0, None, 40.0])
    assert scores[0] == 12.5
    assert scores[1] == 50.0
    assert scores[2] == 50.0
    assert scores[3] is None
    assert scores[4] == 87.5
