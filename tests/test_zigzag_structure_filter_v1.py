from __future__ import annotations

import pandas as pd

from screener_v33.smc import alternating_swing_chain


def _frame(highs: list[float], lows: list[float]) -> pd.DataFrame:
    rows = []
    base = pd.Timestamp("2026-09-14T00:00:00Z")
    for i, (high, low) in enumerate(zip(highs, lows)):
        open_time = base + pd.Timedelta(minutes=5 * i)
        close_time = open_time + pd.Timedelta(minutes=5) - pd.Timedelta(milliseconds=1)
        mid = (high + low) / 2.0
        rows.append(
            {
                "open": mid,
                "high": high,
                "low": low,
                "close": mid,
                "open_time": open_time,
                "close_time": close_time,
            }
        )
    return pd.DataFrame(rows)


def test_alternating_chain_labels_hh_and_hl_from_confirmed_swings() -> None:
    frame = _frame(
        highs=[1.1, 3.1, 2.1, 4.1, 3.1, 5.1, 4.1],
        lows=[0.9, 2.9, 1.9, 3.9, 2.9, 4.9, 3.9],
    )

    result = alternating_swing_chain(frame, left=1, right=1)
    labels = [point["label"] for point in result["points"]]

    assert result["available"] is True
    assert labels == [None, None, "HH", "HL", "HH"]
    assert result["latest_high"]["label"] == "HH"
    assert result["latest_low"]["label"] == "HL"
    assert result["policy"] == "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1"


def test_same_side_pivots_keep_only_more_extreme_high() -> None:
    frame = _frame(
        highs=[1.0, 3.0, 2.0, 4.0, 3.0, 2.0],
        lows=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
    )

    result = alternating_swing_chain(frame, left=1, right=1)

    assert result["raw_pivot_count"] == 2
    assert result["retained_pivot_count"] == 1
    assert result["removed_same_side_count"] == 1
    assert result["points"][0]["kind"] == "HIGH"
    assert result["points"][0]["price"] == 4.0


def test_unconfirmed_tail_pivot_is_not_exposed() -> None:
    frame = _frame(
        highs=[1.0, 2.0, 1.5, 3.0, 5.0],
        lows=[0.5, 1.5, 1.0, 2.0, 4.0],
    )

    result = alternating_swing_chain(frame, left=1, right=1)

    assert all(point["index"] != 4 for point in result["points"])
    assert all(point["confirmed_index"] > point["index"] for point in result["points"])
