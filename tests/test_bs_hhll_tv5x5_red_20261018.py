from __future__ import annotations

"""RED fixture: original Pine v6 HHLL a..e labels versus current BS 5/5 swing.

This test only uses synthetic closed OHLCV. It is NOT certified Pine/TV parity,
and does not authorize canonical structure, READY or SL changes.
"""

from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from screener_v33.smc import alternating_swing_chain, confirmed_pivots


def _pine_v6_label(a: float, b: float, c: float, d: float, e: float) -> str | None:
    """Direct translation of the four _hh/_ll/_hl/_lh expressions in hh-script(1).md."""
    if a > b and a > c and c > b and c > d:
        return "HH"
    if a < b and a < c and c < b and c < d:
        return "LL"
    if (a >= c and b > c and b > d and d > c and d > e) or (
        a < b and a > c and b < d
    ):
        return "HL"
    if (a <= c and b < c and b < d and d < c and d < e) or (
        a > b and a < c and b > d
    ):
        return "LH"
    return None


def _equal_separated_highs_15m() -> pd.DataFrame:
    """E low=2, D high=15, C low=5, B high=15, A low=7.

    Extreme pivots are >=12 candles apart: independent closed 5/5 windows.
    The highs B and D are equal, NOT a five-bar local plateau.
    """
    anchors = [(0, 7.0), (10, 2.0), (22, 15.0), (34, 5.0),
               (46, 15.0), (58, 7.0), (70, 11.0)]
    start = datetime(2026, 10, 10, tzinfo=timezone.utc)
    rows = []
    for index in range(71):
        for (i0, v0), (i1, v1) in zip(anchors, anchors[1:]):
            if i0 <= index <= i1:
                close = v0 + (v1 - v0) * (index - i0) / (i1 - i0)
                break
        opened = start + timedelta(minutes=15 * index)
        closed = opened + timedelta(minutes=15) - timedelta(milliseconds=1)
        rows.append({
            "open_time": opened, "close_time": closed,
            "open": close, "high": close + 0.05,
            "low": close - 0.05, "close": close, "volume": 100.0,
        })
    return pd.DataFrame(rows)


def _point(chain: dict, kind: str, index: int) -> dict:
    return next(row for row in chain["points"]
                if row["kind"] == kind and row["index"] == index)


def test_pine_exact_a_e_equations_with_equal_separated_highs():
    # A is above C, but the two previous highs B and D are equal.
    # Neither HL branch allows B == D. A simple last-low comparison does.
    assert _pine_v6_label(7, 15, 5, 15, 2) is None
    assert _pine_v6_label(12, 10, 11, 9, 8) == "HH"
    assert _pine_v6_label(8, 10, 9, 11, 12) == "LL"
    assert _pine_v6_label(10, 12, 9, 11, 8) == "HL"
    assert _pine_v6_label(10, 8, 11, 9, 12) == "LH"


def test_fifth_right_candle_must_be_closed_before_low_is_available():
    frame = _equal_separated_highs_15m()
    # LOW A originated on index 58 and needs closed candle index 63.
    _, before = confirmed_pivots(frame.iloc[:63], left=5, right=5)
    _, after = confirmed_pivots(frame.iloc[:64], left=5, right=5)
    assert not any(p.index == 58 for p in before)
    pivot = next(p for p in after if p.index == 58)
    assert pivot.confirmed_index == 63
    assert pivot.time != pivot.confirmed_at
    assert pivot.confirmed_at == pd.Timestamp(frame.iloc[63]["close_time"]).isoformat()


def test_current_closed_prefix_has_no_future_leakage():
    frame = _equal_separated_highs_15m()
    cutoff_at_63 = frame.iloc[:64]
    shorter = alternating_swing_chain(cutoff_at_63, left=5, right=5)
    full = alternating_swing_chain(frame, left=5, right=5)
    assert _point(shorter, "LOW", 58)["confirmed_index"] == 63
    # No other pivot is confirmed within this synthetic suffix.
    assert shorter["points"] == full["points"]


@pytest.mark.xfail(strict=True, reason=(
    "S2 RED: BS 5/5 last-same-side LOW comparison emits HL, "
    "but Pine v6 a-e _hl is false when B == D"
))
def test_bs_5x5_label_must_match_pine_v6_a_e_on_equal_highs():
    frame = _equal_separated_highs_15m()
    chain = alternating_swing_chain(frame, left=5, right=5)
    latest_low = _point(chain, "LOW", 58)
    # This is expected to FAIL against current smc.py until an isolated,
    # event-time accurate Pine state comparator is integrated/reviewed.
    assert latest_low["label"] == _pine_v6_label(7, 15, 5, 15, 2)

