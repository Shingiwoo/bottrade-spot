from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys
import tempfile


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_multi_horizon_outcome_dataset_v1.py"
SPEC = importlib.util.spec_from_file_location("a2_multi_horizon_dataset_tested", SCRIPT)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _row(
    *,
    signal_id: str = "BSP-TEST",
    opportunity_id: str = "UO-1",
    generation_id: str = "UG-1",
    symbol: str = "AAAUSDT",
    lane: str = "FAST",
    ready_at: str = "2026-09-22T00:00:05Z",
    entry: float = 100.0,
) -> dict:
    plan = {
        "canonical_ready": True,
        "immutable": True,
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "symbol": symbol,
        "side": "LONG",
        "lane": lane,
        "strategy": None,
        "profile": None,
        "entry_plan": {"entry_reference": entry},
    }
    return {
        "signal_id": signal_id,
        "opportunity_id": opportunity_id,
        "generation_id": generation_id,
        "plan_hash": "plan-hash",
        "symbol": symbol,
        "side": "LONG",
        "ready_at": ready_at,
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "canonical_ready": True,
        "immutable": True,
        "plan": plan,
        # Lifecycle/output values below are deliberately impossible.
        # A2 must ignore them and recompute raw market path from klines.
        "fill_price": 1.0,
        "mfe_pct": 9999.0,
        "mae_pct": -99.0,
        "highest_tp_hit": 10,
        "invalid_at": "2026-09-22T00:01:00Z",
    }


def _feed(rows: list[dict]) -> dict:
    return {
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode": "CANONICAL_ACTIVE",
        "signals": rows,
    }


def _bars(
    *,
    start: datetime,
    minutes: int,
    entry: float = 100.0,
    highs: dict[int, float] | None = None,
    lows: dict[int, float] | None = None,
    closes: dict[int, float] | None = None,
) -> list[dict]:
    highs = highs or {}
    lows = lows or {}
    closes = closes or {}
    result = []
    for idx in range(minutes):
        open_at = start + timedelta(minutes=idx)
        close_at = open_at + timedelta(minutes=1) - timedelta(milliseconds=1)
        result.append(
            {
                "open_ms": int(open_at.timestamp() * 1000),
                "close_ms": int(close_at.timestamp() * 1000),
                "high": highs.get(idx, entry),
                "low": lows.get(idx, entry),
                "close": closes.get(idx, entry),
            }
        )
    return result


def test_ceil_minute_excludes_decision_partial_minute():
    dt = datetime(2026, 9, 22, 0, 0, 5, tzinfo=UTC)
    assert MOD._ceil_minute(dt) == datetime(2026, 9, 22, 0, 1, tzinfo=UTC)
    exact = datetime(2026, 9, 22, 0, 1, tzinfo=UTC)
    assert MOD._ceil_minute(exact) == exact


def test_extract_anchor_uses_canonical_ready_entry_not_lifecycle():
    anchor, reason = MOD.extract_anchor(_row(entry=100.0))
    assert reason is None
    assert anchor is not None
    assert anchor["entry_reference"] == 100.0
    assert anchor["anchor_policy"] == "CANONICAL_READY_ENTRY_REFERENCE"
    assert "fill_price" not in anchor
    assert "mfe_pct" not in anchor
    assert "invalid_at" not in anchor


def test_raw_path_horizon_metrics_and_threshold_time_are_exit_independent():
    anchor, _ = MOD.extract_anchor(_row())
    assert anchor is not None
    start = datetime(2026, 9, 22, 0, 1, tzinfo=UTC)
    bars = _bars(
        start=start,
        minutes=360,
        highs={29: 104.5, 119: 110.5, 300: 121.0},
        lows={10: 97.0, 200: 95.0},
        closes={359: 108.0},
    )
    evaluated = datetime(2026, 9, 22, 6, 0, 5, tzinfo=UTC)
    outcome = MOD.compute_outcome_row(anchor, bars, evaluated_at=evaluated)

    assert outcome["outcome_source"]["paper_fill_read"] is False
    assert outcome["outcome_source"]["paper_lifecycle_read"] is False
    assert outcome["horizons"]["1h"]["state"] == "MATURE_COMPLETE"
    assert outcome["horizons"]["1h"]["mfe_pct"] == 4.5
    assert outcome["horizons"]["1h"]["mae_pct"] == -3.0
    assert outcome["horizons"]["3h"]["mfe_pct"] == 10.5
    assert outcome["horizons"]["6h"]["mfe_pct"] == 21.0
    assert outcome["horizons"]["6h"]["mae_pct"] == -5.0
    assert outcome["thresholds"]["plus_4pct"]["status"] == "HIT"
    assert outcome["thresholds"]["plus_10pct"]["status"] == "HIT"
    assert outcome["thresholds"]["plus_20pct"]["status"] == "HIT"
    assert outcome["thresholds"]["plus_30pct"]["status"] == "PENDING_7D"
    assert 30.0 < outcome["thresholds"]["plus_4pct"]["time_to_hit_bar_close_min"] < 31.0


def test_mature_missing_bar_is_incomplete_not_fabricated_complete():
    anchor, _ = MOD.extract_anchor(_row())
    assert anchor is not None
    start = datetime(2026, 9, 22, 0, 1, tzinfo=UTC)
    bars = _bars(start=start, minutes=58)
    evaluated = datetime(2026, 9, 22, 1, 0, 5, tzinfo=UTC)
    outcome = MOD.compute_outcome_row(anchor, bars, evaluated_at=evaluated)
    assert outcome["horizons"]["1h"]["mature"] is True
    assert outcome["horizons"]["1h"]["data_complete"] is False
    assert outcome["horizons"]["1h"]["state"] == "MATURE_INCOMPLETE"


def test_seven_day_not_hit_only_after_complete_maturity():
    anchor, _ = MOD.extract_anchor(_row(ready_at="2026-09-01T00:00:00Z"))
    assert anchor is not None
    start = datetime(2026, 9, 1, 0, 0, tzinfo=UTC)
    bars = _bars(start=start, minutes=168 * 60)
    evaluated = datetime(2026, 9, 8, 0, 0, tzinfo=UTC)
    outcome = MOD.compute_outcome_row(anchor, bars, evaluated_at=evaluated)
    assert outcome["horizons"]["7d"]["data_complete"] is True
    assert outcome["thresholds"]["plus_4pct"]["status"] == "NOT_HIT_7D"
    assert outcome["thresholds"]["plus_500pct"]["status"] == "NOT_HIT_7D"


def test_build_dataset_preserves_identity_lane_and_ignores_lifecycle():
    rows = [
        _row(signal_id="BSP-A", symbol="AAAUSDT", lane="FAST"),
        _row(
            signal_id="BSP-B",
            opportunity_id="UO-2",
            generation_id="UG-2",
            symbol="BBBUSDT",
            lane="MEDIUM",
        ),
    ]
    start = datetime(2026, 9, 22, 0, 1, tzinfo=UTC)

    def provider(symbol: str, _start: datetime, _end: datetime):
        high = 125.0 if symbol == "AAAUSDT" else 190.0
        return _bars(start=start, minutes=360, highs={300: high})

    dataset, summary = MOD.build_dataset(
        _feed(rows),
        evaluated_at=datetime(2026, 9, 22, 6, 0, 5, tzinfo=UTC),
        bar_provider=provider,
    )

    assert [row["identity"]["signal_id"] for row in dataset] == ["BSP-A", "BSP-B"]
    assert summary["lane_counts"] == {"FAST": 1, "MEDIUM": 1}
    assert summary["dataset_row_count"] == 2
    assert summary["research_only"] is True
    assert summary["outcome_independent_of_exit_policy"] is True
    assert summary["ready_mutation"] is False
    assert dataset[0]["horizons"]["6h"]["mfe_pct"] == 25.0
    assert dataset[1]["horizons"]["6h"]["mfe_pct"] == 90.0


def test_bar_cache_roundtrip_is_deterministic_and_deduplicated():
    start = datetime(2026, 9, 22, 0, 1, tzinfo=UTC)
    rows = _bars(start=start, minutes=3)
    duplicated = [rows[0], rows[1], rows[1], rows[2]]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "AAAUSDT.jsonl"
        MOD._write_bar_cache(path, duplicated)
        loaded = MOD._read_bar_cache(path)
    assert len(loaded) == 3
    assert [row["open_ms"] for row in loaded] == sorted({row["open_ms"] for row in rows})
