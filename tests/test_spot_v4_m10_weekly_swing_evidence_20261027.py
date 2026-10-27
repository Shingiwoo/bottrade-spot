from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pandas as pd

from screener_v33.spot_v4 import native_htf_structure_v1 as native
from screener_v33.spot_v4.unified_invalidation_research_v1 import (
    _multi_timeframe_structure_snapshot,
)


AS_OF = datetime(2026, 10, 27, 12, 0, tzinfo=UTC)


class WeeklyClient:
    def __init__(self, *, future=False, reverse=False, too_short=False):
        self.future = future
        self.reverse = reverse
        self.too_short = too_short
        self.calls = []

    def get_klines(self, symbol, interval, limit, as_of=None):
        self.calls.append((symbol, interval, limit))
        assert interval == "1w"
        count = 15 if self.too_short else 80
        end = AS_OF + timedelta(days=1) if self.future else AS_OF - timedelta(days=2)
        times = [end - timedelta(days=7 * i) for i in reversed(range(count))]
        if self.reverse:
            times = list(reversed(times))
        return pd.DataFrame({
            "close_time": pd.to_datetime(times, utc=True),
            "open": [1.0] * count,
            "high": [1.2] * count,
            "low": [0.9] * count,
            "close": [1.1] * count,
            "volume": [100.0] * count,
        })


def test_weekly_builder_fails_closed_on_future_and_reversed_candles():
    for kwargs, expected in (
        ({"future": True}, "WAIT_WEEKLY_FUTURE_CLOSED_BAR"),
        ({"reverse": True}, "WAIT_WEEKLY_CLOSED_BAR_CHRONOLOGY"),
    ):
        c = WeeklyClient(**kwargs)
        result = native.build_native_weekly_structure_v1(client=c, symbol="TREEUSDT", as_of=AS_OF)
        assert result["status"] == expected
        assert result["available"] is False
        assert result["decision_authority"] == "NONE"
        assert len(c.calls) == 1


def test_weekly_builder_respects_minimum_history():
    result = native.build_native_weekly_structure_v1(
        client=WeeklyClient(too_short=True), symbol="BMTUSDT", as_of=AS_OF,
    )
    assert result["status"] == "WAIT_INSUFFICIENT_CLOSED_BARS"
    assert result["available"] is False
    assert result["live_order_change"] is False


def test_m10_weekly_presentation_is_observational(monkeypatch):
    import screener_v33.spot_v4.unified_invalidation_research_v1 as m10

    weekly = {
        "model": native.WEEKLY_STRUCTURE_MODEL_V1,
        "timeframe": "1w",
        "status": "PASS",
        "available": True,
        "causal_boundary_verified": True,
        "closed_bar_cutoff": "2026-10-25T23:59:59Z",
        "structure": {
            "latest_high_label": "HH",
            "latest_low_label": "HL",
            "bias": "BULLISH",
            "last_event": {"kind": "BOS", "direction": "BULLISH", "level": 1.2},
        },
        "support_demand": {"available": False, "causal_boundary_verified": True},
    }
    result = _multi_timeframe_structure_snapshot(
        technical5={},
        technical15={},
        native_htf_structure={},
        weekly_structure=weekly,
        cutoff5=None,
        cutoff15=None,
        as_of=AS_OF,
        ltf_causal_verified=False,
    )
    row = result["timeframes"]["1w"]
    assert row["availability"] == "AVAILABLE"
    assert row["latest_high_label"] == "HH"
    assert row["last_event_kind"] == "BOS"
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["timeframes"]["1m"]["availability"] == "UNAVAILABLE"

    weekly["closed_bar_cutoff"] = "2026-10-28T23:59:59Z"
    result = _multi_timeframe_structure_snapshot(
        technical5={}, technical15={}, native_htf_structure={},
        weekly_structure=weekly, cutoff5=None, cutoff15=None,
        as_of=AS_OF, ltf_causal_verified=False,
    )
    assert result["timeframes"]["1w"]["availability"] == "UNAVAILABLE"
