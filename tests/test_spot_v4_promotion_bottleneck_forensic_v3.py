from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_promotion_bottleneck_forensic_v3.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_promotion_bottleneck_forensic_v3_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

from screener_v33.spot_v4.contracts import continuation_acceptance_proxy


def frame5(*, count: int = 40) -> pd.DataFrame:
    base = datetime(2026, 8, 18, 0, 0, tzinfo=UTC)
    rows = []
    for i in range(count):
        close = 100.0 + i * 0.20
        bearish = 12 <= i <= 20
        open_ = close + 0.05 if bearish else close - 0.05
        volume = 200.0 if bearish else 100.0
        rows.append(
            {
                "open_time": base + timedelta(minutes=5 * i),
                "close_time": base + timedelta(minutes=5 * (i + 1)) - timedelta(milliseconds=1),
                "open": open_,
                "high": close + 0.25,
                "low": close - 0.25,
                "close": close,
                "volume": volume,
            }
        )
    return pd.DataFrame(rows)


def frame15(*, count: int = 30) -> pd.DataFrame:
    base = datetime(2026, 8, 17, 20, 0, tzinfo=UTC)
    rows = []
    for i in range(count):
        close = 98.0 + i * 0.30
        rows.append(
            {
                "open_time": base + timedelta(minutes=15 * i),
                "close_time": base + timedelta(minutes=15 * (i + 1)) - timedelta(milliseconds=1),
                "open": close - 0.10,
                "high": close + 0.20,
                "low": close - 0.20,
                "close": close,
                "volume": 100.0,
            }
        )
    return pd.DataFrame(rows)


def test_dynamic_hl_can_rescue_acceptance_that_static_original_hl_misses() -> None:
    five = frame5()
    fifteen = frame15()
    trigger_at = pd.Timestamp(five.iloc[20]["close_time"]).to_pydatetime()

    static = MOD.PERSIST.find_persistent_acceptance(
        five,
        fifteen,
        trigger_at=trigger_at,
        next_generation_at=None,
        higher_low_evidence={},
        acceptance_window_minutes=90,
        continuation_acceptance_proxy=continuation_acceptance_proxy,
    )
    assert static is None

    def detector(hist5):
        if len(hist5) < 25:
            return None
        return {
            "price": float(hist5.iloc[-3]["low"]),
            "at": hist5.iloc[-3]["close_time"],
        }

    dynamic = MOD.dynamic_higher_low_acceptance(
        five,
        fifteen,
        trigger_at=trigger_at,
        next_generation_at=None,
        acceptance_window_minutes=90,
        continuation_acceptance_proxy=continuation_acceptance_proxy,
        higher_low_detector=detector,
    )
    assert dynamic is not None
    assert dynamic["acceptance"]["accepted_for_rearm_shadow"] is True
    assert dynamic["higher_low_recomputed_each_closed_candle"] is True
    assert dynamic["higher_low_timestamp_available"] is True
    assert pd.Timestamp(dynamic["higher_low_at"]) >= pd.Timestamp(trigger_at)


def test_dynamic_hl_respects_next_generation_boundary() -> None:
    five = frame5()
    fifteen = frame15()
    trigger_at = pd.Timestamp(five.iloc[20]["close_time"]).to_pydatetime()
    next_generation_at = pd.Timestamp(five.iloc[22]["close_time"]).to_pydatetime()

    def detector(hist5):
        if len(hist5) < 25:
            return None
        return {"price": float(hist5.iloc[-2]["low"]), "at": hist5.iloc[-2]["close_time"]}

    dynamic = MOD.dynamic_higher_low_acceptance(
        five,
        fifteen,
        trigger_at=trigger_at,
        next_generation_at=next_generation_at,
        acceptance_window_minutes=180,
        continuation_acceptance_proxy=continuation_acceptance_proxy,
        higher_low_detector=detector,
    )
    assert dynamic is None


def test_dynamic_hl_rejects_explicit_pre_trigger_pivot() -> None:
    five = frame5()
    fifteen = frame15()
    trigger_at = pd.Timestamp(five.iloc[20]["close_time"]).to_pydatetime()

    def detector(hist5):
        return {
            "price": float(hist5.iloc[10]["low"]),
            "at": hist5.iloc[10]["close_time"],
        }

    dynamic = MOD.dynamic_higher_low_acceptance(
        five,
        fifteen,
        trigger_at=trigger_at,
        next_generation_at=None,
        acceptance_window_minutes=90,
        continuation_acceptance_proxy=continuation_acceptance_proxy,
        higher_low_detector=detector,
    )
    assert dynamic is None


def test_trigger_attribution_identifies_volume_only_failure() -> None:
    acceptance = {"acceptance": {"accepted_for_rearm_shadow": True}}
    evaluated = {
        "higher_low": {"price": 1.0},
        "volume_accel": 1.02,
        "volume_accel_min": 1.05,
        "local_chase_pct": 1.20,
        "local_chase_limit_pct": 2.50,
        "trigger_valid": False,
    }
    result = MOD.trigger_confirmation_attribution(evaluated, acceptance)
    assert result["higher_low"]["pass"] is True
    assert result["acceptance"]["pass"] is True
    assert result["volume_accel"]["pass"] is False
    assert result["chase"]["pass"] is True
    assert result["failed_components"] == ["volume_accel"]
    assert result["trigger_formula_match"] is True


def test_trigger_attribution_identifies_chase_only_failure() -> None:
    acceptance = {"acceptance": {"accepted_for_rearm_shadow": True}}
    evaluated = {
        "higher_low": {"price": 1.0},
        "volume_accel": 1.20,
        "volume_accel_min": 1.05,
        "local_chase_pct": 2.60,
        "local_chase_limit_pct": 2.50,
        "trigger_valid": False,
    }
    result = MOD.trigger_confirmation_attribution(evaluated, acceptance)
    assert result["volume_accel"]["pass"] is True
    assert result["chase"]["pass"] is False
    assert result["failed_components"] == ["chase"]
    assert result["trigger_formula_match"] is True


def test_candidate_before_first_4_is_inclusive() -> None:
    at = "2026-08-18T03:30:05+00:00"
    assert MOD.candidate_before_first_4(at, at) is True


def test_tracker_anchor_deduplicates_overlapping_observations() -> None:
    rows = [
        {
            "symbol": "OPNUSDT",
            "first_discovered_at": "2026-08-18T01:00:00Z",
            "first_4pct_at": "2026-08-18T03:00:00Z",
            "max_forward_return_pct": 5.0,
        },
        {
            "symbol": "OPNUSDT",
            "first_discovered_at": "2026-08-18T01:30:00Z",
            "first_4pct_at": "2026-08-18T03:00:00Z",
            "max_forward_return_pct": 8.0,
        },
    ]
    anchors = MOD.tracker_anchors(rows, ("OPNUSDT",))
    assert set(anchors) == {"OPNUSDT"}
    assert anchors["OPNUSDT"]["observation_count"] == 2
    assert anchors["OPNUSDT"]["first_discovered_at"] == "2026-08-18T01:00:00+00:00"
    assert anchors["OPNUSDT"]["max_forward_return_pct"] == 8.0
