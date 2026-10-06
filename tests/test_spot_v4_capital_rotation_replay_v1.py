from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from screener_v33.spot_v4.capital_rotation_replay_v1 import (
    build_replay_day,
    replay_summary,
)
from screener_v33.spot_v4.capital_rotation_v1 import DailySeries


DAY_MS = 24 * 60 * 60 * 1000


def _series(start: datetime, days: int, start_close: float, step: float) -> DailySeries:
    rows = []
    for idx in range(days):
        open_at = start + timedelta(days=idx)
        open_ms = int(open_at.timestamp() * 1000)
        rows.append({
            "open_time_ms": open_ms,
            "close_time_ms": open_ms + DAY_MS - 1,
            "close": start_close + idx * step,
        })
    return DailySeries(rows)


def _taxonomy():
    return {
        "taxonomy_version": "TEST_V1",
        "taxonomy_mode": "RETROSPECTIVE_STATIC",
        "status": "TEST",
        "source_document": "TEST",
        "exhaustive": False,
        "sectors": {
            "L1_L2": {
                "label": "L1/L2",
                "symbols": ["AAA", "BBB"],
            }
        },
    }


def test_replay_day_is_causal_and_has_no_future_outcome_read():
    start = datetime(2025, 9, 1, tzinfo=UTC)
    payload = build_replay_day(
        day=date(2026, 2, 1),
        series_by_symbol={
            "BTCUSDT": _series(start, 220, 1000, 1.0),
            "AAAUSDT": _series(start, 220, 10, 0.1),
            "BBBUSDT": _series(start, 220, 20, 0.05),
        },
        taxonomy=_taxonomy(),
    )
    assert payload["no_lookahead"] is True
    assert payload["future_outcome_read"] is False
    assert payload["taxonomy_mode"] == "RETROSPECTIVE_STATIC"
    assert payload["decision_authority"] == "NONE"
    assert payload["execution_effect"] == "NONE"


def test_future_rows_do_not_change_frozen_replay_day():
    start = datetime(2025, 9, 1, tzinfo=UTC)
    base = _series(start, 220, 10, 0.1)
    btc = _series(start, 240, 1000, 1.0)
    day = date(2026, 2, 1)
    first = build_replay_day(
        day=day,
        series_by_symbol={"BTCUSDT": btc, "AAAUSDT": base},
        taxonomy={
            **_taxonomy(),
            "sectors": {"L1_L2": {"label": "L1/L2", "symbols": ["AAA"]}},
        },
    )

    future_open = datetime(2026, 3, 1, tzinfo=UTC)
    future_ms = int(future_open.timestamp() * 1000)
    extended = DailySeries([
        *[
            {
                "open_time_ms": p.open_time_ms,
                "close_time_ms": p.close_time_ms,
                "close": p.close,
            }
            for p in base.points
        ],
        {
            "open_time_ms": future_ms,
            "close_time_ms": future_ms + DAY_MS - 1,
            "close": 999999.0,
        },
    ])
    second = build_replay_day(
        day=day,
        series_by_symbol={"BTCUSDT": btc, "AAAUSDT": extended},
        taxonomy={
            **_taxonomy(),
            "sectors": {"L1_L2": {"label": "L1/L2", "symbols": ["AAA"]}},
        },
    )
    assert first["memory"]["rows"] == second["memory"]["rows"]
    assert first["scores"]["candidates"] == second["scores"]["candidates"]


def test_broad_replay_does_not_fabricate_ignition_without_live_tier_b():
    start = datetime(2025, 9, 1, tzinfo=UTC)
    payload = build_replay_day(
        day=date(2026, 2, 1),
        series_by_symbol={
            "BTCUSDT": _series(start, 220, 1000, 1.0),
            "AAAUSDT": _series(start, 220, 10, 0.2),
            "BBBUSDT": _series(start, 220, 20, 0.1),
        },
        taxonomy=_taxonomy(),
    )
    assert payload["scores"]["candidate_count"] == 2
    for candidate in payload["scores"]["candidates"]:
        assert candidate["scores"]["ignition_now"] is None
        assert candidate["ignition_components"]["calculation_mode"] == "UNAVAILABLE"

    summary = replay_summary(payload)
    assert summary["future_outcome_read"] is False
    assert summary["candidate_count"] == 2
