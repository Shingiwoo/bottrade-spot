from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

from screener_v33.spot_v4 import early_setup_profile_outcome_settlement_v1 as s


class Response:
    def __init__(self, rows):
        self._rows = rows

    def raise_for_status(self):
        return None

    def json(self):
        return self._rows


def registration(
    *,
    candidate_id: str = "ESP-test",
    symbol: str = "TESTUSDT",
    entry_at: datetime | None = None,
    entry: float = 100.0,
    stop: float = 98.0,
    tp1: float = 104.0,
    risk_pass: bool = True,
):
    when = entry_at or datetime(2026, 9, 21, 0, 0, tzinfo=UTC)
    return {
        "model": s.SOURCE_MODEL,
        "schema_version": "1.1.1",
        "status": "CANDIDATE_FROZEN",
        "candidate_id": candidate_id,
        "symbol": symbol,
        "entry_at": when.isoformat().replace("+00:00", "Z"),
        "selection_uses_outcome": False,
        "research_plan": {
            "entry_reference": entry,
            "structural_invalid": stop,
            "tp1": tp1,
            "risk_pct": (entry - stop) / entry * 100.0,
            "tp1_distance_pct": (tp1 / entry - 1.0) * 100.0,
            "research_risk_cap_pass": risk_pass,
        },
    }


def bar(open_at: datetime, *, high: float, low: float, open_price: float = 100.0, close: float = 100.0):
    open_ms = int(open_at.timestamp() * 1000)
    close_ms = open_ms + s.KLINE_INTERVAL_MS - 1
    return [
        open_ms,
        str(open_price),
        str(high),
        str(low),
        str(close),
        "10",
        close_ms,
        "1000",
        10,
        "5",
        "500",
        "0",
    ]


def requester(rows):
    def get(url, *, params, timeout):
        assert url == s.KLINE_URL
        assert params["interval"] == "5m"
        assert params["timeZone"] == "0"
        assert params["limit"] == s.KLINE_LIMIT
        return Response(rows)

    return get


def test_tp1_first_from_closed_entry_candle():
    start = datetime(2026, 9, 21, 0, 0, tzinfo=UTC)
    rows = [
        bar(start, high=102.0, low=99.0),
        bar(start + timedelta(minutes=5), high=104.2, low=99.4),
        bar(start + timedelta(minutes=10), high=103.0, low=97.5),
    ]
    out = s.evaluate_registration(
        registration(entry_at=start),
        observed_at=start + timedelta(minutes=16),
        request_get=requester(rows),
    )
    assert out["terminal_event"]["state"] == "TP1_FIRST"
    assert out["terminal_event"]["time_bucket_start_min"] == 5.0
    assert out["mfe_pct"] == 4.2
    assert out["mae_pct"] == -2.5
    assert out["threshold_hits"]["hit_4pct"]["hit"] is True
    assert out["horizon_complete"] is False


def test_stop_first():
    start = datetime(2026, 9, 21, 0, 0, tzinfo=UTC)
    rows = [
        bar(start, high=101.0, low=98.8),
        bar(start + timedelta(minutes=5), high=102.0, low=97.9),
        bar(start + timedelta(minutes=10), high=105.0, low=99.0),
    ]
    out = s.evaluate_registration(
        registration(entry_at=start),
        observed_at=start + timedelta(minutes=16),
        request_get=requester(rows),
    )
    assert out["terminal_event"]["state"] == "STOP_FIRST"
    assert out["tp1_hit_anytime"] is True
    assert out["stop_hit_anytime"] is True


def test_same_candle_tp1_and_stop_is_ambiguous():
    start = datetime(2026, 9, 21, 0, 0, tzinfo=UTC)
    rows = [bar(start, high=104.5, low=97.5)]
    out = s.evaluate_registration(
        registration(entry_at=start),
        observed_at=start + timedelta(minutes=6),
        request_get=requester(rows),
    )
    assert out["terminal_event"]["state"] == "AMBIGUOUS_TP1_STOP_SAME_5M"
    assert out["same_candle_policy"] == "AMBIGUOUS"


def test_current_open_candle_is_not_used():
    start = datetime(2026, 9, 21, 0, 0, tzinfo=UTC)
    out = s.evaluate_registration(
        registration(entry_at=start),
        observed_at=start + timedelta(minutes=4, seconds=59),
        request_get=lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("fetch not allowed")),
    )
    assert out["lifecycle_state"] == "WAITING_FOR_FIRST_CLOSED_5M"
    assert out["eligible_full_candle_count"] == 0


def test_gap_fails_closed():
    start = datetime(2026, 9, 21, 0, 0, tzinfo=UTC)
    rows = [
        bar(start, high=101, low=99),
        bar(start + timedelta(minutes=10), high=104.5, low=99),
    ]
    try:
        s.evaluate_registration(
            registration(entry_at=start),
            observed_at=start + timedelta(minutes=16),
            request_get=requester(rows),
        )
    except RuntimeError as exc:
        assert str(exc) == "KLINE_SEQUENCE_GAP"
    else:
        raise AssertionError("gap must fail closed")


def test_24h_horizon_final_geometry():
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    rows = []
    for i in range(288):
        high = 100.5
        low = 99.5
        if i == 10:
            high = 104.1
        if i == 100:
            high = 112.2
        if i == 200:
            low = 97.0
        rows.append(bar(start + timedelta(minutes=5 * i), high=high, low=low))

    out = s.evaluate_registration(
        registration(entry_at=start),
        observed_at=start + timedelta(hours=24, minutes=1),
        request_get=requester(rows),
    )
    assert out["horizon_complete"] is True
    assert out["eligible_full_candle_count"] == 288
    assert out["terminal_event"]["state"] == "TP1_FIRST"
    assert out["mfe_pct"] == 12.2
    assert out["mae_pct"] == -3.0
    assert out["threshold_hits"]["hit_4pct"]["hit"] is True
    assert out["threshold_hits"]["hit_8pct"]["hit"] is True
    assert out["threshold_hits"]["hit_12pct"]["hit"] is True
    assert out["threshold_hits"]["hit_20pct"]["hit"] is False


def test_run_once_keeps_source_immutable_and_writes_separate_plane(tmp_path):
    runtime = tmp_path
    source = runtime / "research" / s.SOURCE_OUTPUT_DIRNAME / "registrations"
    source.mkdir(parents=True)
    start = datetime(2026, 9, 21, 0, 0, tzinfo=UTC)
    source_row = registration(candidate_id="ESP-a", symbol="AAAUSDT", entry_at=start)
    source_path = source / "ESP-a.json"
    source_path.write_text(json.dumps(source_row, sort_keys=True), encoding="utf-8")
    before = source_path.read_bytes()

    rows = [
        bar(start, high=101, low=99),
        bar(start + timedelta(minutes=5), high=104.5, low=99),
    ]
    summary = s.run_once(
        runtime_root=runtime,
        now=start + timedelta(minutes=11),
        max_candidates=10,
        request_get=requester(rows),
    )
    assert source_path.read_bytes() == before
    assert summary["source_registration_count"] == 1
    assert summary["decisive_count"] == 1
    assert summary["tp1_first_count"] == 1
    assert summary["ready_mutation"] is False
    assert summary["outcome_selection_feedback"] is False

    terminal = runtime / "research" / s.OUTPUT_DIRNAME / "terminal_events" / "ESP-a.json"
    current = runtime / "research" / s.OUTPUT_DIRNAME / "current" / "ESP-a.json"
    assert terminal.is_file()
    assert current.is_file()
    assert terminal.stat().st_mode & 0o777 == 0o644
    assert current.stat().st_mode & 0o777 == 0o644
