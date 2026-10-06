from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from screener_v33.spot_v4.capital_rotation_validation_v1 import (
    Kline,
    build_fixture_validation,
    outcome_path,
)


def _bar(start: datetime, minutes: int, open_: float, close: float, qv: float = 100.0):
    open_ms = int(start.timestamp() * 1000)
    return Kline(
        open_time_ms=open_ms,
        close_time_ms=open_ms + minutes * 60_000 - 1,
        open=open_,
        high=max(open_, close) * 1.001,
        low=min(open_, close) * 0.999,
        close=close,
        quote_volume=qv,
    )


def test_outcome_path_uses_only_post_detection_bars_and_requires_maturity():
    start = datetime(2026, 7, 1, tzinfo=UTC)
    rows = []
    price = 100.0
    for idx in range(100):
        stamp = start + timedelta(hours=idx)
        close = price * (1.002 if idx > 20 else 1.0)
        rows.append(_bar(stamp, 60, price, close, 1000.0))
        price = close

    observed_at = rows[20].close_time_ms
    outcome = outcome_path(rows, observed_at_ms=observed_at, horizon_hours=72)
    assert outcome is not None
    assert outcome["mature"] is True
    assert outcome["entry_price"] == rows[20].close
    assert outcome["mfe_72h_pct"] > 0
    assert outcome["mae_72h_pct"] <= 0.1

    immature = outcome_path(
        rows[:40],
        observed_at_ms=rows[20].close_time_ms,
        horizon_hours=72,
    )
    assert immature is None


def test_fixture_validation_never_claims_derivatives_when_not_present(monkeypatch, tmp_path: Path):
    start = datetime(2026, 9, 1, tzinfo=UTC)
    five = []
    price = 1.0
    for idx in range(700):
        stamp = start + timedelta(minutes=5 * idx)
        close = price * (1.01 if idx in {570, 571, 572} else 1.0001)
        qv = 1000.0 if idx in {570, 571, 572} else 100.0
        five.append(_bar(stamp, 5, price, close, qv))
        price = close

    fifteen = []
    for idx in range(230):
        stamp = start + timedelta(minutes=15 * idx)
        if idx == 190:
            fifteen.append(_bar(stamp, 15, 1.0, 1.02, 1000.0))
        else:
            fifteen.append(_bar(stamp, 15, 1.0, 1.0001, 100.0))

    def fake_load(_root, *, symbol, interval):
        assert symbol == "AAAUSDT"
        return five if interval == "5m" else fifteen

    monkeypatch.setattr(
        "screener_v33.spot_v4.capital_rotation_validation_v1.load_klines",
        fake_load,
    )
    config = {
        "selection_mode": "OUTCOME_SELECTED_FIXTURE_ONLY_NOT_HOLDOUT",
        "fixtures": [
            {
                "symbol": "AAAUSDT",
                "fixture_class": "TEST",
                "reference_at": "2026-09-03T00:00:00Z",
            }
        ],
    }
    result = build_fixture_validation(data_root=tmp_path, fixture_config=config)
    assert result["outcome_selected_fixture_not_holdout"] is True
    assert result["threshold_tuning_allowed"] is False
    assert result["rows"][0]["derivatives"]["status"] == "UNAVAILABLE_IN_FIXTURE_DATASET"
    assert result["decision_authority"] == "NONE"
