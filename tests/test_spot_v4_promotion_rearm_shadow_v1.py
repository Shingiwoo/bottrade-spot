from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_promotion_rearm_shadow_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_promotion_rearm_shadow_v1_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

from screener_v33.spot_v4.contracts import continuation_acceptance_proxy


def frame5(*, count: int = 40, start: float = 100.0, step: float = 0.20) -> pd.DataFrame:
    base = datetime(2026, 8, 8, 0, 0, tzinfo=UTC)
    rows = []
    for i in range(count):
        close = start + i * step
        # Prior window has heavier bearish volume; recent bars become mostly bullish.
        bearish = 12 <= i < 20
        open_ = close + 0.05 if bearish else close - 0.05
        volume = 200.0 if bearish else 100.0
        rows.append(
            {
                "open_time": base + timedelta(minutes=5 * i),
                "close_time": base + timedelta(minutes=5 * (i + 1)) - timedelta(milliseconds=1),
                "open": open_,
                "high": close + 0.2,
                "low": close - 0.2,
                "close": close,
                "volume": volume,
            }
        )
    return pd.DataFrame(rows)


def frame15(*, count: int = 30) -> pd.DataFrame:
    base = datetime(2026, 8, 7, 20, 0, tzinfo=UTC)
    rows = []
    for i in range(count):
        close = 98.0 + i * 0.3
        rows.append(
            {
                "open_time": base + timedelta(minutes=15 * i),
                "close_time": base + timedelta(minutes=15 * (i + 1)) - timedelta(milliseconds=1),
                "open": close - 0.1,
                "high": close + 0.2,
                "low": close - 0.2,
                "close": close,
                "volume": 100.0,
            }
        )
    return pd.DataFrame(rows)


def test_consecutive_ema_hold_requires_four_bars_and_rising_ema() -> None:
    data = frame5()
    result = MOD.consecutive_ema13_hold(data)
    assert result["bars"] >= 4
    assert result["rising"] is True
    assert result["accepted"] is True


def test_opposing_volume_contracting_is_fail_closed_without_evidence() -> None:
    data = frame5(count=16)
    data["open"] = data["close"] - 0.1
    result = MOD.opposing_volume_contracting(data)
    assert result["available"] is True
    assert result["contracting"] is False


def test_persistent_acceptance_can_mature_after_structure_trigger() -> None:
    five = frame5()
    fifteen = frame15()
    trigger_at = pd.Timestamp(five.iloc[22]["close_time"]).to_pydatetime()
    accepted = MOD.find_persistent_acceptance(
        five,
        fifteen,
        trigger_at=trigger_at,
        next_generation_at=None,
        higher_low_evidence={"higher_low": True, "price": 101.0},
        acceptance_window_minutes=90,
        continuation_acceptance_proxy=continuation_acceptance_proxy,
    )
    assert accepted is not None
    assert accepted["acceptance"]["accepted_for_rearm_shadow"] is True
    assert accepted["hold_5m"]["bars"] >= 4 or accepted["hold_15m"]["bars"] >= 4
    assert accepted["opposing_volume"]["contracting"] is True


def test_next_generation_boundary_prevents_lookahead_acceptance() -> None:
    five = frame5()
    fifteen = frame15()
    trigger_at = pd.Timestamp(five.iloc[10]["close_time"]).to_pydatetime()
    next_at = pd.Timestamp(five.iloc[11]["close_time"]).to_pydatetime()
    accepted = MOD.find_persistent_acceptance(
        five,
        fifteen,
        trigger_at=trigger_at,
        next_generation_at=next_at,
        higher_low_evidence={"higher_low": True},
        acceptance_window_minutes=180,
        continuation_acceptance_proxy=continuation_acceptance_proxy,
    )
    assert accepted is None
