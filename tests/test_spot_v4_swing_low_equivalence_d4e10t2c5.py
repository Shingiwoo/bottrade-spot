from __future__ import annotations

from typing import Any

import pandas as pd
import pytest

from scripts import (
    spot_continuation_rearm_research_v5 as v5,
)


def reference_confirmed_swing_lows(
    frame: Any,
    *,
    left: int,
    right: int,
) -> list[dict[str, Any]]:

    if (
        frame is None
        or getattr(frame, "empty", True)
    ):
        return []

    if not {
        "low",
        "close",
    }.issubset(set(frame.columns)):
        return []

    data = (
        frame.copy()
        .reset_index(drop=True)
    )

    lows = (
        data["low"]
        .astype(float)
        .tolist()
    )

    out: list[dict[str, Any]] = []

    if len(lows) < left + right + 1:
        return out

    time_col = (
        "close_time"
        if "close_time" in data.columns
        else "open_time"
    )

    for idx in range(
        left,
        len(data) - right,
    ):

        window = lows[
            idx - left:
            idx + right + 1
        ]

        current = float(lows[idx])

        if (
            current != min(window)
            or
            sum(
                1
                for x in window
                if float(x) == current
            )
            != 1
        ):
            continue

        confirmed_idx = idx + right

        post_confirm = data.iloc[
            confirmed_idx + 1:
        ]

        close_broken = bool(
            not post_confirm.empty
            and (
                post_confirm["close"]
                .astype(float)
                < current
            ).any()
        )

        out.append(
            {
                "pivot_index":
                    idx,

                "confirmed_index":
                    confirmed_idx,

                "price":
                    current,

                "pivot_at":
                    v5._iso(
                        data.iloc[idx]
                        .get(time_col)
                    ),

                "confirmed_at":
                    v5._iso(
                        data.iloc[
                            confirmed_idx
                        ].get(time_col)
                    ),

                "close_broken_after_confirmation":
                    close_broken,

                "bars_since_confirmation":
                    (
                        len(data)
                        - 1
                        - confirmed_idx
                    ),
            }
        )

    return out


def make_frame(
    lows: list[Any],
    closes: list[Any],
) -> pd.DataFrame:
    """Synthetic close-time fixture without timedelta arithmetic."""

    count = len(lows)

    times = pd.date_range(
        "2026-01-01T00:00:00Z",
        periods=count,
        freq="300s",
    )

    return pd.DataFrame(
        {
            "close_time":
                times,

            "low":
                lows,

            "close":
                closes,
        }
    )


@pytest.mark.parametrize(
    ("lows", "closes", "left", "right"),
    [
        (
            [5, 4, 3, 4, 5, 4, 2, 4, 5],
            [5, 4, 3.2, 4, 5, 4, 2.2, 4, 5],
            2,
            2,
        ),
        (
            [5, 4, 3, 3, 5, 4, 2, 4, 5],
            [5, 4, 3.2, 3.2, 5, 4, 2.2, 4, 5],
            2,
            2,
        ),
        (
            [5, 4, 3, 4, 5, 4, 2, 4, 5],
            [5, 4, 3.2, 4, 5, float("nan"), 2.2, 4, 5],
            2,
            2,
        ),
        (
            [6, 5, 4, 3, 4, 5, 4, 2, 3, 4],
            [6, 5, 4, 3.2, 4, 5, 4, 2.3, 3, 4],
            3,
            2,
        ),
        (
            [6, 5, 3, 5, 6, 4, 2, 4, 6],
            [6, 5, 3.1, 5, 6, 4, 1.9, 4, 6],
            1,
            2,
        ),
        (
            [6, 5, 3, 5, 6, 4, 2, 4, 6, 7],
            [6, 5, 3.1, 5, 6, 4, 2.1, 4, 6, 7],
            2,
            3,
        ),
    ],
)
def test_exact_reference_equivalence(
    lows,
    closes,
    left,
    right,
):
    frame = make_frame(
        lows,
        closes,
    )

    expected = (
        reference_confirmed_swing_lows(
            frame,
            left=left,
            right=right,
        )
    )

    actual = (
        v5.confirmed_swing_lows(
            frame,
            left=left,
            right=right,
        )
    )

    assert actual == expected


def test_open_time_fallback_exact_equivalence():
    frame = make_frame(
        [5, 4, 3, 4, 5, 4, 2, 4, 5],
        [5, 4, 3.2, 4, 5, 4, 2.2, 4, 5],
    )

    frame = frame.rename(
        columns={
            "close_time":
                "open_time",
        }
    )

    expected = (
        reference_confirmed_swing_lows(
            frame,
            left=2,
            right=2,
        )
    )

    actual = (
        v5.confirmed_swing_lows(
            frame,
            left=2,
            right=2,
        )
    )

    assert actual == expected


def test_non_numeric_close_before_first_required_suffix_is_ignored():
    frame = make_frame(
        [5, 4, 3, 4, 5, 4, 2, 4, 5],
        [
            "NOT_NUMERIC",
            4,
            3.2,
            4,
            5,
            4,
            2.2,
            4,
            5,
        ],
    )

    expected = (
        reference_confirmed_swing_lows(
            frame,
            left=2,
            right=2,
        )
    )

    actual = (
        v5.confirmed_swing_lows(
            frame,
            left=2,
            right=2,
        )
    )

    assert actual == expected


def test_non_numeric_close_inside_required_suffix_raises_like_reference():
    frame = make_frame(
        [5, 4, 3, 4, 5, 4, 2, 4, 5],
        [
            5,
            4,
            3.2,
            4,
            5,
            "NOT_NUMERIC",
            2.2,
            4,
            5,
        ],
    )

    with pytest.raises(
        (TypeError, ValueError),
    ):
        reference_confirmed_swing_lows(
            frame,
            left=2,
            right=2,
        )

    with pytest.raises(
        (TypeError, ValueError),
    ):
        v5.confirmed_swing_lows(
            frame,
            left=2,
            right=2,
        )


def test_empty_and_missing_columns_contract():
    empty = pd.DataFrame()

    assert (
        v5.confirmed_swing_lows(
            empty,
            left=2,
            right=2,
        )
        == []
    )

    missing = pd.DataFrame(
        {
            "low": [1, 2, 3],
        }
    )

    assert (
        v5.confirmed_swing_lows(
            missing,
            left=1,
            right=1,
        )
        == []
    )
