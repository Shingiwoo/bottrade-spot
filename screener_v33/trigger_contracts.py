from __future__ import annotations

from typing import Any

import pandas as pd

from .config import CONFIG, ensure_utc_timestamp
from .indicators import calc_ema, pullback_trigger
from .premium_retest import assess_premium_retest_confirmation


def _pullback_execution_contract(
    record: dict[str, Any],
    trigger_frame: pd.DataFrame,
    production_schema: bool,
) -> dict[str, Any]:
    """Validate the 5m execution trigger for a 15m Pullback setup."""
    if not production_schema:
        immutable = record.get("pullback_trigger")
        passed = (
            bool(immutable.get("confirmed", False))
            if immutable is not None
            else True
        )
        return {
            "mode": "PULLBACK",
            "passed": passed,
            "reason": (
                "LEGACY_IMMUTABLE_PULLBACK_TRIGGER_CONFIRMED"
                if passed
                else "LEGACY_IMMUTABLE_PULLBACK_TRIGGER_NOT_CONFIRMED"
            ),
            "evidence": immutable or {
                "legacy_fixture_without_trigger_evidence": True,
            },
        }

    required = max(
        int(CONFIG["EMA_FAST"]) + 4,
        int(CONFIG["PULLBACK_EXECUTION_MICRO_LOOKBACK_5M"]) + 3,
    )
    if len(trigger_frame) < required:
        immutable = record.get("pullback_trigger")
        if immutable is not None and not production_schema:
            passed = bool(immutable.get("confirmed", False))
            return {
                "mode": "PULLBACK",
                "passed": passed,
                "reason": (
                    "LEGACY_IMMUTABLE_PULLBACK_TRIGGER_CONFIRMED"
                    if passed
                    else "LEGACY_IMMUTABLE_PULLBACK_TRIGGER_NOT_CONFIRMED"
                ),
                "evidence": immutable,
            }
        return {
            "mode": "PULLBACK",
            "passed": False,
            "reason": "PULLBACK_5M_HISTORY_INSUFFICIENT",
            "evidence": {
                "required_bars": required,
                "actual_bars": int(len(trigger_frame)),
            },
        }

    frame = trigger_frame.copy().reset_index(drop=True)
    ema = calc_ema(frame["close"], int(CONFIG["EMA_FAST"]))
    latest_close = float(frame["close"].iloc[-1])
    previous_close = float(frame["close"].iloc[-2])
    latest_ema = float(ema.iloc[-1])
    previous_ema = float(ema.iloc[-2])
    ema_reference = float(ema.iloc[-4])
    latest_open = float(
        frame["open"].iloc[-1]
        if "open" in frame else previous_close
    )
    bullish_close = latest_close > latest_open
    ema_rising = latest_ema > ema_reference

    micro_lookback = int(
        CONFIG["PULLBACK_EXECUTION_MICRO_LOOKBACK_5M"]
    )
    prior = frame.iloc[-(micro_lookback + 1):-1]
    if "high" in prior:
        micro_lh = float(prior["high"].astype(float).max())
    else:
        micro_lh = float(prior["close"].astype(float).max())

    ema_reclaim = (
        previous_close <= previous_ema
        and latest_close > latest_ema
        and bullish_close
    )
    micro_lh_reclaim = (
        latest_close > micro_lh
        and latest_close > latest_ema
        and bullish_close
    )

    accept_bars = int(
        CONFIG["PULLBACK_EXECUTION_EMA_ACCEPT_BARS_5M"]
    )
    recent = frame.tail(accept_bars)
    recent_ema = ema.tail(accept_bars)
    ema_acceptance = (
        len(recent) == accept_bars
        and all(
            float(close) > float(ema_value)
            for close, ema_value in zip(
                recent["close"],
                recent_ema,
            )
        )
        and ema_rising
        and bullish_close
    )
    passed = bool(
        ema_reclaim
        or micro_lh_reclaim
        or ema_acceptance
    )
    if ema_reclaim:
        reason = "PULLBACK_5M_EMA13_RECLAIM"
    elif micro_lh_reclaim:
        reason = "PULLBACK_5M_MICRO_LH_RECLAIM"
    elif ema_acceptance:
        reason = "PULLBACK_5M_EMA13_ACCEPTANCE"
    else:
        reason = "PULLBACK_5M_EXECUTION_TRIGGER_NOT_CONFIRMED"

    return {
        "mode": "PULLBACK",
        "passed": passed,
        "reason": reason,
        "setup_timeframe": "15m",
        "execution_timeframe": "5m",
        "evidence": {
            "latest_close": latest_close,
            "previous_close": previous_close,
            "latest_ema13": latest_ema,
            "previous_ema13": previous_ema,
            "ema13_rising": bool(ema_rising),
            "bullish_close": bool(bullish_close),
            "micro_lh": micro_lh,
            "ema_reclaim": bool(ema_reclaim),
            "micro_lh_reclaim": bool(micro_lh_reclaim),
            "ema_acceptance": bool(ema_acceptance),
            "immutable_15m_setup": record.get(
                "pullback_trigger",
                {},
            ),
        },
    }



def pump_trigger_contract(
    record: dict[str, Any],
    trigger_frame: pd.DataFrame,
) -> dict[str, Any]:
    """Validate closed-candle execution ownership for Pump lanes.

    v3.3.25 treated every Pump candidate as execution-confirmed.  The
    contract below is intentionally mode-owned and fail-closed for current
    schemas: a setup must show a fresh EMA13 reclaim/acceptance or local
    micro-high break, a bullish closed candle, rising EMA13, and renewed
    quote-volume participation.  Legacy fixtures remain readable.
    """
    mode = str(record.get("watch_lane", "PUMP"))
    production_schema = str(record.get("schema_version", "")) >= "3.3.27"
    if not production_schema:
        return {
            "mode": mode,
            "passed": True,
            "reason": "LEGACY_PRE_3326_PUMP_TRIGGER_CONTRACT",
            "evidence": {"legacy_schema": record.get("schema_version")},
        }
    if trigger_frame.empty:
        return {
            "mode": mode,
            "passed": False,
            "reason": "PUMP_TRIGGER_FRAME_EMPTY",
            "evidence": {},
        }

    required_columns = {"open", "high", "close", "quote_volume"}
    missing = sorted(required_columns - set(trigger_frame.columns))
    required_bars = max(
        int(CONFIG["EMA_FAST"]) + 4,
        int(CONFIG["PUMP_TRIGGER_VOLUME_LOOKBACK"]) + 3,
        int(CONFIG["PUMP_TRIGGER_MICRO_LOOKBACK"]) + 2,
    )
    if missing or len(trigger_frame) < required_bars:
        return {
            "mode": mode,
            "passed": False,
            "reason": "PUMP_TRIGGER_HISTORY_INSUFFICIENT",
            "evidence": {
                "required_bars": required_bars,
                "actual_bars": int(len(trigger_frame)),
                "missing_columns": missing,
            },
        }

    frame = trigger_frame.copy().reset_index(drop=True)
    close = frame["close"].astype(float)
    ema13 = calc_ema(close, int(CONFIG["EMA_FAST"]))
    latest_close = float(close.iloc[-1])
    previous_close = float(close.iloc[-2])
    latest_open = float(frame["open"].iloc[-1])
    latest_ema = float(ema13.iloc[-1])
    previous_ema = float(ema13.iloc[-2])
    reference_ema = float(ema13.iloc[-4])
    bullish_close = latest_close > latest_open
    ema13_rising = latest_ema > reference_ema
    close_above_ema13 = latest_close > latest_ema

    micro_lookback = int(CONFIG["PUMP_TRIGGER_MICRO_LOOKBACK"])
    prior = frame.iloc[-(micro_lookback + 1):-1]
    micro_high = float(prior["high"].astype(float).max())
    micro_break = latest_close > micro_high
    ema_reclaim = (
        previous_close <= previous_ema
        and latest_close > latest_ema
    )
    accept_bars = int(CONFIG["PUMP_TRIGGER_EMA_ACCEPT_BARS"])
    accepted = (
        len(frame) >= accept_bars
        and all(
            float(value) > float(ema_value)
            for value, ema_value in zip(
                close.tail(accept_bars),
                ema13.tail(accept_bars),
            )
        )
    )

    volume_lookback = int(CONFIG["PUMP_TRIGGER_VOLUME_LOOKBACK"])
    baseline = frame["quote_volume"].astype(float).iloc[
        -(volume_lookback + 1):-1
    ].median()
    latest_volume = float(frame["quote_volume"].iloc[-1])
    volume_acceleration = (
        latest_volume / float(baseline)
        if float(baseline) > 0 else 0.0
    )
    immutable_reload = record.get("fast_reload", {})
    immutable_volume_acceleration = float(
        immutable_reload.get("volume_acceleration", 0.0) or 0.0
    )

    fresh_price_trigger = bool(micro_break or ema_reclaim or accepted)
    common = bool(
        bullish_close
        and ema13_rising
        and close_above_ema13
        and fresh_price_trigger
    )
    if mode == "FAST_RELOAD":
        volume_pass = max(
            volume_acceleration,
            immutable_volume_acceleration,
        ) >= float(CONFIG["PUMP_TRIGGER_FAST_RELOAD_MIN_VOLUME_ACCEL"])
        pattern_pass = bool(immutable_reload.get("detected", False))
        passed = bool(common and volume_pass and pattern_pass)
    elif mode in {"PUMP_SQUEEZE", "REVERSAL_WATCH"}:
        volume_pass = volume_acceleration >= float(
            CONFIG["PUMP_TRIGGER_MIN_VOLUME_ACCEL"]
        )
        pattern_pass = True
        # Squeeze/reversal execution requires an actual reclaim or break; an
        # already-extended two-bar hold alone is not a fresh owner trigger.
        fresh_price_trigger = bool(micro_break or ema_reclaim)
        passed = bool(
            bullish_close
            and ema13_rising
            and close_above_ema13
            and fresh_price_trigger
            and volume_pass
        )
    else:
        volume_pass = False
        pattern_pass = False
        passed = False

    if passed:
        reason = f"{mode}_CLOSED_TRIGGER_CONFIRMED"
    elif not pattern_pass:
        reason = f"{mode}_SETUP_PATTERN_NOT_OWNED"
    elif not bullish_close:
        reason = f"{mode}_TRIGGER_CANDLE_NOT_BULLISH"
    elif not ema13_rising or not close_above_ema13:
        reason = f"{mode}_EMA13_ACCEPTANCE_FAILED"
    elif not fresh_price_trigger:
        reason = f"{mode}_FRESH_BREAK_OR_RECLAIM_MISSING"
    elif not volume_pass:
        reason = f"{mode}_VOLUME_REACCELERATION_MISSING"
    else:
        reason = f"{mode}_TRIGGER_NOT_CONFIRMED"

    return {
        "mode": mode,
        "passed": bool(passed),
        "reason": reason,
        "execution_timeframe": str(
            CONFIG["TRIGGER_INTERVALS_PUMP"].get(mode, "5m")
        ),
        "evidence": {
            "latest_close": latest_close,
            "previous_close": previous_close,
            "latest_ema13": latest_ema,
            "previous_ema13": previous_ema,
            "ema13_rising": bool(ema13_rising),
            "close_above_ema13": bool(close_above_ema13),
            "bullish_close": bool(bullish_close),
            "micro_high": micro_high,
            "micro_break": bool(micro_break),
            "ema_reclaim": bool(ema_reclaim),
            "ema_acceptance": bool(accepted),
            "volume_acceleration": round(volume_acceleration, 4),
            "immutable_volume_acceleration": round(
                immutable_volume_acceleration, 4
            ),
            "volume_pass": bool(volume_pass),
            "pattern_pass": bool(pattern_pass),
        },
    }


def pump_phase_freshness_contract(
    record: dict[str, Any],
    phase: dict[str, Any],
    validated_at: pd.Timestamp,
) -> dict[str, Any]:
    """Validate that a Pump execution trigger still owns a fresh setup.

    FAST_RELOAD owns its freshness through the immutable reload pattern and is
    intentionally not constrained by the Squeeze/Reversal age window. Current
    PUMP_SQUEEZE and REVERSAL_WATCH records must use point-in-time 15m phase
    evidence and must trigger before the original setup snapshot becomes stale.
    """
    mode = str(record.get("watch_lane", "PUMP"))
    production_schema = str(record.get("schema_version", "")) >= "3.3.27"
    if not production_schema:
        return {
            "mode": mode,
            "passed": True,
            "reason": "LEGACY_PRE_3327_PUMP_PHASE_CONTRACT",
            "evidence": {"legacy_schema": record.get("schema_version")},
        }
    if mode == "FAST_RELOAD":
        return {
            "mode": mode,
            "passed": True,
            "reason": "FAST_RELOAD_PHASE_OWNED_BY_PATTERN",
            "evidence": {
                "phase": phase,
                "setup_age_minutes": 0.0,
            },
        }
    if mode not in {"PUMP_SQUEEZE", "REVERSAL_WATCH"}:
        return {
            "mode": mode,
            "passed": False,
            "reason": "PUMP_PHASE_MODE_NOT_SUPPORTED",
            "evidence": {"phase": phase},
        }

    snapshot_raw = record.get("snapshot_as_of")
    setup_age_minutes = None
    snapshot_valid = False
    if snapshot_raw:
        try:
            snapshot_at = ensure_utc_timestamp(snapshot_raw)
            setup_age_minutes = max(
                0.0,
                (ensure_utc_timestamp(validated_at) - snapshot_at)
                .total_seconds() / 60.0,
            )
            snapshot_valid = True
        except Exception:
            snapshot_valid = False

    max_age = float(
        CONFIG[
            "PUMP_SQUEEZE_TRIGGER_MAX_AGE_MINUTES"
            if mode == "PUMP_SQUEEZE"
            else "PUMP_REVERSAL_TRIGGER_MAX_AGE_MINUTES"
        ]
    )
    age_pass = bool(
        snapshot_valid
        and setup_age_minutes is not None
        and setup_age_minutes <= max_age
    )

    phase_name = str(phase.get("phase", "UNKNOWN"))
    phase_available = bool(phase.get("available", False))
    bars_since_peak = int(phase.get("bars_since_peak", 0) or 0)
    drawdown = float(phase.get("drawdown_from_peak_pct", 0.0) or 0.0)
    if phase_name in {"NO_RECENT_IMPULSE", "INITIAL_IMPULSE"}:
        phase_pass = phase_available
    elif phase_name == "ACTIVE_CONTINUATION":
        phase_pass = bool(
            phase_available
            and bars_since_peak
            <= int(CONFIG["PUMP_PHASE_MAX_BARS_SINCE_PEAK"])
            and drawdown
            <= float(CONFIG["PUMP_PHASE_MAX_DRAWDOWN_PCT"])
        )
    else:
        phase_pass = False

    passed = bool(age_pass and phase_pass)
    if not snapshot_valid:
        reason = f"{mode}_SNAPSHOT_TIME_UNAVAILABLE"
    elif not age_pass:
        reason = f"{mode}_SETUP_SNAPSHOT_STALE"
    elif not phase_available:
        reason = f"{mode}_PHASE_HISTORY_UNAVAILABLE"
    elif not phase_pass:
        reason = f"{mode}_PHASE_NOT_FRESH"
    else:
        reason = f"{mode}_PHASE_FRESH"

    return {
        "mode": mode,
        "passed": passed,
        "reason": reason,
        "evidence": {
            "snapshot_as_of": snapshot_raw,
            "validated_at": ensure_utc_timestamp(validated_at).isoformat(),
            "setup_age_minutes": (
                round(setup_age_minutes, 4)
                if setup_age_minutes is not None else None
            ),
            "max_setup_age_minutes": max_age,
            "age_pass": age_pass,
            "phase_name": phase_name,
            "phase_available": phase_available,
            "bars_since_peak": bars_since_peak,
            "max_bars_since_peak": int(
                CONFIG["PUMP_PHASE_MAX_BARS_SINCE_PEAK"]
            ),
            "drawdown_from_peak_pct": round(drawdown, 4),
            "max_drawdown_pct": float(
                CONFIG["PUMP_PHASE_MAX_DRAWDOWN_PCT"]
            ),
            "phase_pass": phase_pass,
            "phase": phase,
        },
    }

def main_trigger_contract(
    record: dict[str, Any],
    trigger_frame: pd.DataFrame,
) -> dict[str, Any]:
    """Validate execution ownership for each Main strategy."""
    mode = str(record.get("best_mode", ""))
    production_schema = str(
        record.get("schema_version", "")
    ) >= "3.3.22"

    if trigger_frame.empty:
        return {
            "mode": mode,
            "passed": False,
            "reason": "TRIGGER_FRAME_EMPTY",
        }

    latest_close = float(trigger_frame["close"].iloc[-1])

    if mode == "PULLBACK":
        return _pullback_execution_contract(
            record,
            trigger_frame,
            production_schema,
        )

    if mode == "PRE_PUMP_STRUCTURE_ARMED":
        required_columns = {"open", "high", "close", "quote_volume"}
        missing = sorted(required_columns - set(trigger_frame.columns))
        required_bars = max(
            int(CONFIG["EMA_FAST"]) + 4,
            int(CONFIG["PRE_PUMP_TRIGGER_MICRO_LOOKBACK"]) + 2,
            int(CONFIG["PRE_PUMP_TRIGGER_VOLUME_LOOKBACK"]) + 2,
        )
        if missing or len(trigger_frame) < required_bars:
            return {
                "mode": mode,
                "passed": False,
                "reason": "PRE_PUMP_TRIGGER_HISTORY_INSUFFICIENT",
                "evidence": {
                    "required_bars": required_bars,
                    "actual_bars": int(len(trigger_frame)),
                    "missing_columns": missing,
                },
            }
        frame = trigger_frame.copy().reset_index(drop=True)
        close = frame["close"].astype(float)
        ema13 = calc_ema(close, int(CONFIG["EMA_FAST"]))
        latest_close = float(close.iloc[-1])
        previous_close = float(close.iloc[-2])
        latest_open = float(frame["open"].iloc[-1])
        latest_ema = float(ema13.iloc[-1])
        previous_ema = float(ema13.iloc[-2])
        reference_ema = float(ema13.iloc[-4])
        bullish_close = latest_close > latest_open
        ema_rising = latest_ema > reference_ema
        close_above_ema = latest_close > latest_ema
        micro_lookback = int(CONFIG["PRE_PUMP_TRIGGER_MICRO_LOOKBACK"])
        prior = frame.iloc[-(micro_lookback + 1):-1]
        micro_high = float(prior["high"].astype(float).max())
        micro_break = latest_close > micro_high
        ema_reclaim = previous_close <= previous_ema and latest_close > latest_ema
        accepted = all(
            float(value) > float(ema_value)
            for value, ema_value in zip(close.tail(2), ema13.tail(2))
        )
        volume_lookback = int(CONFIG["PRE_PUMP_TRIGGER_VOLUME_LOOKBACK"])
        baseline = frame["quote_volume"].astype(float).iloc[
            -(volume_lookback + 1):-1
        ].median()
        latest_volume = float(frame["quote_volume"].iloc[-1])
        volume_acceleration = (
            latest_volume / float(baseline) if float(baseline) > 0 else 0.0
        )
        volume_pass = volume_acceleration >= float(
            CONFIG["PRE_PUMP_TRIGGER_VOLUME_ACCEL_MIN"]
        )
        immutable = record.get("pre_pump_structure", {})
        trigger_reference = float(
            immutable.get(
                "trigger_reference",
                record.get("trade_reference", {}).get("entry_reference", 0.0),
            )
            or 0.0
        )
        immutable_structure_pass = bool(
            immutable.get("eligible", False)
            and str((immutable.get("internal_event") or {}).get("direction", ""))
            != "BEARISH"
        )
        retest_required = bool(immutable.get("retest_required", False))
        retest_zone = immutable.get("retest_zone") or {}
        retest_confirmation = assess_premium_retest_confirmation(
            frame,
            retest_required=retest_required,
            retest_zone=retest_zone,
        )
        retest_touched = retest_confirmation.get("touch_index") is not None
        retest_accepted = bool(retest_confirmation.get("passed", False))
        hold_count = 0
        for value, ema_value in zip(reversed(close.tolist()), reversed(ema13.tolist())):
            if float(value) > float(ema_value):
                hold_count += 1
            else:
                break
        half = max(2, micro_lookback // 2)
        recent_lows = frame["low"].astype(float).iloc[-half:]
        prior_lows = frame["low"].astype(float).iloc[-(half * 2):-half]
        higher_low = bool(
            not recent_lows.empty
            and not prior_lows.empty
            and float(recent_lows.min()) > float(prior_lows.min())
        )
        rearm_hold_min = int(CONFIG.get("PRE_PUMP_REARM_HOLD_MIN_BARS", 4))
        rearm_structure_pass = bool(
            hold_count >= rearm_hold_min
            and higher_low
            and ema_rising
        )
        fresh_price_trigger = bool(micro_break or ema_reclaim or accepted)
        passed = bool(
            immutable_structure_pass
            and trigger_reference > 0
            and latest_close >= trigger_reference
            and bullish_close
            and ema_rising
            and close_above_ema
            and fresh_price_trigger
            and volume_pass
            and retest_accepted
        )
        if passed:
            reason = "PRE_PUMP_CLOSED_TRIGGER_CONFIRMED"
        elif not immutable_structure_pass:
            reason = "PRE_PUMP_IMMUTABLE_STRUCTURE_NOT_OWNED"
        elif trigger_reference <= 0 or latest_close < trigger_reference:
            reason = "PRE_PUMP_STRUCTURE_TRIGGER_NOT_RECLAIMED"
        elif not bullish_close:
            reason = "PRE_PUMP_TRIGGER_CANDLE_NOT_BULLISH"
        elif not ema_rising or not close_above_ema:
            reason = "PRE_PUMP_EMA13_ACCEPTANCE_FAILED"
        elif not retest_accepted:
            reason = str(
                retest_confirmation.get("reason")
                or "PRE_PUMP_RETEST_NOT_ACCEPTED"
            )
        elif not fresh_price_trigger:
            reason = "PRE_PUMP_FRESH_BREAK_OR_RECLAIM_MISSING"
        elif not volume_pass:
            reason = "PRE_PUMP_VOLUME_REACCELERATION_MISSING"
        else:
            reason = "PRE_PUMP_TRIGGER_NOT_CONFIRMED"
        return {
            "mode": mode,
            "passed": passed,
            "reason": reason,
            "setup_timeframe": "15m",
            "execution_timeframe": "5m",
            "evidence": {
                "latest_close": latest_close,
                "trigger_reference": trigger_reference,
                "latest_ema13": latest_ema,
                "ema13_rising": bool(ema_rising),
                "close_above_ema13": bool(close_above_ema),
                "bullish_close": bool(bullish_close),
                "micro_high": micro_high,
                "micro_break": bool(micro_break),
                "ema_reclaim": bool(ema_reclaim),
                "ema_acceptance": bool(accepted),
                "volume_acceleration": round(volume_acceleration, 4),
                "volume_pass": bool(volume_pass),
                "immutable_structure_pass": immutable_structure_pass,
                "retest_required": retest_required,
                "retest_touched": retest_touched,
                "retest_accepted": retest_accepted,
                "retest_zone": retest_zone,
                "premium_retest_confirmation": retest_confirmation,
                "ema13_hold_count": hold_count,
                "ema13_hold_min_for_rearm": rearm_hold_min,
                "higher_low": higher_low,
                "rearm_structure_pass": rearm_structure_pass,
            },
        }

    if mode == "BREAKOUT":
        breakout = record.get("breakout", {})
        resistance = float(
            breakout.get("resistance", 0.0) or 0.0
        )
        immutable_pass = bool(
            breakout.get("confirmed")
            or breakout.get("accepted")
        )
        passed = (
            immutable_pass
            and resistance > 0
            and latest_close > resistance
        )
        return {
            "mode": mode,
            "passed": passed,
            "reason": (
                "BREAKOUT_ACCEPTANCE_HELD"
                if passed
                else "BREAKOUT_ACCEPTANCE_LOST"
            ),
            "evidence": {
                "immutable_breakout": breakout,
                "latest_close": latest_close,
                "resistance": resistance,
            },
        }

    if mode == "CONTINUATION_RECLAIM":
        continuation = record.get(
            "continuation_reclaim",
            {},
        )
        micro_lh = float(
            continuation.get("micro_lh", 0.0) or 0.0
        )
        continuation_detected = bool(
            continuation.get(
                "detected",
                not production_schema,
            )
        )
        spread_pct = float(record.get("spread_pct", 0.0) or 0.0)
        fixed_buffer_pct = float(CONFIG["MAIN_CONTINUATION_BREAKOUT_BUFFER_PCT"])
        required_buffer_pct = max(
            fixed_buffer_pct,
            spread_pct * float(CONFIG["MAIN_CONTINUATION_BREAKOUT_SPREAD_MULT"]),
        )
        required_close = micro_lh * (1.0 + required_buffer_pct / 100.0)
        passed = (
            continuation_detected
            and not continuation.get("blockers", [])
            and micro_lh > 0
            and latest_close > required_close
        )
        return {
            "mode": mode,
            "passed": passed,
            "reason": (
                "CONTINUATION_MICRO_LH_RECLAIMED"
                if passed
                else "CONTINUATION_MICRO_LH_NOT_RECLAIMED"
            ),
            "evidence": {
                "micro_lh": micro_lh,
                "latest_close": latest_close,
                "detected": continuation_detected,
                "blockers": continuation.get("blockers", []),
                "required_buffer_pct": round(required_buffer_pct, 6),
                "required_close": round(required_close, 10),
                "breakout_margin_pct": round((latest_close / micro_lh - 1.0) * 100.0, 6) if micro_lh > 0 else None,
            },
        }

    if mode == "INITIAL_IMPULSE_15M":
        initial = record.get("initial_impulse_15m", {})
        trigger = float(
            initial.get("trigger_reference", 0.0) or 0.0
        )
        passed = (
            bool(initial.get("detected", False))
            and trigger > 0
            and latest_close >= trigger
        )
        return {
            "mode": mode,
            "passed": passed,
            "reason": (
                "INITIAL_IMPULSE_TRIGGER_HELD"
                if passed
                else "INITIAL_IMPULSE_TRIGGER_NOT_HELD"
            ),
            "evidence": {
                "trigger_reference": trigger,
                "latest_close": latest_close,
                "detected": initial.get("detected"),
            },
        }

    if mode == "VOL_ANOMALY":
        return {
            "mode": mode,
            "passed": False,
            "reason": "VOL_ANOMALY_HAS_NO_EXECUTION_TRIGGER",
        }

    return {
        "mode": mode,
        "passed": not production_schema,
        "reason": (
            "LEGACY_PRE_3322_TRIGGER_CONTRACT"
            if not production_schema
            else "UNKNOWN_MAIN_TRIGGER_CONTRACT"
        ),
    }
