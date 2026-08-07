from __future__ import annotations

"""Closed-candle premium-zone retest confirmation for v3.3.35."""

from typing import Any, Mapping

import pandas as pd

from .config import CONFIG
from .indicators import calc_ema


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _bearish_volume_share(frame: pd.DataFrame) -> float:
    if frame.empty:
        return 1.0
    volumes = frame["quote_volume"].astype(float)
    total = float(volumes.sum())
    if total <= 0:
        return 1.0
    bearish = frame[frame["close"].astype(float) < frame["open"].astype(float)]
    return float(bearish["quote_volume"].astype(float).sum()) / total


def assess_premium_retest_confirmation(
    frame: pd.DataFrame,
    *,
    retest_required: bool,
    retest_zone: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Require touch -> acceptance close -> later hold close.

    The final hold candle must remain above the zone and EMA13, preserve a
    higher low, show contracting sell-volume share, and renew bullish volume.
    No intrabar ordering is invented.
    """

    if not retest_required:
        return {
            "applicable": False,
            "passed": True,
            "reason": "RETEST_NOT_REQUIRED",
            "stage": "NOT_REQUIRED",
        }
    zone = dict(retest_zone or {})
    bottom = _float(zone.get("bottom"))
    top = _float(zone.get("top"))
    if bottom <= 0 or top < bottom:
        return {
            "applicable": True,
            "passed": False,
            "reason": "RETEST_ZONE_INVALID",
            "stage": "WAIT_RETEST_ZONE",
            "zone": zone,
        }

    required = max(
        int(CONFIG.get("PRE_PUMP_RETEST_LOOKBACK_BARS", 12)) + 3,
        int(CONFIG.get("EMA_FAST", 13)) + 5,
        int(CONFIG.get("PRE_PUMP_RETEST_VOLUME_BASELINE_BARS", 8)) + 5,
    )
    if frame is None or len(frame) < required:
        return {
            "applicable": True,
            "passed": False,
            "reason": "PREMIUM_RETEST_HISTORY_INSUFFICIENT",
            "stage": "WAIT_RETEST",
            "required_bars": required,
            "actual_bars": 0 if frame is None else int(len(frame)),
            "zone": zone,
        }

    data = frame.copy().reset_index(drop=True)
    close = data["close"].astype(float)
    ema13 = calc_ema(close, int(CONFIG.get("EMA_FAST", 13)))
    lookback = int(CONFIG.get("PRE_PUMP_RETEST_LOOKBACK_BARS", 12))
    start = max(0, len(data) - lookback - 2)
    end = len(data) - 2  # reserve latest candle as the post-acceptance hold
    touch_index = None
    for idx in range(start, end):
        high = _float(data["high"].iloc[idx])
        low = _float(data["low"].iloc[idx])
        if high >= bottom and low <= top:
            touch_index = idx

    if touch_index is None:
        return {
            "applicable": True,
            "passed": False,
            "reason": "PREMIUM_RETEST_TOUCH_MISSING",
            "stage": "WAIT_RETEST",
            "zone": zone,
        }

    buffer_fraction = float(
        CONFIG.get("PRE_PUMP_RETEST_CLOSE_BUFFER_PCT", 0.0)
    ) / 100.0
    acceptance_index = None
    for idx in range(touch_index + 1, len(data) - 1):
        candle_close = _float(close.iloc[idx])
        candle_open = _float(data["open"].iloc[idx])
        ema_value = _float(ema13.iloc[idx])
        if (
            candle_close >= top * (1.0 + buffer_fraction)
            and candle_close > ema_value
            and candle_close > candle_open
        ):
            acceptance_index = idx
            break

    if acceptance_index is None:
        return {
            "applicable": True,
            "passed": False,
            "reason": "PREMIUM_RETEST_ACCEPTANCE_CLOSE_MISSING",
            "stage": "ARMED",
            "touch_index": touch_index,
            "zone": zone,
        }

    hold_index = len(data) - 1
    if hold_index <= acceptance_index:
        return {
            "applicable": True,
            "passed": False,
            "reason": "PREMIUM_RETEST_HOLD_CANDLE_PENDING",
            "stage": "ARMED",
            "touch_index": touch_index,
            "acceptance_index": acceptance_index,
            "zone": zone,
        }

    hold_close = _float(close.iloc[hold_index])
    hold_open = _float(data["open"].iloc[hold_index])
    hold_low = _float(data["low"].iloc[hold_index])
    acceptance_low = _float(data["low"].iloc[acceptance_index])
    touch_low = _float(data["low"].iloc[touch_index])
    hold_above_zone = hold_close >= top * (1.0 + buffer_fraction)
    hold_above_ema = hold_close > _float(ema13.iloc[hold_index])
    higher_low = hold_low > min(touch_low, acceptance_low)

    hold_min = max(2, int(CONFIG.get("PRE_PUMP_RETEST_EMA_HOLD_MIN_BARS", 2)))
    recent_closes = close.iloc[-hold_min:]
    recent_ema = ema13.iloc[-hold_min:]
    ema_hold_count = sum(
        1 for value, ema_value in zip(recent_closes, recent_ema)
        if _float(value) > _float(ema_value)
    )
    ema_hold_pass = ema_hold_count >= hold_min

    volume_window = max(2, int(CONFIG.get("PRE_PUMP_RETEST_VOLUME_WINDOW_BARS", 3)))
    recent = data.iloc[-volume_window:]
    prior_start = max(0, touch_index - volume_window + 1)
    prior = data.iloc[prior_start:touch_index + 1]
    sell_share_recent = _bearish_volume_share(recent)
    sell_share_prior = _bearish_volume_share(prior)
    sell_volume_contracting = sell_share_recent < sell_share_prior

    baseline_bars = max(3, int(CONFIG.get("PRE_PUMP_RETEST_VOLUME_BASELINE_BARS", 8)))
    baseline = data["quote_volume"].astype(float).iloc[-(baseline_bars + 1):-1]
    baseline_median = float(baseline.median()) if not baseline.empty else 0.0
    latest_volume = _float(data["quote_volume"].iloc[-1])
    volume_acceleration = latest_volume / baseline_median if baseline_median > 0 else 0.0
    latest_bullish = hold_close > hold_open
    buy_volume_reacceleration = bool(
        latest_bullish
        and volume_acceleration
        >= float(CONFIG.get("PRE_PUMP_RETEST_BUY_VOLUME_ACCEL_MIN", 1.05))
    )

    passed = all((
        hold_above_zone,
        hold_above_ema,
        higher_low,
        ema_hold_pass,
        sell_volume_contracting,
        buy_volume_reacceleration,
    ))
    if not hold_above_zone or not hold_above_ema:
        reason = "PREMIUM_RETEST_HOLD_FAILED"
    elif not higher_low:
        reason = "PREMIUM_RETEST_HIGHER_LOW_MISSING"
    elif not ema_hold_pass:
        reason = "PREMIUM_RETEST_EMA13_HOLD_INSUFFICIENT"
    elif not sell_volume_contracting:
        reason = "PREMIUM_RETEST_SELL_VOLUME_NOT_CONTRACTING"
    elif not buy_volume_reacceleration:
        reason = "PREMIUM_RETEST_BUY_VOLUME_NOT_REACCELERATING"
    else:
        reason = "PREMIUM_RETEST_TWO_STAGE_CONFIRMED"

    def close_marker(index: int) -> str:
        if "close_time" in data:
            return str(data["close_time"].iloc[index])
        return f"FRAME_INDEX:{index}"

    return {
        "applicable": True,
        "passed": passed,
        "reason": reason,
        "stage": "CONFIRMED" if passed else "ARMED",
        "zone": zone,
        "touch_index": touch_index,
        "acceptance_index": acceptance_index,
        "hold_index": hold_index,
        "touch_close_time": close_marker(touch_index),
        "acceptance_close_time": close_marker(acceptance_index),
        "hold_close_time": close_marker(hold_index),
        "hold_above_zone": hold_above_zone,
        "hold_above_ema13": hold_above_ema,
        "higher_low": higher_low,
        "ema13_hold_count": ema_hold_count,
        "ema13_hold_min": hold_min,
        "sell_volume_share_recent": round(sell_share_recent, 6),
        "sell_volume_share_prior": round(sell_share_prior, 6),
        "sell_volume_contracting": sell_volume_contracting,
        "volume_acceleration": round(volume_acceleration, 6),
        "buy_volume_reacceleration": buy_volume_reacceleration,
    }


__all__ = ["assess_premium_retest_confirmation"]
