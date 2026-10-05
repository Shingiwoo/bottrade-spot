from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from spot_v4_web.focused_position_state import (
    STATE_SET,
    evaluate_shadow_state,
)

NOW = datetime(2026, 10, 5, 3, 0, 0, tzinfo=timezone.utc)


def _truth(
    *,
    current=105.0,
    entry=100.0,
    invalidation=90.0,
    current_return=5.0,
    mfe=6.0,
    mae=-2.0,
    giveback=1.0,
    age_minutes=120.0,
    position_type="ACTIVE_MANUAL_POSITION",
):
    return {
        "focused_position_id": "FP-TEST",
        "position_type": position_type,
        "symbol": "TESTUSDT",
        "actual_entry": entry if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "entry_at": "2026-10-05T01:00:00Z" if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "user_invalidation": invalidation if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "current_price": current if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "current_return_pct": current_return if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "mfe_pct": mfe if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "mae_pct": mae if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "profit_giveback_pp": giveback if position_type == "ACTIVE_MANUAL_POSITION" else None,
        "position_age": (
            {"minutes": age_minutes, "hours": age_minutes / 60.0}
            if position_type == "ACTIVE_MANUAL_POSITION"
            else None
        ),
    }


def _rows(interval: str, closes: list[float], *, volumes=None, lows=None):
    step = {"5m": 300, "15m": 900, "1h": 3600}[interval]
    start = NOW - timedelta(seconds=step * len(closes))
    volumes = volumes or [100.0] * len(closes)
    lows = lows or [close * 0.995 for close in closes]
    rows = []
    for index, close in enumerate(closes):
        open_at = start + timedelta(seconds=step * index)
        close_at = open_at + timedelta(seconds=step - 1)
        rows.append(
            {
                "open_time_ms": int(open_at.timestamp() * 1000),
                "close_time_ms": int(close_at.timestamp() * 1000),
                "open": close * 0.998,
                "high": close * 1.005,
                "low": lows[index],
                "close": close,
                "volume": volumes[index],
            }
        )
    return rows


def _env(interval: str, rows, *, status="FRESH"):
    return {
        "source_id": f"BINANCE_SPOT_KLINE_CACHE_{interval.upper()}",
        "status": status,
        "data": {"interval": interval, "candles": rows},
    }


def _healthy_closes(count=30, *, start=100.0, step=0.20):
    return [start + index * step for index in range(count)]


def _healthy_candles(*, flow="NEUTRAL", wick=False):
    one_h = _healthy_closes()
    fifteen = _healthy_closes(step=0.10)
    lows = [close * 0.995 for close in fifteen]
    if wick:
        lows[-1] = fifteen[-1] * 0.94

    five = _healthy_closes(step=0.02)
    volumes = [100.0] * len(five)
    if flow == "STRONG":
        base = five[-4]
        five[-3] = base * 1.003
        five[-2] = base * 1.006
        five[-1] = base * 1.010
        volumes[-3:] = [180.0, 190.0, 200.0]
    elif flow == "RECOVERING":
        base = five[-4]
        five[-3] = base * 1.001
        five[-2] = base * 1.002
        five[-1] = base * 1.003
    elif flow == "WEAK":
        base = five[-4]
        five[-3] = base * 0.998
        five[-2] = base * 0.996
        five[-1] = base * 0.994
    elif flow == "COLLAPSE":
        base = five[-4]
        five[-3] = base * 0.995
        five[-2] = base * 0.990
        five[-1] = base * 0.980

    return {
        "1h": _env("1h", _rows("1h", one_h)),
        "15m": _env("15m", _rows("15m", fifteen, lows=lows)),
        "5m": _env("5m", _rows("5m", five, volumes=volumes)),
    }


def _failed_reclaim_candles(*, flow="WEAK"):
    candles = _healthy_candles(flow=flow)
    closes = _healthy_closes(step=0.10)
    closes[-2] = closes[-3] * 0.965
    closes[-1] = closes[-2] * 0.995
    candles["15m"] = _env("15m", _rows("15m", closes))
    return candles


def _broken_1h_candles():
    candles = _healthy_candles(flow="WEAK")
    closes = _healthy_closes()
    closes[-2] = closes[-3] * 0.82
    closes[-1] = closes[-2] * 0.99
    candles["1h"] = _env("1h", _rows("1h", closes))
    return candles


def _market_rs(*, favorable=True, deteriorating=False):
    if favorable:
        s15 = s1h = "OUTPERFORMING"
        current = 1.2
        prior = 1.0
    else:
        s15 = s1h = "UNDERPERFORMING"
        current = -1.0
        prior = -0.5 if deteriorating else -1.0
    return (
        {
            "status": "FRESH",
            "data": {
                "relative_strength": {
                    "state_5m": s15,
                    "state_15m": s15,
                    "state_1h": s1h,
                    "coin_vs_btc_15m_pp": current,
                }
            },
        },
        {
            "status": "FRESH",
            "data": [
                {
                    "market_reference": {
                        "relative_strength": {
                            "coin_vs_btc_15m_pp": prior,
                        }
                    },
                    "sonar": {
                        "sonar_state": "BUILDING",
                        "sonar_pulse_count": 1,
                    },
                }
            ],
        },
    )


def _sonar(*, state="ARMED", reaccel=False, major=False):
    return {
        "status": "FRESH",
        "data": {
            "sonar_state": state,
            "sonar_pulse_count": 2,
            "new_pulse": reaccel,
            "new_trigger_keys": ["MICRO_RANK_ACCEL_1M"] if reaccel else [],
            "active_pulse_15m": 1 if state in {"BUILDING", "ARMED"} else 0,
            "motion_lane": "SECOND_LEG" if major else "NORMAL",
            "activity_state": "SECOND_LEG" if major else "ACTIVE",
            "features": {
                "leader_memory": {
                    "ever_top10_leader": major,
                    "prior_top10_leader": major,
                }
            },
        },
    }


def _external(*, supportive=False):
    return {
        "status": "FRESH",
        "data": {
            "latest_source": "CoinSonar V2",
            "latest_event_type": "MICRO_ACCELERATION" if supportive else "NONE",
            "latest_direction": "UP" if supportive else "FLAT",
            "latest_dominant_side": "BUYS" if supportive else None,
        },
    }


def _positioning(*, weakening=False, supportive=False):
    if weakening:
        oi, taker = -4.0, 0.75
    elif supportive:
        oi, taker = 4.0, 1.25
    else:
        oi, taker = 0.0, 1.0
    return {
        "status": "FRESH",
        "data": {
            "derivatives": {
                "oi_delta_1h_pct": oi,
                "taker_buy_sell_ratio": taker,
                "funding_rate_pct": 0.005,
            }
        },
    }


def _eval(
    *,
    truth=None,
    data_quality="DATA_PARTIAL",
    candles=None,
    sonar=None,
    market=None,
    history=None,
    positioning=None,
    external=None,
):
    if market is None or history is None:
        default_market, default_history = _market_rs()
        market = market or default_market
        history = history or default_history
    return evaluate_shadow_state(
        position_truth=truth or _truth(),
        data_quality=data_quality,
        candles=candles or _healthy_candles(),
        sonar=sonar or _sonar(state="NORMAL"),
        market_reference=market,
        historical_fuel=history,
        positioning=positioning or _positioning(),
        external_intelligence=external or _external(),
        now=NOW,
    )


def test_state_set_matches_fpi4_frozen_vocabulary():
    assert STATE_SET == {
        "HOLD_HEALTHY",
        "HOLD_STALLED",
        "CONTINUATION_READY",
        "CONTINUATION_ACTIVE",
        "SECOND_IGNITION_READY",
        "SECOND_IGNITION_ACTIVE",
        "PROFIT_PROTECTION",
        "HOLD_DEGRADED",
        "EXIT_WARNING",
        "INVALID",
        "DATA_STALE",
    }


def test_stale_packet_forces_data_stale_before_aggressive_state():
    state = _eval(
        data_quality="DATA_STALE",
        candles=_healthy_candles(flow="STRONG"),
        sonar=_sonar(reaccel=True),
    )
    assert state["state"] == "DATA_STALE"
    assert state["recommendation"] is None
    assert state["user_visible_action"] is None


def test_user_hard_invalidation_current_touch_is_invalid():
    state = _eval(
        truth=_truth(current=89.0, invalidation=90.0, current_return=-11.0),
    )
    assert state["state"] == "INVALID"
    assert "USER_HARD_INVALIDATION_TOUCHED_CURRENT_PRICE" in state["reason_codes"]


def test_single_wick_below_15m_support_reclaimed_is_not_exit():
    state = _eval(
        candles=_healthy_candles(flow="NEUTRAL", wick=True),
        sonar=_sonar(state="NORMAL"),
    )
    assert state["features"]["pullback_15m_shadow_proxy"]["state"] == "WICK_RECLAIMED"
    assert state["state"] == "HOLD_HEALTHY"
    assert state["state"] not in {"EXIT_WARNING", "INVALID"}


def test_failed_15m_reclaim_plus_weak_flow_plus_rs_deterioration_is_exit_warning():
    market, history = _market_rs(favorable=False, deteriorating=True)
    state = _eval(
        candles=_failed_reclaim_candles(flow="COLLAPSE"),
        market=market,
        history=history,
        sonar=_sonar(state="NORMAL"),
    )
    assert state["features"]["pullback_15m_shadow_proxy"]["state"] == "FAILED_RECLAIM"
    assert state["state"] == "EXIT_WARNING"


def test_closed_1h_break_is_invalid_shadow_path():
    state = _eval(
        candles=_broken_1h_candles(),
        sonar=_sonar(state="NORMAL"),
    )
    assert state["features"]["structure_1h_shadow_proxy"]["state"] == "BROKEN"
    assert state["state"] == "INVALID"
    assert "NOT_CANONICAL_STRUCTURE_AUTHORITY" in state["reason_codes"]


def test_vertical_profitable_move_with_giveback_and_htf_valid_is_profit_protection():
    state = _eval(
        truth=_truth(
            current=108.0,
            current_return=8.0,
            mfe=12.0,
            giveback=4.0,
            age_minutes=120.0,
        ),
        candles=_healthy_candles(flow="NEUTRAL"),
        sonar=_sonar(state="NORMAL"),
    )
    assert state["state"] == "PROFIT_PROTECTION"
    assert "NOT_AUTOMATIC_EXIT" in state["reason_codes"]


def test_second_ignition_requires_full_confluence_and_internal_reacceleration():
    state = _eval(
        candles=_healthy_candles(flow="STRONG"),
        sonar=_sonar(state="ARMED", reaccel=True),
        external=_external(supportive=True),
    )
    assert state["state"] == "SECOND_IGNITION_ACTIVE"
    assert "INTERNAL_SONAR_REACCELERATION" in state["reason_codes"]
    assert "EXTERNAL_AMPLIFIER_SUPPORTIVE" in state["reason_codes"]


def test_second_ignition_ready_when_confluence_exists_but_reacceleration_not_active():
    state = _eval(
        candles=_healthy_candles(flow="RECOVERING"),
        sonar=_sonar(state="BUILDING", reaccel=False),
    )
    assert state["state"] == "SECOND_IGNITION_READY"
    assert "REACCELERATION_NOT_YET_ACTIVE" in state["reason_codes"]


def test_stale_internal_sonar_is_not_consumed_for_second_ignition():
    stale = _sonar(state="ARMED", reaccel=True)
    stale["status"] = "STALE"
    state = _eval(
        candles=_healthy_candles(flow="STRONG"),
        sonar=stale,
    )
    assert state["features"]["internal_sonar"]["available"] is False
    assert state["features"]["internal_sonar"]["supportive"] is False
    assert state["features"]["internal_sonar"]["reacceleration"] is False
    assert state["state"] not in {
        "CONTINUATION_READY",
        "CONTINUATION_ACTIVE",
        "SECOND_IGNITION_READY",
        "SECOND_IGNITION_ACTIVE",
    }


def test_stale_optional_rs_and_positioning_are_not_consumed():
    market, history = _market_rs(favorable=False, deteriorating=True)
    market["status"] = "STALE"
    positioning = _positioning(weakening=True)
    positioning["status"] = "STALE"
    state = _eval(
        candles=_failed_reclaim_candles(flow="COLLAPSE"),
        market=market,
        history=history,
        positioning=positioning,
        sonar=_sonar(state="NORMAL"),
    )
    assert state["features"]["relative_strength"]["available"] is False
    assert state["features"]["reservoir_flow"]["available"] is False
    assert state["state"] != "EXIT_WARNING"


def test_external_sonar_alone_cannot_extend_or_exit():
    market, history = _market_rs(favorable=True)
    state = _eval(
        candles=_healthy_candles(flow="NEUTRAL"),
        sonar=_sonar(state="NORMAL", reaccel=False),
        market=market,
        history=history,
        external=_external(supportive=True),
    )
    assert state["features"]["external_amplifier"]["supportive"] is True
    assert state["state"] in {"HOLD_HEALTHY", "HOLD_STALLED"}
    assert state["state"] not in {
        "SECOND_IGNITION_READY",
        "SECOND_IGNITION_ACTIVE",
        "EXIT_WARNING",
        "INVALID",
    }


def test_major_mover_plus_only_5m_weakness_does_not_hard_exit():
    state = _eval(
        candles=_healthy_candles(flow="WEAK"),
        sonar=_sonar(state="ARMED", major=True),
    )
    assert state["features"]["major_mover_candidate"] is True
    assert state["state"] not in {"EXIT_WARNING", "INVALID"}


def test_continuation_active_does_not_require_external_amplifier():
    market, history = _market_rs(favorable=False, deteriorating=False)
    market["data"]["relative_strength"]["state_15m"] = "NEUTRAL"
    market["data"]["relative_strength"]["state_1h"] = "NEUTRAL"
    state = _eval(
        candles=_healthy_candles(flow="STRONG"),
        sonar=_sonar(state="BUILDING", reaccel=False),
        market=market,
        history=history,
        external=_external(supportive=False),
    )
    assert state["state"] == "CONTINUATION_ACTIVE"


def test_stalled_position_detected_without_thesis_break():
    truth = _truth(
        current=100.3,
        current_return=0.3,
        mfe=1.0,
        giveback=0.7,
        age_minutes=180.0,
    )
    state = _eval(
        truth=truth,
        candles=_healthy_candles(flow="NEUTRAL"),
        sonar=_sonar(state="NORMAL"),
    )
    assert state["state"] == "HOLD_STALLED"


def test_watch_only_state_engine_is_not_applicable():
    state = _eval(
        truth=_truth(position_type="WATCH_ONLY"),
    )
    assert state["engine_status"] == "NOT_APPLICABLE_WATCH_ONLY"
    assert state["state"] is None


def test_all_state_results_remain_shadow_and_non_mutating():
    state = _eval(
        candles=_healthy_candles(flow="STRONG"),
        sonar=_sonar(state="ARMED", reaccel=True),
    )
    assert state["shadow_only"] is True
    assert state["automatic_promotion"] is False
    assert state["recommendation"] is None
    assert state["user_visible_action"] is None
    assert state["decision_authority"] == "NONE_CANONICAL"
    assert state["execution_effect"] == "NONE"
    for key in (
        "ready_mutation",
        "paper_mutation",
        "canonical_telegram_signal_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert state[key] is False
