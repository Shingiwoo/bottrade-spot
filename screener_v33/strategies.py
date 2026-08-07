from __future__ import annotations

from typing import Any

from .config import CONFIG

def check_pullback(features: dict[str, Any]) -> dict[str, Any]:
    blockers: list[str] = []
    if not CONFIG["RSI_1D_MIN"] <= features["rsi_1d"] <= CONFIG["RSI_1D_MAX"]:
        blockers.append("RSI_1D_OUTSIDE_40_75")
    if not CONFIG["RSI_4H_PULLBACK_MIN"] <= features["rsi_4h"] <= CONFIG["RSI_4H_PULLBACK_MAX"]:
        blockers.append("RSI_4H_OUTSIDE_35_70")
    if features["stoch_1h"] >= CONFIG["STOCH_1H_PULLBACK_MAX"]:
        blockers.append("STOCH_1H_NOT_OVERSOLD")
    trigger = features["pullback_trigger"]
    previous_k = trigger.get("previous_k")
    if previous_k is None:
        if features["stoch_15m"] >= CONFIG["STOCH_15M_PULLBACK_MAX"]:
            blockers.append("STOCH_15M_NOT_OVERSOLD")
    elif previous_k >= CONFIG["STOCH_15M_PULLBACK_MAX"] and features["stoch_15m"] >= CONFIG["STOCH_15M_PULLBACK_MAX"]:
        blockers.append("STOCH_15M_NOT_FROM_OVERSOLD")
    if features["hhll_4h"]["structure"] in {"DOWNTREND", "DISTRIBUTION"}:
        blockers.append("HTF_STRUCTURE_BEARISH")
    if features["quote_volume"] < CONFIG["VOL_PULLBACK_MIN"]:
        blockers.append("VOLUME_BELOW_PULLBACK_MIN")
    if features["ema_4h"]["alignment"] not in {"FULL_BULL", "BULL_PARTIAL"}:
        blockers.append("EMA_4H_NOT_BULLISH")
    if blockers:
        return {"eligible": False, "score": 0.0, "status": "REJECT", "blockers": blockers}

    score = 0.0
    reasons: list[str] = []
    components: dict[str, float] = {}
    components["rsi_1d"] = max(0.0, 10.0 - abs(57.5 - features["rsi_1d"]) * 0.4)
    components["stoch_1h"] = max(0.0, (30.0 - features["stoch_1h"]) / 30.0 * 15.0)
    components["stoch_15m"] = max(0.0, (25.0 - features["stoch_15m"]) / 25.0 * 15.0)
    components["ema"] = 20.0 if features["ema_4h"]["alignment"] == "FULL_BULL" else 10.0
    components["structure"] = features["hhll_4h"]["score_bonus"] * 5.0
    vwap_signal = features["vwap"]["vwap_signal"]
    components["vwap"] = 10.0 if vwap_signal == "PULLBACK_TO_VWAP" else (
        5.0 if vwap_signal == "ABOVE" else (-5.0 if vwap_signal == "EXTENDED" else 0.0)
    )
    cvd_signal = features["cvd"]["cvd_signal"]
    components["cvd"] = 10.0 if cvd_signal == "STRONG_BUY_PRESSURE" else (
        5.0 if cvd_signal == "BUY_PRESSURE" else (-8.0 if cvd_signal == "BEARISH_DIVERGENCE" else (
            -5.0 if cvd_signal == "SELL_PRESSURE" else 0.0
        ))
    )
    obv = features["obv"]
    components["obv"] = 12.0 if obv["accumulation"] else (
        5.0 if obv["obv_trend"] == "BULLISH" else (-8.0 if obv["divergence"] == "BEARISH" else 0.0)
    )
    score = sum(components.values())
    flow_contradictions = []
    if cvd_signal in {"BEARISH_DIVERGENCE", "SELL_PRESSURE"}:
        flow_contradictions.append(cvd_signal)
    if obv["obv_signal"] in {"DISTRIBUTION_PROXY", "SELL_PRESSURE"}:
        flow_contradictions.append(obv["obv_signal"])
    if (
        CONFIG.get("PULLBACK_CHOPPY_DECREASING_VOLUME_RISK", True)
        and features["hhll_4h"]["structure"] == "CHOPPY"
        and features.get("volume_4h", {}).get("vol_trend") == "DECREASING"
    ):
        flow_contradictions.append(
            "CHOPPY_HTF_WITH_DECREASING_VOLUME"
        )

    structure_ready = features["hhll_4h"]["structure"] in {
        "UPTREND", "UPTREND_WEAK", "ACCUMULATION"
    }
    if flow_contradictions:
        status = "WAIT_TRIGGER_RISK"
    elif trigger.get("confirmed") and structure_ready:
        status = "READY_CANDIDATE"
    elif trigger.get("confirmed"):
        status = "WAIT_TRIGGER_RISK"
    else:
        status = "WAIT_TRIGGER"
    reasons.extend([
        f"RSI1D={features['rsi_1d']:.1f}", f"RSI4H={features['rsi_4h']:.1f}",
        f"EMA4H={features['ema_4h']['alignment']}", f"HHLL4H={features['hhll_4h']['structure']}",
        f"TRIGGER={status}", f"VWAP={vwap_signal}", f"CVD={cvd_signal}",
        f"OBV={obv['obv_signal']}",
    ])
    return {
        "eligible": True, "score": round(score, 3), "status": status,
        "blockers": [], "reasons": reasons, "score_components": components,
        "risk_flags": flow_contradictions,
    }


def check_breakout(features: dict[str, Any]) -> dict[str, Any]:
    blockers: list[str] = []
    if not CONFIG["RSI_1D_MIN"] <= features["rsi_1d"] <= CONFIG["RSI_1D_MAX"]:
        blockers.append("RSI_1D_OUTSIDE_40_75")
    if not CONFIG["RSI_4H_BREAKOUT_MIN"] <= features["rsi_4h"] <= CONFIG["RSI_4H_BREAKOUT_MAX"]:
        blockers.append("RSI_4H_OUTSIDE_55_82")
    if not features["ema_4h"]["stack_bullish"]:
        blockers.append("EMA_4H_NOT_FULL_BULL")
    if not features["volume_4h"]["vol_confirmed"]:
        blockers.append("VOLUME_NOT_SUSTAINED")
    if features["volume_4h"]["vol_ratio"] < CONFIG["VOL_SPIKE_BREAKOUT"]:
        blockers.append("VOLUME_RATIO_BELOW_1_8")
    if features["change_24h"] < 5.0:
        blockers.append("CHANGE_24H_BELOW_5")
    if features["quote_volume"] < CONFIG["VOL_BREAKOUT_MIN"]:
        blockers.append("VOLUME_BELOW_BREAKOUT_MIN")
    if features["hhll_4h"]["structure"] in {"DOWNTREND", "DISTRIBUTION"}:
        blockers.append("HTF_STRUCTURE_BEARISH")
    if not (features["breakout"]["confirmed"] or features["breakout"]["accepted"]):
        blockers.append("NO_CLOSED_CANDLE_BREAKOUT")
    if features["cvd"]["cvd_signal"] == "BEARISH_DIVERGENCE":
        blockers.append("CVD_BEARISH_DIVERGENCE")
    if blockers:
        return {"eligible": False, "score": 0.0, "status": "REJECT", "blockers": blockers}

    components: dict[str, float] = {
        "rsi": 15.0,
        "volume_ratio": min(20.0, features["volume_4h"]["vol_ratio"] * 8.0),
        "volume_persistence": min(10.0, features["volume_4h"]["consecutive_spikes"] * 5.0),
        "ema": 20.0,
        "structure": features["hhll_4h"]["score_bonus"] * 5.0,
    }
    bbw_signal = features["bbw"]["bbw_signal"]
    components["bbw"] = 12.0 if bbw_signal == "SQUEEZE_EXPANDING" else (
        8.0 if bbw_signal in {"EXPANDING", "SQUEEZE"} else (-5.0 if bbw_signal == "WIDE" else 0.0)
    )
    cvd_signal = features["cvd"]["cvd_signal"]
    components["cvd"] = 10.0 if cvd_signal == "STRONG_BUY_PRESSURE" else (
        5.0 if cvd_signal == "BUY_PRESSURE" else (-5.0 if cvd_signal == "SELL_PRESSURE" else 0.0)
    )
    return {
        "eligible": True,
        "score": round(sum(components.values()), 3),
        "status": "READY_CANDIDATE",
        "blockers": [],
        "reasons": [
            f"BREAKOUT={features['breakout']}", f"BBW={bbw_signal}", f"CVD={cvd_signal}",
            f"VOL={features['volume_4h']['vol_ratio']}x",
        ],
        "score_components": components,
    }


def check_vol_anomaly(features: dict[str, Any]) -> dict[str, Any]:
    blockers: list[str] = []
    if features["rsi_1d"] < 45:
        blockers.append("RSI_1D_BELOW_45")
    if features["rsi_4h"] > CONFIG["RSI_4H_VOLANOM_MAX"]:
        blockers.append("RSI_4H_EXHAUSTED")
    change_24h = float(features.get("change_24h", 0.0) or 0.0)
    ema_alignment = features.get("ema_4h", {}).get("alignment", "UNKNOWN")
    if change_24h < CONFIG["PUMP_CHG24_MIN"]:
        blockers.append("SEVERE_24H_DUMP")
    if ema_alignment == "FULL_BEAR":
        blockers.append("EMA_4H_FULL_BEAR")
    if features["volume_4h"]["vol_ratio"] < CONFIG["VOL_SPIKE_ANOMALY"]:
        blockers.append("VOLUME_RATIO_BELOW_2_5")
    if features["quote_volume"] < CONFIG["VOL_ANOMALY_MIN"]:
        blockers.append("VOLUME_BELOW_ANOMALY_MIN")
    if features["hhll_4h"]["structure"] in {"DOWNTREND", "DISTRIBUTION"}:
        blockers.append("HTF_STRUCTURE_BEARISH")
    if features["cvd"]["cvd_signal"] in {"BEARISH_DIVERGENCE", "SELL_PRESSURE"}:
        blockers.append("CVD_DISTRIBUTION")
    if features["obv"]["obv_signal"] in {"DISTRIBUTION_PROXY", "SELL_PRESSURE"}:
        blockers.append("OBV_DISTRIBUTION")
    if blockers:
        return {"eligible": False, "score": 0.0, "status": "REJECT", "blockers": blockers}
    components: dict[str, float] = {
        "volume_ratio": min(30.0, features["volume_4h"]["vol_ratio"] * 8.0),
        "rsi": 10.0,
        "volume_persistence": 10.0 if features["volume_4h"]["vol_confirmed"] else 0.0,
    }
    cvd_signal = features["cvd"]["cvd_signal"]
    components["cvd"] = 12.0 if cvd_signal == "STRONG_BUY_PRESSURE" else (
        6.0 if cvd_signal == "BUY_PRESSURE" else (-5.0 if cvd_signal == "SELL_PRESSURE" else 0.0)
    )
    obv = features["obv"]
    components["obv"] = 15.0 if obv["accumulation"] else (5.0 if obv["obv_trend"] == "BULLISH" else 0.0)
    return {
        "eligible": True, "score": round(sum(components.values()), 3),
        "status": "WATCH_SETUP", "blockers": [],
        "reasons": [f"VOL={features['volume_4h']['vol_ratio']}x", f"CVD={cvd_signal}", f"OBV={obv['obv_signal']}"],
        "score_components": components,
    }

def check_initial_impulse(
    features: dict[str, Any],
) -> dict[str, Any]:
    initial = features["initial_impulse_15m"]
    if not initial.get("detected", False):
        return {
            "eligible": False,
            "score": 0.0,
            "status": "REJECT",
            "blockers": initial.get(
                "blockers",
                ["INITIAL_IMPULSE_NOT_DETECTED"],
            ),
        }

    score_components = {
        "impulse": min(
            30.0,
            float(initial["impulse_pct"]) * 3.0,
        ),
        "volume_acceleration": min(
            25.0,
            float(initial["volume_acceleration"]) * 8.0,
        ),
        "ema13_rising": (
            15.0 if initial["ema13_rising"] else 0.0
        ),
        "htf": (
            15.0
            if features["ema_4h"]["alignment"]
            in {"FULL_BULL", "BULL_PARTIAL"}
            else 5.0
        ),
    }
    return {
        "eligible": True,
        "score": round(sum(score_components.values()), 3),
        "status": initial["status"],
        "blockers": [],
        "reasons": [
            f"IMPULSE={initial['impulse_pct']:.2f}%",
            (
                "VOLUME_ACCEL="
                f"{initial['volume_acceleration']:.2f}x"
            ),
            (
                "EXTENSION="
                f"{initial['extension_from_ema13_pct']:.2f}%"
            ),
            f"PHASE={initial['phase']['phase']}",
        ],
        "score_components": score_components,
        "risk_flags": [],
    }


def check_continuation_reclaim(
    features: dict[str, Any],
) -> dict[str, Any]:
    continuation = features["continuation_reclaim"]
    if not continuation.get("detected", False):
        return {
            "eligible": False,
            "score": 0.0,
            "status": "REJECT",
            "blockers": continuation.get(
                "blockers",
                ["CONTINUATION_NOT_DETECTED"],
            ),
        }

    quality_flags: list[str] = []
    obv_signal = str(features["obv"].get("obv_signal", ""))
    volume_trend = str(
        features["volume_4h"].get("vol_trend", "")
    )
    ema_1h_alignment = str(
        features["ema_1h"].get("alignment", "")
    )
    ema_4h_alignment = str(
        features["ema_4h"].get("alignment", "")
    )
    structure_4h = str(
        features["hhll_4h"].get("structure", "")
    )

    if obv_signal == "SELL_PRESSURE":
        quality_flags.append("OBV_SELL_PRESSURE")
    if (
        volume_trend == "DECREASING"
        and ema_1h_alignment in {"MIXED", "FULL_BEAR"}
    ):
        quality_flags.append(
            "DECREASING_VOLUME_WITH_WEAK_1H_EMA"
        )
    if ema_4h_alignment == "FULL_BEAR":
        quality_flags.append("HTF_EMA_FULL_BEAR")
    if (
        structure_4h == "DOWNTREND"
        and ema_4h_alignment
        not in {"FULL_BULL", "BULL_PARTIAL"}
    ):
        quality_flags.append("HTF_BEARISH_CONFLICT")

    score = 0.0
    score += min(
        24.0,
        continuation["ema13_hold_count"] * 4.0,
    )
    score += 15.0 if continuation["ema13_rising"] else 0.0
    score += 15.0 if continuation["higher_low"] else 0.0
    score += (
        12.0
        if continuation["sell_volume_contracting"]
        else 0.0
    )
    score += min(
        20.0,
        continuation["room_to_recent_high_pct"] * 2.0,
    )
    score += 10.0 if continuation["reclaimed"] else 0.0

    return {
        "eligible": True,
        "score": round(score, 3),
        "status": (
            "WAIT_TRIGGER_RISK"
            if quality_flags
            else continuation["status"]
        ),
        "blockers": [],
        "reasons": [
            (
                "EMA13_HOLD="
                f"{continuation['ema13_hold_count']}/"
                f"{continuation['ema13_hold_required']}"
            ),
            f"EMA13_RISING={continuation['ema13_rising']}",
            f"HL={continuation['higher_low']}",
            (
                "SELL_VOL_RATIO="
                f"{continuation['sell_volume_ratio']:.3f}"
            ),
            (
                "ROOM="
                f"{continuation['room_to_recent_high_pct']:.2f}%"
            ),
            f"RECLAIM={continuation['reclaimed']}",
        ],
        "score_components": {
            "ema13_hold": min(
                24.0,
                continuation["ema13_hold_count"] * 4.0,
            ),
            "ema13_rising": (
                15.0 if continuation["ema13_rising"] else 0.0
            ),
            "higher_low": (
                15.0 if continuation["higher_low"] else 0.0
            ),
            "sell_volume_contracting": (
                12.0
                if continuation["sell_volume_contracting"]
                else 0.0
            ),
            "room": min(
                20.0,
                continuation[
                    "room_to_recent_high_pct"
                ] * 2.0,
            ),
            "reclaim": (
                10.0 if continuation["reclaimed"] else 0.0
            ),
        },
        "risk_flags": quality_flags,
    }
