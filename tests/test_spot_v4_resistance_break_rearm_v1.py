from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_resistance_break_rearm_v1.py"

spec = importlib.util.spec_from_file_location("spot_v4_resistance_break_rearm_v1_test", SCRIPT)
assert spec is not None and spec.loader is not None
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def stamp(minute: int) -> pd.Timestamp:
    return pd.Timestamp(f"2026-08-06T00:{minute:02d}:00Z")


def zone(**overrides):
    payload = {
        "zone_id": "5m:RESISTANCE:PIVOT:1:100",
        "direction": "RESISTANCE",
        "state": "ACTIVE",
        "timeframe": "5m",
        "base_price": 100.0,
        "bottom": 99.5,
        "top": 100.0,
        "origin_at": "2026-08-05T23:30:00+00:00",
        "available_at": "2026-08-05T23:40:00+00:00",
        "strength_score": 20.0,
    }
    payload.update(overrides)
    return payload


def frame(rows):
    return pd.DataFrame(rows)


def test_break_requires_close_above_zone_plus_existing_atr_buffer(monkeypatch) -> None:
    data = frame([
        {"open": 99.0, "high": 100.2, "low": 98.8, "close": 100.05, "close_time": stamp(5)},
        {"open": 100.0, "high": 100.4, "low": 99.8, "close": 100.10, "close_time": stamp(10)},
        {"open": 100.1, "high": 100.5, "low": 100.0, "close": 100.11, "close_time": stamp(15)},
    ])
    monkeypatch.setattr(MOD.snr, "_atr", lambda data, period: pd.Series([1.0] * len(data)))
    result = MOD.first_zone_break(
        data,
        zone=zone(),
        accepted_at=stamp(0).to_pydatetime(),
        end_at=stamp(20).to_pydatetime(),
    )
    assert result is not None
    assert result["break_at"] == stamp(15).to_pydatetime().isoformat()
    assert result["break_threshold"] == 100.1
    assert result["closed_candle_only"] is True


def test_retest_accepts_only_when_zone_intersects_and_close_recovers_above_top() -> None:
    data = frame([
        {"high": 101.2, "low": 100.5, "close": 101.0, "close_time": stamp(10)},
        {"high": 101.0, "low": 99.8, "close": 100.4, "close_time": stamp(15)},
    ])
    result = MOD.first_retest_or_hold(
        data,
        zone=zone(),
        break_at=stamp(5).to_pydatetime(),
        end_at=stamp(20).to_pydatetime(),
        hold_bars=4,
    )
    assert result is not None
    assert result["accepted_at"] == stamp(15).to_pydatetime().isoformat()
    assert result["mode"] == "RETEST_ACCEPTED_ABOVE_FORMER_RESISTANCE"
    assert result["retest_intersection"] is True


def test_persistent_hold_uses_existing_four_bar_minimum_without_retest() -> None:
    data = frame([
        {"high": 100.3, "low": 100.05, "close": 100.1, "close_time": stamp(10)},
        {"high": 100.4, "low": 100.10, "close": 100.2, "close_time": stamp(15)},
        {"high": 100.5, "low": 100.15, "close": 100.3, "close_time": stamp(20)},
        {"high": 100.6, "low": 100.20, "close": 100.4, "close_time": stamp(25)},
    ])
    result = MOD.first_retest_or_hold(
        data,
        zone=zone(),
        break_at=stamp(5).to_pydatetime(),
        end_at=stamp(25).to_pydatetime(),
        hold_bars=4,
    )
    assert result is not None
    assert result["accepted_at"] == stamp(25).to_pydatetime().isoformat()
    assert result["mode"] == "PERSISTENT_HOLD_4X5M"
    assert result["hold_bars"] == 4


def test_invalidation_is_hard_lineage_boundary_when_available() -> None:
    data = frame([
        {"low": 98.0, "close_time": stamp(5)},
        {"low": 96.9, "close_time": stamp(10)},
        {"low": 99.0, "close_time": stamp(15)},
    ])
    result = MOD.first_invalidation_at(
        data,
        accepted_at=stamp(0).to_pydatetime(),
        end_at=stamp(20).to_pydatetime(),
        structural_invalid=97.0,
    )
    assert result is not None
    assert result["at"] == stamp(10).to_pydatetime().isoformat()


def test_next_generation_is_same_generation_boundary_only() -> None:
    generations = [
        {"original_trigger_at": stamp(0).isoformat()},
        {"original_trigger_at": stamp(15).isoformat()},
        {"original_trigger_at": stamp(25).isoformat()},
    ]
    result = MOD.next_generation_trigger(
        generations,
        index=0,
        accepted_at=stamp(5).to_pydatetime(),
    )
    assert result == stamp(15).to_pydatetime()


def test_room_threshold_remains_exactly_four_percent() -> None:
    base = {
        "nearest_resistance": zone(bottom=103.0, top=104.0),
        "inside_active_resistance": False,
        "by_timeframe": {
            "4h": {
                "available": True,
                "zones": [zone(bottom=103.0, top=104.0)],
            }
        },
    }
    failed = MOD.classify_room_semantics(
        {**base, "nearest_resistance_room_pct": 3.999}
    )
    passed = MOD.classify_room_semantics(
        {**base, "nearest_resistance_room_pct": 4.0}
    )
    assert failed["room_gate_pass"] is False
    assert passed["room_gate_pass"] is True
    assert MOD.ACTIVE_ROOM_MIN_PCT == 4.0


def test_frozen_zone_status_uses_timestamp_and_price_not_rolling_index() -> None:
    frozen = zone(zone_id="5m:RESISTANCE:PIVOT:300:100")
    rebuilt = zone(
        zone_id="5m:RESISTANCE:PIVOT:280:100",
        state="BROKEN",
    )
    recomputed = {
        "by_timeframe": {
            "5m": {"zones": [rebuilt]}
        }
    }
    result = MOD.frozen_zone_status(
        recomputed,
        frozen_zone=frozen,
        timeframe="5m",
    )
    assert result["status"] == "BROKEN"
    assert result["active"] is False


def test_earliest_candidate_selection_does_not_use_future_outcome() -> None:
    rows = [
        {
            "symbol": "TUTUSDT",
            "generation_number": 2,
            "room_rearm_candidate": True,
            "rearm_at": "2026-08-06T01:00:00+00:00",
            "rearm_scope": "SAME_GENERATION",
            "rearm_entry_reference": 100.0,
            "rearm_room": {"room_state": "NUMERIC_ROOM_PASS", "room_pct": 4.2},
            "ordered_4pct_vs_structural_invalid": {"state": "INVALIDATION_FIRST"},
        },
        {
            "symbol": "TUTUSDT",
            "generation_number": 3,
            "room_rearm_candidate": True,
            "rearm_at": "2026-08-06T02:00:00+00:00",
            "rearm_scope": "LINEAGE_AFTER_GENERATION_ROLL",
            "rearm_entry_reference": 101.0,
            "rearm_room": {"room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE", "room_pct": None},
            "ordered_4pct_vs_structural_invalid": {"state": "TARGET4_FIRST"},
        },
    ]
    selected = MOD._earliest_candidates(rows)
    assert len(selected) == 1
    assert selected[0]["generation_number"] == 2
    assert selected[0]["outcome_state"] == "INVALIDATION_FIRST"


def test_context_timeframes_are_diagnostic_only_and_include_requested_comparisons() -> None:
    assert MOD.CANONICAL_TIMEFRAMES == ("5m", "15m", "1h", "4h")
    assert MOD.CONTEXT_TIMEFRAMES == ("6h", "8h", "12h", "1d", "1w")
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"
    assert MOD.THRESHOLD_CHANGE == "NO"


def test_outcome_proxy_is_explicitly_not_canonical_tp1() -> None:
    class Client:
        def get_klines_between(self, *args, **kwargs):
            return frame([
                {
                    "high": 104.1,
                    "low": 99.5,
                    "close_time": stamp(10),
                }
            ])

    result = MOD.ordered_4pct_vs_structural_invalid(
        Client(),
        symbol="TESTUSDT",
        entry_at=stamp(5).to_pydatetime(),
        entry_reference=100.0,
        structural_invalid=98.0,
        horizon_hours=1.0,
    )
    assert result["state"] == "TARGET4_FIRST"
    assert result["canonical_tp1"] is False
