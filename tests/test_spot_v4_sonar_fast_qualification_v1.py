from datetime import datetime, timezone
from unittest.mock import patch

import pandas as pd

from screener_v33.spot_v4.sonar_fast_qualification_v1 import (
    MAX_SYMBOLS_PER_CYCLE,
    qualify_candidate,
    select_candidates,
)


NOW = datetime(2026, 9, 26, 11, 20, tzinfo=timezone.utc)


def frame(
    timeframe: str,
    count: int,
    *,
    start: float,
    step: float,
    volume: float = 100.0,
    last_volume_mult: float = 2.0,
    taker_ratio: float = 0.60,
) -> pd.DataFrame:
    freq = {
        "4h": "4h",
        "1h": "1h",
        "15m": "15min",
        "5m": "5min",
    }[timeframe]
    times = pd.date_range(end=pd.Timestamp(NOW), periods=count, freq=freq, tz="UTC")
    closes = [start + step * i for i in range(count)]
    opens = [value - step * 0.25 for value in closes]
    highs = [max(o, c) + abs(step) * 0.5 + 0.01 for o, c in zip(opens, closes)]
    lows = [min(o, c) - abs(step) * 0.5 - 0.01 for o, c in zip(opens, closes)]
    quote = [volume for _ in range(count)]
    quote[-1] = volume * last_volume_mult
    return pd.DataFrame(
        {
            "open_time": times,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": quote,
            "quote_volume": quote,
            "taker_buy_quote": [value * taker_ratio for value in quote],
        }
    )


def trending_frames():
    return {
        "4h": frame("4h", 80, start=80.0, step=0.15),
        "1h": frame("1h", 100, start=90.0, step=0.10),
        "15m": frame("15m", 120, start=96.0, step=0.05),
        "5m": frame("5m", 150, start=98.0, step=0.025),
    }


def flat_btc_frames():
    return {
        "1h": frame("1h", 80, start=100.0, step=0.0, last_volume_mult=1.0, taker_ratio=0.5),
        "15m": frame("15m", 100, start=100.0, step=0.0, last_volume_mult=1.0, taker_ratio=0.5),
        "5m": frame("5m", 120, start=100.0, step=0.0, last_volume_mult=1.0, taker_ratio=0.5),
    }


def sr_open_room():
    return {
        "available": True,
        "inside_active_resistance": False,
        "nearest_resistance_room_pct": 8.0,
        "nearest_support": {"bottom": 99.0},
        "nearest_resistance": {"bottom": 110.0, "top": 111.0},
        "structural_invalid": 98.5,
    }


def test_breakout_confirmation_requires_structure_rs_flow_and_execution():
    with patch(
        "screener_v33.spot_v4.sonar_fast_qualification_v1.extract_support_resistance",
        return_value=sr_open_room(),
    ):
        result = qualify_candidate(
            symbol="AAAUSDT",
            frames=trending_frames(),
            btc_frames=flat_btc_frames(),
            sonar_row={
                "sonar_state": "IGNITION",
                "activity_state": "ACTIVE",
                "attention_score": 75,
                "source_class": "MICRO_ONLY",
                "features": {"change_24h_pct": 8.0},
            },
            micro_row={"micro_state": "EARLY_ARMED"},
            threshold_observation={
                "ema50_d1_distance_pct": 8.0,
                "change_24h_pct": 8.0,
            },
            observed_at=NOW,
        )
    assert result["qualification_status"] == "BREAKOUT_CONFIRMATION"
    assert result["setup_1h"]["pass"] is True
    assert result["structure_15m"]["pass"] is True
    assert result["execution_5m"]["pass"] is True
    assert result["relative_strength"]["verdict"] == "STRONG"
    assert result["relative_strength"]["rs_slope_1h_pp"] is not None
    assert result["relative_strength"]["rs_slope_15m_pp"] is not None
    assert result["flow"]["pass"] is True
    assert result["decision_authority"] == "NONE"
    assert result["ready_mutation"] is False


def test_mature_active_resistance_waits_for_reclaim_not_ready():
    blocked = dict(sr_open_room())
    blocked["inside_active_resistance"] = True
    blocked["nearest_resistance_room_pct"] = 0.0
    blocked["nearest_resistance"] = {
        "bottom": 101.0,
        "top": 103.0,
        "duration_bars": 5,
        "touch_episodes": 2,
        "accepted_retest": True,
        "last_touch_at": "2026-09-26T10:45:00Z",
        "timeframe": "15m",
        "method": "PIVOT",
        "strength_score": 55.0,
    }
    with patch(
        "screener_v33.spot_v4.sonar_fast_qualification_v1.extract_support_resistance",
        return_value=blocked,
    ):
        result = qualify_candidate(
            symbol="AAAUSDT",
            frames=trending_frames(),
            btc_frames=flat_btc_frames(),
            sonar_row={"sonar_state": "IGNITION", "activity_state": "ACTIVE", "attention_score": 75},
            micro_row={"micro_state": "EARLY_ARMED"},
            observed_at=NOW,
        )
    assert result["qualification_status"] == "WAIT_RECLAIM"
    assert "MATURE_ACTIVE_RESISTANCE_HARD_BLOCK" in result["reason_codes"]
    assert result["target_feasibility"]["status"] == "BLOCKED_MATURE_ACTIVE_RESISTANCE"
    assert result["support_resistance"]["fast_resistance_authority"]["hard_block"] is True



def test_fresh_zero_touch_resistance_allows_confirmed_breakout():
    fresh = dict(sr_open_room())
    fresh["inside_active_resistance"] = True
    fresh["nearest_resistance_room_pct"] = 0.0
    fresh["nearest_resistance"] = {
        "bottom": 101.0,
        "top": 103.0,
        "duration_bars": 0,
        "touch_episodes": 0,
        "accepted_retest": False,
        "last_touch_at": None,
        "timeframe": "15m",
        "method": "PIVOT",
        "strength_score": 14.0,
    }
    with patch(
        "screener_v33.spot_v4.sonar_fast_qualification_v1.extract_support_resistance",
        return_value=fresh,
    ):
        result = qualify_candidate(
            symbol="MARSCOINUSDT",
            frames=trending_frames(),
            btc_frames=flat_btc_frames(),
            sonar_row={
                "sonar_state": "BUILDING",
                "activity_state": "SECOND_LEG",
                "attention_score": 80,
                "source_class": "MICRO_ONLY",
                "features": {"change_24h_pct": 8.0},
            },
            micro_row={"micro_state": "EARLY_ARMED"},
            observed_at=NOW,
        )
    assert result["qualification_status"] == "SECOND_LEG_ARMED"
    authority = result["support_resistance"]["fast_resistance_authority"]
    assert authority["state"] == "BREAKOUT_ACCEPTED"
    assert authority["fresh_breakout_zone"] is True
    assert result["support_resistance"]["fast_resistance_gate_pass"] is True
    assert "FRESH_RESISTANCE_BREAKOUT_ACCEPTED" in result["reason_codes"]
    assert result["target_feasibility"]["status"] == "BREAKOUT_ACCEPTED_FRESH_RESISTANCE"

def test_ema13_hold_is_anti_chase_override():
    frames = trending_frames()
    with patch(
        "screener_v33.spot_v4.sonar_fast_qualification_v1.extract_support_resistance",
        return_value=sr_open_room(),
    ):
        result = qualify_candidate(
            symbol="AAAUSDT",
            frames=frames,
            btc_frames=flat_btc_frames(),
            sonar_row={"sonar_state": "ARMED", "activity_state": "ACTIVE", "attention_score": 60},
            micro_row={"micro_state": "EARLY_ARMED"},
            threshold_observation={
                "ema50_d1_distance_pct": 18.0,
                "change_24h_pct": 18.0,
            },
            observed_at=NOW,
        )
    assert result["extension"]["anti_chase_override_15m_acceptance"] is True
    assert result["qualification_status"] != "CHASE"
    assert "EMA50_D1_EXTENSION_CONTEXT" in result["reason_codes"]
    assert "CHANGE24_EXTENSION_CONTEXT" in result["reason_codes"]


def test_selection_is_bounded_and_includes_micro_only_hot_candidates():
    sonar_rows = []
    micro_rows = []
    for i in range(12):
        symbol = f"C{i:02d}USDT"
        sonar_rows.append(
            {
                "symbol": symbol,
                "sonar_state": "BUILDING",
                "attention_score": 30 + i,
                "active_pulse_15m": 1 if i >= 10 else 0,
                "active_pulse_60m": 1,
                "pulse_qualified": True,
            }
        )
    micro_rows.append(
        {
            "symbol": "MICROXUSDT",
            "micro_state": "EARLY_ARMED",
            "rank_delta_1m": 50,
        }
    )
    selected = select_candidates(
        {"rows": sonar_rows},
        {"rows": micro_rows},
        max_symbols=MAX_SYMBOLS_PER_CYCLE,
    )
    assert len(selected) == MAX_SYMBOLS_PER_CYCLE
    symbols = {row["symbol"] for row in selected}
    assert "MICROXUSDT" in symbols
    assert "BTCUSDT" not in symbols



def test_fast_strength_ingress_gets_hot_slot_without_bypassing_bounded_selection():
    sonar_rows = [
        {
            "symbol": f"C{i:02d}USDT",
            "sonar_state": "ARMED",
            "attention_score": 90 - i,
            "active_pulse_15m": 1,
            "active_pulse_60m": 1,
            "pulse_qualified": True,
        }
        for i in range(10)
    ]
    sonar_rows.append(
        {
            "symbol": "MARSCOINUSDT",
            "sonar_state": "BUILDING",
            "attention_score": 20,
            "active_pulse_15m": 0,
            "active_pulse_60m": 0,
            "pulse_qualified": True,
        }
    )
    fast_strength = {
        "rows": [
            {
                "symbol": "MARSCOINUSDT",
                "active": True,
                "reason_codes": [
                    "MICRO_EARLY_ARMED",
                    "MARKET_MOVER_TOP10_STRENGTH",
                ],
                "current_strength": {
                    "gainer_rank_1h": 1,
                    "gainer_rank_4h": 1,
                },
            }
        ]
    }
    selected = select_candidates(
        {"rows": sonar_rows},
        {"rows": []},
        fast_strength_payload=fast_strength,
        max_symbols=MAX_SYMBOLS_PER_CYCLE,
    )
    symbols = [row["symbol"] for row in selected]
    assert len(symbols) == MAX_SYMBOLS_PER_CYCLE
    assert "MARSCOINUSDT" in symbols[:4]

def test_major_mover_precursor_is_priority_context_not_qualification_blocker():
    kwargs = dict(
        symbol="AAAUSDT",
        frames=trending_frames(),
        btc_frames=flat_btc_frames(),
        sonar_row={
            "sonar_state": "IGNITION",
            "activity_state": "ACTIVE",
            "attention_score": 75,
            "source_class": "MICRO_ONLY",
            "features": {"change_24h_pct": 8.0},
        },
        micro_row={"micro_state": "EARLY_ARMED"},
        threshold_observation={
            "ema50_d1_distance_pct": 8.0,
            "change_24h_pct": 8.0,
        },
        observed_at=NOW,
    )
    with patch(
        "screener_v33.spot_v4.sonar_fast_qualification_v1.extract_support_resistance",
        return_value=sr_open_room(),
    ):
        baseline = qualify_candidate(**kwargs)
        enriched = qualify_candidate(
            **kwargs,
            major_mover_row={
                "model": "SPOT_V4_MAJOR_MOVER_PRECURSOR_V1",
                "state": "HYPER_ARMED",
                "non_blocking_contract": {
                    "major_mover_required_for_normal_ready": False,
                    "normal_10_20_30pct_path_preserved": True,
                },
            },
        )
    assert enriched["qualification_status"] == baseline["qualification_status"]
    assert enriched["major_mover_precursor"]["state"] == "HYPER_ARMED"
    assert enriched["major_mover_non_blocking"] is True
    assert enriched["changes_admission"] is False
    assert enriched["ready_mutation"] is False


def test_second_leg_deep_pullback_from_old_high_is_not_terminal_invalid_by_itself():
    frames = trending_frames()
    frames["1h"].loc[frames["1h"].index[-3], "high"] = 120.0
    with patch(
        "screener_v33.spot_v4.sonar_fast_qualification_v1.extract_support_resistance",
        return_value=sr_open_room(),
    ):
        result = qualify_candidate(
            symbol="REACCELUSDT",
            frames=frames,
            btc_frames=flat_btc_frames(),
            sonar_row={
                "sonar_state": "ARMED",
                "activity_state": "SECOND_LEG",
                "motion_lane": "SECOND_LEG",
                "attention_score": 70,
                "features": {"change_24h_pct": 8.0},
            },
            micro_row={"micro_state": "EARLY_ARMED"},
            observed_at=NOW,
        )
    assert result["decision_snapshot"]["drawdown_from_high_pct"] <= -8.0
    assert result["decision_snapshot"]["recovery_lane"] is True
    assert "DEEP_PULLBACK_FROM_PRIOR_EXPANSION" in result["reason_codes"]
    assert result["qualification_status"] != "INVALID"


def test_fresh_deep_pullback_remains_strict_invalid():
    frames = trending_frames()
    frames["1h"].loc[frames["1h"].index[-3], "high"] = 120.0
    with patch(
        "screener_v33.spot_v4.sonar_fast_qualification_v1.extract_support_resistance",
        return_value=sr_open_room(),
    ):
        result = qualify_candidate(
            symbol="FRESHUSDT",
            frames=frames,
            btc_frames=flat_btc_frames(),
            sonar_row={
                "sonar_state": "ARMED",
                "activity_state": "ACTIVE",
                "motion_lane": "FRESH",
                "attention_score": 70,
                "features": {"change_24h_pct": 8.0},
            },
            micro_row={"micro_state": "EARLY_ARMED"},
            observed_at=NOW,
        )
    assert result["decision_snapshot"]["drawdown_from_high_pct"] <= -8.0
    assert result["decision_snapshot"]["recovery_lane"] is False
    assert result["qualification_status"] == "INVALID"
    assert "FRESH_DEEP_PULLBACK_INVALID" in result["reason_codes"]


def test_fast_strength_episode_identity_is_preserved_even_on_data_invalid():
    out = qualify_candidate(
        symbol="EPISODEUSDT",
        frames={},
        btc_frames={},
        fast_strength_row={
            "active": True,
            "episode_id": "FSI-TEST-1",
            "episode_seq": 7,
            "episode_started_at": NOW.isoformat(),
            "observed_at": NOW.isoformat(),
            "reason_codes": ["MICRO_SONAR_CONFIRMED"],
            "current_strength": {"ingress_path": "MICRO_SONAR_CONFIRMED"},
        },
        observed_at=NOW,
    )
    assert out["qualification_status"] == "INVALID"
    assert out["fast_strength_context"]["episode_id"] == "FSI-TEST-1"
    assert out["fast_strength_context"]["episode_seq"] == 7
    assert out["fast_strength_context"]["ingress_path"] == "MICRO_SONAR_CONFIRMED"
