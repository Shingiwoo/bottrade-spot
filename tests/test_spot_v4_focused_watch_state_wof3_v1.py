from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from spot_v4_web.focused_position_watch_state import (
    STATE_SET,
    FocusedPositionWatchStateError,
    evaluate_watch_state,
)

NOW = datetime(2026, 10, 6, 1, 0, 0, tzinfo=timezone.utc)


def _truth(**overrides):
    base = {
        "focused_position_id": "FP-WATCH-ONE",
        "position_type": "WATCH_ONLY",
        "symbol": "ONEUSDT",
        "actual_entry": None,
        "entry_at": None,
        "current_price": None,
        "current_return_pct": None,
        "mfe_pct": None,
        "mae_pct": None,
        "profit_giveback_pp": None,
        "unrealized_pnl_quote": None,
        "position_age": None,
    }
    base.update(overrides)
    return base


def _rows(interval: str, closes: list[float], *, volumes=None, lows=None):
    step = {"5m": 300, "15m": 900, "1h": 3600}[interval]
    start = NOW - timedelta(seconds=step * len(closes))
    volumes = volumes or [100.0] * len(closes)
    lows = lows or [close * 0.995 for close in closes]
    out = []
    for index, close in enumerate(closes):
        open_at = start + timedelta(seconds=step * index)
        close_at = open_at + timedelta(seconds=step - 1)
        out.append(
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
    return out


def _env(interval: str, rows, status="FRESH"):
    return {
        "source_id": f"BINANCE_SPOT_KLINE_CACHE_{interval.upper()}",
        "status": status,
        "data": {"interval": interval, "candles": rows},
    }


def _closes(count=30, start=100.0, step=0.20):
    return [start + index * step for index in range(count)]


def _candles(*, flow="NEUTRAL", failed_15m=False, broken_1h=False):
    one_h = _closes()
    if broken_1h:
        one_h[-2] = one_h[-3] * 0.82
        one_h[-1] = one_h[-2] * 0.99

    fifteen = _closes(step=0.10)
    if failed_15m:
        fifteen[-2] = fifteen[-3] * 0.965
        fifteen[-1] = fifteen[-2] * 0.995

    five = _closes(step=0.02)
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
        "15m": _env("15m", _rows("15m", fifteen)),
        "5m": _env("5m", _rows("5m", five, volumes=volumes)),
    }


def _market(*, favorable=True, deteriorating=False):
    if favorable:
        s15 = s1h = "OUTPERFORMING"
        current = 1.2
        prior = 1.0
    else:
        s15 = s1h = "UNDERPERFORMING"
        current = -1.0
        prior = -0.5 if deteriorating else -1.0
    market = {
        "status": "FRESH",
        "data": {
            "relative_strength": {
                "state_5m": s15,
                "state_15m": s15,
                "state_1h": s1h,
                "coin_vs_btc_15m_pp": current,
            }
        },
    }
    history = {
        "status": "FRESH",
        "data": [
            {
                "market_reference": {
                    "relative_strength": {"coin_vs_btc_15m_pp": prior}
                },
                "sonar": {
                    "sonar_state": "BUILDING",
                    "sonar_pulse_count": 1,
                },
            }
        ],
    }
    return market, history


def _sonar(state="NORMAL", reaccel=False):
    return {
        "status": "FRESH",
        "data": {
            "sonar_state": state,
            "sonar_pulse_count": 2,
            "new_pulse": reaccel,
            "new_trigger_keys": ["MICRO_RANK_ACCEL_1M"] if reaccel else [],
            "active_pulse_15m": 1 if state in {"BUILDING", "ARMED", "IGNITION"} else 0,
            "motion_lane": "NORMAL",
            "activity_state": "ACTIVE",
            "features": {"leader_memory": {}},
        },
    }


def _positioning(*, supportive=False, weakening=False):
    oi, taker = (4.0, 1.25) if supportive else (-4.0, 0.75) if weakening else (0.0, 1.0)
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


def _external(*, supportive=False):
    return {
        "status": "FRESH",
        "data": {
            "latest_event_type": "MICRO_ACCELERATION" if supportive else "NONE",
            "latest_direction": "UP" if supportive else "FLAT",
            "latest_dominant_side": "BUYS" if supportive else None,
        },
    }


def _eval(
    *,
    truth=None,
    data_quality="DATA_FRESH",
    candles=None,
    sonar=None,
    market=None,
    history=None,
    positioning=None,
    external=None,
):
    if market is None or history is None:
        default_market, default_history = _market()
        market = market or default_market
        history = history or default_history
    return evaluate_watch_state(
        position_truth=truth or _truth(),
        data_quality=data_quality,
        candles=candles or _candles(),
        sonar=sonar or _sonar(),
        market_reference=market,
        historical_fuel=history,
        positioning=positioning or _positioning(),
        external_intelligence=external or _external(),
        now=NOW,
    )


def test_watch_state_set_matches_wof1_freeze():
    assert STATE_SET == {
        "WATCHING",
        "SETUP_BUILDING",
        "IGNITION_READY",
        "IGNITION_ACTIVE",
        "SETUP_DEGRADED",
        "DATA_STALE",
    }


def test_data_stale_blocks_ignition():
    state = _eval(
        data_quality="DATA_STALE",
        candles=_candles(flow="STRONG"),
        sonar=_sonar(state="ARMED", reaccel=True),
    )
    assert state["state"] == "DATA_STALE"
    assert "NO_IGNITION_CLASSIFICATION_WHILE_STALE" in state["reason_codes"]


def test_ignition_active_requires_structure_flow_rs_and_sonar_reacceleration():
    state = _eval(
        candles=_candles(flow="STRONG"),
        sonar=_sonar(state="ARMED", reaccel=True),
        external=_external(supportive=True),
        positioning=_positioning(supportive=True),
    )
    assert state["state"] == "IGNITION_ACTIVE"
    assert state["confidence"] == "MEDIUM"
    assert "WATCH_ADVISORY_NOT_ENTRY_AUTHORITY" in state["reason_codes"]
    assert "EXTERNAL_AMPLIFIER_SUPPORTIVE" in state["reason_codes"]


def test_ignition_ready_when_confluence_exists_without_reacceleration():
    state = _eval(
        candles=_candles(flow="RECOVERING"),
        sonar=_sonar(state="BUILDING", reaccel=False),
    )
    assert state["state"] == "IGNITION_READY"
    assert "REACCELERATION_NOT_YET_CONFIRMED" in state["reason_codes"]


def test_setup_building_precedes_ignition_when_sonar_not_supportive():
    state = _eval(
        candles=_candles(flow="NEUTRAL"),
        sonar=_sonar(state="NORMAL"),
    )
    assert state["state"] == "SETUP_BUILDING"
    assert "WATCH_SETUP_BUILDING" in state["reason_codes"]


def test_broken_1h_is_setup_degraded_not_holder_invalid():
    state = _eval(
        candles=_candles(flow="WEAK", broken_1h=True),
        sonar=_sonar(state="NORMAL"),
    )
    assert state["state"] == "SETUP_DEGRADED"
    assert state["state"] != "INVALID"
    assert "NOT_CANONICAL_INVALIDATION" in state["reason_codes"]


def test_failed_reclaim_collapse_and_weak_rs_is_setup_degraded():
    market, history = _market(favorable=False, deteriorating=True)
    state = _eval(
        candles=_candles(flow="COLLAPSE", failed_15m=True),
        sonar=_sonar(state="NORMAL"),
        market=market,
        history=history,
    )
    assert state["state"] == "SETUP_DEGRADED"
    assert "15M_FAILED_RECLAIM" in state["reason_codes"]
    assert "RELATIVE_STRENGTH_WEAK" in state["reason_codes"]


def test_external_amplifier_alone_cannot_create_ignition():
    market, history = _market(favorable=False, deteriorating=False)
    state = _eval(
        candles=_candles(flow="NEUTRAL"),
        sonar=_sonar(state="NORMAL"),
        market=market,
        history=history,
        external=_external(supportive=True),
    )
    assert state["features"]["external_amplifier"]["supportive"] is True
    assert state["state"] not in {"IGNITION_READY", "IGNITION_ACTIVE"}


def test_missing_core_evidence_falls_back_to_watching():
    empty = {
        "1h": _env("1h", []),
        "15m": _env("15m", []),
        "5m": _env("5m", []),
    }
    market, history = _market()
    market["status"] = "UNAVAILABLE"
    sonar = _sonar()
    sonar["status"] = "UNAVAILABLE"
    state = _eval(candles=empty, market=market, history=history, sonar=sonar)
    assert state["state"] == "WATCHING"
    assert state["confidence"] == "LOW"
    assert "CORE_FEATURES_PARTIAL" in state["reason_codes"]


def test_watch_engine_rejects_holder_truth_leak():
    with pytest.raises(FocusedPositionWatchStateError, match="WATCH_ENGINE_HOLDER_TRUTH_NOT_ALLOWED"):
        _eval(truth=_truth(current_return_pct=3.0))


def test_every_watch_state_is_advisory_non_mutating():
    state = _eval(
        candles=_candles(flow="STRONG"),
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
