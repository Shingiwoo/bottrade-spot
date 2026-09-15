from __future__ import annotations

import math
from typing import Any, Optional

import numpy as np
import pandas as pd

from .config import CONFIG, LARGE_CAPS

def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """RSI Wilder/RMA; this is the only RSI implementation in the script."""
    values = pd.to_numeric(series, errors="coerce")
    delta = values.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    both_zero = (avg_gain == 0) & (avg_loss == 0)
    loss_zero_only = (avg_loss == 0) & (avg_gain > 0)
    rsi = rsi.where(~both_zero, 50.0)
    rsi = rsi.where(~loss_zero_only, 100.0)
    return rsi.clip(0, 100)


def calc_ema(series: pd.Series, period: int) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").ewm(
        span=period, min_periods=period, adjust=False
    ).mean()


def calc_stochrsi(
    series: pd.Series,
    rsi_period: int = 14,
    stoch_period: int = 14,
    k_period: int = 3,
    d_period: int = 3,
) -> tuple[pd.Series, pd.Series]:
    rsi = calc_rsi(series, rsi_period)
    minimum = rsi.rolling(stoch_period).min()
    maximum = rsi.rolling(stoch_period).max()
    raw_k = 100.0 * (rsi - minimum) / (maximum - minimum).replace(0, np.nan)
    k_line = raw_k.rolling(k_period).mean()
    d_line = k_line.rolling(d_period).mean()
    return k_line, d_line


def last_finite(series: pd.Series, default: Optional[float] = None) -> Optional[float]:
    if series.empty:
        return default
    value = series.iloc[-1]
    return float(value) if pd.notna(value) and math.isfinite(float(value)) else default


def calc_ema_stack(df: pd.DataFrame) -> dict[str, Any]:
    close = df["close"]
    e13 = calc_ema(close, CONFIG["EMA_FAST"])
    e21 = calc_ema(close, CONFIG["EMA_MID"])
    e50 = calc_ema(close, CONFIG["EMA_SLOW"])
    e200 = calc_ema(close, CONFIG["EMA_MACRO"])
    price = float(close.iloc[-1])
    v13 = last_finite(e13)
    v21 = last_finite(e21)
    v50 = last_finite(e50)
    v200 = last_finite(e200)
    if None in (v13, v21, v50):
        return {
            "available": False,
            "alignment": "UNAVAILABLE",
            "stack_bullish": False,
            "stack_bearish": False,
            "e13": v13,
            "e21": v21,
            "e50": v50,
            "e200": v200,
            "price_vs_e200": "UNAVAILABLE",
        }
    bullish = bool(price > v13 > v21 > v50)
    bearish = bool(price < v13 < v21 < v50)
    if bullish:
        alignment = "FULL_BULL"
    elif price > v13 > v21:
        alignment = "BULL_PARTIAL"
    elif bearish:
        alignment = "FULL_BEAR"
    elif price < v13 < v21:
        alignment = "BEAR_PARTIAL"
    else:
        alignment = "MIXED"
    return {
        "available": True,
        "alignment": alignment,
        "stack_bullish": bullish,
        "stack_bearish": bearish,
        "e13": round(v13, 10),
        "e21": round(v21, 10),
        "e50": round(v50, 10),
        "e200": round(v200, 10) if v200 is not None else None,
        "price_vs_e200": (
            "UNAVAILABLE" if v200 is None else ("ABOVE" if price > v200 else "BELOW")
        ),
    }


def calc_atr(df: pd.DataFrame, period: int = 14) -> Optional[float]:
    if len(df) < period + 1:
        return None
    high, low, close = df["high"], df["low"], df["close"]
    previous_close = close.shift(1)
    true_range = pd.concat(
        [(high - low), (high - previous_close).abs(), (low - previous_close).abs()], axis=1
    ).max(axis=1)
    atr = true_range.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    return last_finite(atr)


def find_swing_highs(high: pd.Series, lookback: int = 5) -> list[tuple[int, float]]:
    values = pd.to_numeric(high, errors="coerce").to_numpy()
    result: list[tuple[int, float]] = []
    for i in range(lookback, len(values) - lookback):
        current = values[i]
        if not math.isfinite(float(current)):
            continue
        if all(current > values[i - k] for k in range(1, lookback + 1)) and all(
            current > values[i + k] for k in range(1, lookback + 1)
        ):
            result.append((i, float(current)))
    return result


def find_swing_lows(low: pd.Series, lookback: int = 5) -> list[tuple[int, float]]:
    values = pd.to_numeric(low, errors="coerce").to_numpy()
    result: list[tuple[int, float]] = []
    for i in range(lookback, len(values) - lookback):
        current = values[i]
        if not math.isfinite(float(current)):
            continue
        if all(current < values[i - k] for k in range(1, lookback + 1)) and all(
            current < values[i + k] for k in range(1, lookback + 1)
        ):
            result.append((i, float(current)))
    return result


def detect_hhll(df: pd.DataFrame, lookback: int = 5, n: int = 3) -> dict[str, Any]:
    if len(df) < lookback * 2 + 5:
        return {
            "structure": "UNKNOWN", "hh": False, "hl": False, "lh": False,
            "ll": False, "score_bonus": 0, "swing_highs": [], "swing_lows": [],
            "description": "Data tidak cukup",
        }
    highs = find_swing_highs(df["high"], lookback)
    lows = find_swing_lows(df["low"], lookback)
    recent_highs = [price for _, price in highs[-n:]]
    recent_lows = [price for _, price in lows[-n:]]
    hh = len(recent_highs) >= 2 and all(
        recent_highs[i] > recent_highs[i - 1] for i in range(1, len(recent_highs))
    )
    lh = len(recent_highs) >= 2 and all(
        recent_highs[i] < recent_highs[i - 1] for i in range(1, len(recent_highs))
    )
    hl = len(recent_lows) >= 2 and all(
        recent_lows[i] > recent_lows[i - 1] for i in range(1, len(recent_lows))
    )
    ll = len(recent_lows) >= 2 and all(
        recent_lows[i] < recent_lows[i - 1] for i in range(1, len(recent_lows))
    )
    if hh and hl:
        structure, bonus, description = "UPTREND", 3, "HH+HL — uptrend"
    elif lh and ll:
        structure, bonus, description = "DOWNTREND", -5, "LH+LL — downtrend"
    elif hh:
        structure, bonus, description = "UPTREND_WEAK", 1, "HH tanpa HL"
    elif hl:
        structure, bonus, description = "ACCUMULATION", 2, "HL tanpa HH"
    elif lh:
        structure, bonus, description = "DISTRIBUTION", -3, "LH — distribusi"
    else:
        structure, bonus, description = "CHOPPY", 0, "Struktur tidak jelas"
    return {
        "structure": structure, "hh": hh, "hl": hl, "lh": lh, "ll": ll,
        "score_bonus": bonus,
        "swing_highs": [round(x, 10) for x in recent_highs],
        "swing_lows": [round(x, 10) for x in recent_lows],
        "description": description,
    }


def analyze_volume(df: pd.DataFrame, avg_period: int = 20) -> dict[str, Any]:
    if len(df) < avg_period + 3:
        return {
            "vol_now": 0.0, "vol_avg": 0.0, "vol_ratio": 0.0,
            "vol_spike": False, "consecutive_spikes": 0,
            "vol_confirmed": False, "vol_trend": "UNKNOWN",
        }
    volumes = df["volume"].to_numpy(dtype=float)
    current = float(volumes[-1])
    average = float(np.mean(volumes[-(avg_period + 1):-1]))
    ratio = current / average if average > 0 else 0.0
    consecutive = 0
    for i in range(len(volumes) - 1, max(len(volumes) - 6, -1), -1):
        local = volumes[max(0, i - avg_period):i]
        local_average = float(np.mean(local)) if len(local) else 0.0
        if local_average > 0 and volumes[i] / local_average >= CONFIG["VOL_SPIKE_MIN_MULT"]:
            consecutive += 1
        else:
            break
    recent = float(np.mean(volumes[-4:-1]))
    earlier = float(np.mean(volumes[-7:-4]))
    trend = "INCREASING" if recent > earlier * 1.1 else (
        "DECREASING" if recent < earlier * 0.9 else "FLAT"
    )
    return {
        "vol_now": round(current, 4),
        "vol_avg": round(average, 4),
        "vol_ratio": round(ratio, 3),
        "vol_spike": ratio >= CONFIG["VOL_SPIKE_MIN_MULT"],
        "consecutive_spikes": consecutive,
        "vol_confirmed": consecutive >= 2,
        "vol_trend": trend,
    }


def calc_vwap(df: pd.DataFrame, window: int = CONFIG["VWAP_WINDOW_1H"]) -> dict[str, Any]:
    """Rolling VWAP over a declared number of closed candles."""
    if len(df) < window:
        return {"vwap": None, "price_vs_vwap": None, "above_vwap": False,
                "near_vwap": False, "vwap_signal": "UNAVAILABLE", "window": window}
    sample = df.tail(window)
    typical = (sample["high"] + sample["low"] + sample["close"]) / 3.0
    denominator = float(sample["volume"].sum())
    if denominator <= 0:
        return {"vwap": None, "price_vs_vwap": None, "above_vwap": False,
                "near_vwap": False, "vwap_signal": "UNAVAILABLE", "window": window}
    vwap = float((typical * sample["volume"]).sum() / denominator)
    price = float(sample["close"].iloc[-1])
    distance = (price / vwap - 1.0) * 100.0
    near = abs(distance) <= 1.5
    if near and price >= vwap:
        signal = "PULLBACK_TO_VWAP"
    elif distance > 5.0:
        signal = "EXTENDED"
    elif price > vwap:
        signal = "ABOVE"
    else:
        signal = "BELOW"
    return {
        "vwap": round(vwap, 10), "price_vs_vwap": round(distance, 3),
        "above_vwap": price > vwap, "near_vwap": near,
        "vwap_signal": signal, "window": window,
    }


def calc_cvd(df: pd.DataFrame, window: int = CONFIG["CVD_WINDOW_4H"]) -> dict[str, Any]:
    """Kline taker CVD proxy based on quote volume, not trade-level CVD."""
    if len(df) < window or "taker_buy_quote" not in df.columns:
        return {"cvd_signal": "UNAVAILABLE", "cvd_trend": "UNKNOWN",
                "buy_ratio": None, "divergence": False, "proxy": True}
    sample = df.tail(window).copy()
    taker_buy = pd.to_numeric(sample["taker_buy_quote"], errors="coerce").fillna(0.0)
    total = pd.to_numeric(sample["quote_volume"], errors="coerce").fillna(0.0)
    delta = 2.0 * taker_buy - total
    cumulative = delta.cumsum()
    x = np.arange(len(cumulative), dtype=float)
    slope = float(np.polyfit(x, cumulative.to_numpy(dtype=float), 1)[0])
    total_quote = float(total.sum())
    buy_ratio = float(taker_buy.sum() / total_quote * 100.0) if total_quote > 0 else 50.0
    trend = "BULLISH" if slope > 0 else ("BEARISH" if slope < 0 else "NEUTRAL")
    first_price = float(sample["close"].iloc[0])
    last_price = float(sample["close"].iloc[-1])
    price_change = last_price - first_price
    divergence = (price_change > 0 and trend == "BEARISH") or (
        price_change < 0 and trend == "BULLISH"
    )
    buy_ratio_cmp = round(buy_ratio, 6)
    if buy_ratio_cmp >= 60 and trend == "BULLISH":
        signal = "STRONG_BUY_PRESSURE"
    elif buy_ratio_cmp >= 55 and not divergence:
        signal = "BUY_PRESSURE"
    elif divergence and price_change > 0:
        signal = "BEARISH_DIVERGENCE"
    elif buy_ratio_cmp < 40:
        signal = "SELL_PRESSURE"
    else:
        signal = "NEUTRAL"
    return {
        "cvd_now": round(float(cumulative.iloc[-1]), 2),
        "cvd_slope": round(slope, 2),
        "cvd_trend": trend,
        "delta_last": round(float(delta.iloc[-1]), 2),
        "buy_ratio": round(buy_ratio, 2),
        "divergence": divergence,
        "cvd_signal": signal,
        "proxy": True,
        "window": window,
    }


def calc_bbw(
    df: pd.DataFrame,
    period: int = CONFIG["BBW_PERIOD"],
    std_mult: float = 2.0,
) -> dict[str, Any]:
    if len(df) < period + 5:
        return {"bbw": None, "bbw_percentile": None, "squeeze": False,
                "expanding": False, "bbw_signal": "UNAVAILABLE"}
    close = df["close"]
    middle = close.rolling(period).mean()
    std = close.rolling(period).std(ddof=0)
    bbw = ((2.0 * std_mult * std) / middle.replace(0, np.nan) * 100.0).dropna()
    if len(bbw) < 3:
        return {"bbw": None, "bbw_percentile": None, "squeeze": False,
                "expanding": False, "bbw_signal": "UNAVAILABLE"}
    history = bbw.tail(CONFIG["BBW_HISTORY"])
    current = float(history.iloc[-1])
    previous = float(history.iloc[-3])
    percentile = float((history < current).mean() * 100.0)
    previous_history = history.iloc[:-2]
    previous_percentile = float((previous_history < previous).mean() * 100.0) if len(previous_history) else 50.0
    squeeze = percentile <= CONFIG["BBW_SQUEEZE_PERCENTILE"]
    expanding = current >= previous * CONFIG["BBW_EXPANSION_MULT"]
    if expanding and previous_percentile <= CONFIG["BBW_SQUEEZE_PERCENTILE"]:
        signal = "SQUEEZE_EXPANDING"
    elif squeeze:
        signal = "SQUEEZE"
    elif expanding:
        signal = "EXPANDING"
    elif percentile >= CONFIG["BBW_WIDE_PERCENTILE"]:
        signal = "WIDE"
    else:
        signal = "NORMAL"
    return {
        "bbw": round(current, 4),
        "bbw_percentile": round(percentile, 2),
        "previous_percentile": round(previous_percentile, 2),
        "squeeze": squeeze,
        "expanding": expanding,
        "bbw_signal": signal,
    }


def calc_obv(df: pd.DataFrame, window: int = 20) -> dict[str, Any]:
    if len(df) < window:
        return {"obv_trend": "UNKNOWN", "obv_slope_norm": None,
                "divergence": None, "obv_signal": "UNAVAILABLE", "accumulation": False}
    sample = df.tail(window)
    close = sample["close"].to_numpy(dtype=float)
    volume = sample["quote_volume"].to_numpy(dtype=float)
    direction = np.sign(np.diff(close, prepend=close[0]))
    obv = np.cumsum(direction * volume)
    x = np.arange(len(obv), dtype=float)
    raw_slope = float(np.polyfit(x, obv, 1)[0])
    mean_volume = float(np.mean(np.abs(volume)))
    slope_norm = raw_slope / mean_volume if mean_volume > 0 else 0.0
    price_returns = np.diff(close) / np.where(close[:-1] == 0, np.nan, close[:-1])
    price_slope = float(np.nanmean(price_returns)) if len(price_returns) else 0.0
    trend = "BULLISH" if slope_norm > 0 else ("BEARISH" if slope_norm < 0 else "NEUTRAL")
    divergence: Optional[str] = None
    accumulation = False
    if slope_norm > 0 and price_slope <= 0:
        divergence, accumulation = "BULLISH", True
    elif slope_norm < 0 and price_slope >= 0:
        divergence = "BEARISH"
    if divergence == "BULLISH":
        signal = "ACCUMULATION_PROXY"
    elif divergence == "BEARISH":
        signal = "DISTRIBUTION_PROXY"
    elif trend == "BULLISH" and price_slope > 0:
        signal = "TREND_CONFIRMED"
    elif trend == "BEARISH":
        signal = "SELL_PRESSURE"
    else:
        signal = "NEUTRAL"
    return {
        "obv_trend": trend,
        "obv_slope_norm": round(slope_norm, 6),
        "divergence": divergence,
        "obv_signal": signal,
        "accumulation": accumulation,
    }


def pullback_trigger(df_15m: pd.DataFrame) -> dict[str, Any]:
    k_line, d_line = calc_stochrsi(df_15m["close"])
    e13 = calc_ema(df_15m["close"], CONFIG["EMA_FAST"])
    if len(df_15m) < 2 or k_line.iloc[-2:].isna().any() or d_line.iloc[-2:].isna().any():
        return {"confirmed": False, "reason": "TRIGGER_DATA_UNAVAILABLE"}
    previous_k, current_k = float(k_line.iloc[-2]), float(k_line.iloc[-1])
    previous_d, current_d = float(d_line.iloc[-2]), float(d_line.iloc[-1])
    current_close = float(df_15m["close"].iloc[-1])
    current_open = float(df_15m["open"].iloc[-1])
    ema13 = last_finite(e13)
    curl_up = previous_k < CONFIG["STOCH_15M_PULLBACK_MAX"] and current_k > previous_k
    cross_up = previous_k <= previous_d and current_k > current_d
    close_above_ema13 = ema13 is not None and current_close > ema13
    confirmed = bool(curl_up and close_above_ema13)
    return {
        "confirmed": confirmed,
        "curl_up": curl_up,
        "cross_up": cross_up,
        "close_above_ema13": close_above_ema13,
        "candle_bullish": current_close > current_open,
        "previous_k": round(previous_k, 2),
        "current_k": round(current_k, 2),
        "previous_d": round(previous_d, 2),
        "current_d": round(current_d, 2),
        "ema13": round(ema13, 10) if ema13 is not None else None,
        "close": current_close,
    }


def breakout_context(df_4h: pd.DataFrame) -> dict[str, Any]:
    swings = find_swing_highs(df_4h["high"], CONFIG["HHLL_LOOKBACK"])
    if not swings or len(df_4h) < 2:
        return {"confirmed": False, "accepted": False, "resistance": None,
                "distance_pct": None, "reason": "NO_CONFIRMED_RESISTANCE"}
    resistance = float(swings[-1][1])
    previous_close = float(df_4h["close"].iloc[-2])
    current_close = float(df_4h["close"].iloc[-1])
    current_open = float(df_4h["open"].iloc[-1])
    confirmed = previous_close <= resistance < current_close and current_close > current_open
    third_close = float(df_4h["close"].iloc[-3]) if len(df_4h) >= 3 else previous_close
    accepted = third_close <= resistance < previous_close and current_close > resistance
    distance = (current_close / resistance - 1.0) * 100.0 if resistance else None
    return {
        "confirmed": confirmed,
        "accepted": accepted,
        "resistance": round(resistance, 10),
        "distance_pct": round(distance, 3) if distance is not None else None,
        "close": current_close,
        "previous_close": previous_close,
    }


def structural_trade_reference(
    entry: float,
    base: str,
    df_1h: pd.DataFrame,
    df_4h: pd.DataFrame,
    df_1d: pd.DataFrame,
    df_15m: Optional[pd.DataFrame] = None,
    breakout_level: Optional[float] = None,
    fallback_target_pct: float = 5.0,
    mode: str = "PULLBACK",
    support_resistance: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Build a mode-aware structural trade plan.

    Pullback/breakout plans retain HTF structural invalidation. Continuation
    reclaim plans instead prefer the nearest closed-15m execution support
    (EMA13, EMA21, or local swing low) with an ATR floor; HTF support remains
    a fail-closed fallback when local structure is unavailable.
    """
    ema_1h = calc_ema_stack(df_1h)
    ema_4h = calc_ema_stack(df_4h)
    supports: list[dict[str, Any]] = []

    snr_payload = support_resistance if isinstance(support_resistance, dict) else {}
    snr_support = snr_payload.get("nearest_support")
    snr_resistance = snr_payload.get("nearest_resistance")
    snr_structural_invalid = snr_payload.get("structural_invalid")
    if (
        bool(CONFIG.get("SNR_STRUCTURAL_SALVAGE_ENABLED", True))
        and isinstance(snr_support, dict)
    ):
        snr_price = snr_support.get("base_price", snr_support.get("top"))
        try:
            snr_price_value = float(snr_price)
        except (TypeError, ValueError):
            snr_price_value = 0.0
        if 0 < snr_price_value < entry:
            supports.append({
                "source": (
                    "SNR_ZONE_"
                    + str(snr_support.get("timeframe", "UNKNOWN")).upper()
                ),
                "price": snr_price_value,
                "tier": "EXECUTION",
                "zone": snr_support,
            })

    for label, frame, lookback, tier in (
        ("SWING_LOW_1H", df_1h, 4, "LTF"),
        ("SWING_LOW_4H", df_4h, 5, "HTF"),
    ):
        for _, price in find_swing_lows(frame["low"], lookback)[-5:]:
            if float(price) < entry:
                supports.append({
                    "source": label,
                    "price": float(price),
                    "tier": tier,
                })

    for label, value, tier in (
        ("EMA21_1H", ema_1h.get("e21"), "LTF"),
        ("EMA50_1H", ema_1h.get("e50"), "LTF"),
        ("EMA21_4H", ema_4h.get("e21"), "HTF"),
        ("EMA50_4H", ema_4h.get("e50"), "HTF"),
        ("BREAKOUT_RETEST", breakout_level, "HTF"),
    ):
        if value is not None and float(value) < entry:
            supports.append({
                "source": label,
                "price": float(value),
                "tier": tier,
            })

    local_atr: Optional[float] = None
    if (
        mode == "CONTINUATION_RECLAIM"
        and df_15m is not None
        and not df_15m.empty
    ):
        local_frame = df_15m.tail(
            int(CONFIG["CONTINUATION_LOCAL_SUPPORT_LOOKBACK_15M"])
        )
        local_ema13 = last_finite(calc_ema(local_frame["close"], 13))
        local_ema21 = last_finite(calc_ema(local_frame["close"], 21))
        for label, value in (
            ("EMA13_15M", local_ema13),
            ("EMA21_15M", local_ema21),
        ):
            if value is not None and float(value) < entry:
                supports.append({
                    "source": label,
                    "price": float(value),
                    "tier": "EXECUTION",
                })
        swing_lookback = int(
            CONFIG["CONTINUATION_LOCAL_SWING_LOOKBACK"]
        )
        for _, price in find_swing_lows(
            local_frame["low"], swing_lookback
        )[-8:]:
            if float(price) < entry:
                supports.append({
                    "source": "SWING_LOW_15M",
                    "price": float(price),
                    "tier": "EXECUTION",
                })
        local_atr_value = calc_atr(local_frame)
        if local_atr_value is not None:
            local_atr = float(local_atr_value)

    snr_tf = str(snr_support.get("timeframe", "")) if isinstance(snr_support, dict) else ""
    snr_atr = None
    if snr_tf:
        try:
            snr_atr = float(
                (snr_payload.get("by_timeframe", {}).get(snr_tf, {}) or {}).get("atr")
                or 0.0
            )
        except (TypeError, ValueError):
            snr_atr = None
    atr = (
        snr_atr
        if snr_atr and snr_atr > 0
        else (
            local_atr
            if mode == "CONTINUATION_RECLAIM" and local_atr
            else calc_atr(df_1h)
        )
    )
    effective_atr = float(atr or entry * 0.0025)
    atr_mult = float(
        0.25
        if snr_atr and snr_atr > 0
        else (
            CONFIG["CONTINUATION_LOCAL_ATR_MULT"]
            if mode == "CONTINUATION_RECLAIM" and local_atr
            else CONFIG["MAIN_INVALIDATION_ATR_MULT"].get(mode, 1.0)
        )
    )
    minimum_distance = effective_atr * atr_mult
    volatility_floor = entry - minimum_distance
    buffer = effective_atr * CONFIG["INVALIDATION_ATR_BUFFER"]

    execution_supports = [
        item for item in supports if item["tier"] == "EXECUTION"
    ]
    htf_supports = [
        item for item in supports if item["tier"] == "HTF"
    ]
    selected_pool = execution_supports or htf_supports or supports
    if selected_pool:
        selected = max(
            selected_pool,
            key=lambda item: float(item["price"]),
        )
        support = float(selected["price"])
        if (
            str(selected.get("source", "")).startswith("SNR_ZONE_")
            and snr_structural_invalid is not None
        ):
            try:
                support_invalid = float(snr_structural_invalid)
            except (TypeError, ValueError):
                support_invalid = support - buffer
            invalid = min(support_invalid, volatility_floor)
            invalid_source = (
                f"{selected['source']}+POINT_IN_TIME_ZONE+"
                f"NOISE_FLOOR_{atr_mult:.2f}X"
            )
        else:
            support_invalid = support - buffer
            invalid = min(support_invalid, volatility_floor)
            invalid_source = (
                f"{selected['source']}+"
                f"ATR_FLOOR_{atr_mult:.2f}X"
            )
        support_tier = str(selected["tier"])
    else:
        fallback_pct = (
            CONFIG["SL_LARGECAP"]
            if base in LARGE_CAPS
            else CONFIG["SL_ALTCOIN"]
        )
        fixed_invalid = entry * (
            1.0 + fallback_pct / 100.0
        )
        invalid = min(fixed_invalid, volatility_floor)
        invalid_source = (
            "FIXED_PERCENT_FALLBACK+"
            f"ATR_FLOOR_{atr_mult:.2f}X"
        )
        support = None
        support_tier = "FALLBACK"

    risk = entry - invalid
    if risk <= 0:
        return {
            "entry_reference": round(entry, 10),
            "entry_zone": [round(entry, 10), round(entry, 10)],
            "invalid_below": round(invalid, 10),
            "invalid_source": invalid_source,
            "targets": [],
            "tp1_pct": 0.0,
            "risk_pct": 0.0,
            "rr": 0.0,
            "complete": False,
            "plan_blocker": "NON_POSITIVE_RISK",
        }

    raw_targets: list[tuple[str, float]] = []
    for label, frame, lookback in (
        ("SWING_HIGH_1H", df_1h, 4),
        ("SWING_HIGH_4H", df_4h, 5),
        ("SWING_HIGH_1D", df_1d, 3),
    ):
        for _, price in find_swing_highs(
            frame["high"],
            lookback,
        )[-8:]:
            if float(price) > entry * 1.005:
                raw_targets.append((label, float(price)))

    unique: dict[float, str] = {}
    for source, price in raw_targets:
        unique.setdefault(round(price, 10), source)
    ordered = sorted(
        (price, source)
        for price, source in unique.items()
    )


    risk_pct = risk / entry * 100.0
    risk_cap_pct = float(
        CONFIG["MAIN_MODE_RISK_MAX_PCT"].get(mode, 5.0)
    )
    tp1_cap_pct = float(
        CONFIG["MAIN_MODE_TP1_MAX_PCT"].get(
            mode,
            CONFIG["TP1_MAX_PCT"],
        )
    )
    minimum_tp1 = max(
        entry * (
            1.0 + CONFIG["PUMP_TP1_MIN_PCT"] / 100.0
        ),
        entry + risk * CONFIG["RR_MIN"],
    )
    maximum_tp1 = entry * (
        1.0 + tp1_cap_pct / 100.0
    )
    plan_blockers: list[str] = []
    nearest_resistance_room_pct = snr_payload.get("nearest_resistance_room_pct")
    inside_active_resistance = bool(snr_payload.get("inside_active_resistance", False))
    if (
        bool(CONFIG.get("SNR_READY_ROOM_GATE_ENABLED", True))
        and inside_active_resistance
    ):
        plan_blockers.append("INSIDE_ACTIVE_RESISTANCE")
    if risk_pct > risk_cap_pct:
        plan_blockers.append("RISK_EXCEEDS_MODE_MAX")
    if minimum_tp1 > maximum_tp1:
        plan_blockers.append("TP1_FLOOR_EXCEEDS_MODE_CAP")

    if isinstance(snr_resistance, dict):
        try:
            snr_target = float(snr_resistance.get("bottom"))
        except (TypeError, ValueError):
            snr_target = 0.0
        if snr_target > entry:
            ordered = sorted(
                set(ordered + [(snr_target, "SNR_NEAREST_RESISTANCE")]),
                key=lambda item: item[0],
            )

    eligible_targets = [
        (price, source)
        for price, source in ordered
        if minimum_tp1 <= price <= maximum_tp1
    ]
    if eligible_targets:
        tp1, tp1_source = eligible_targets[0]
    else:
        tp1 = minimum_tp1
        tp1_source = "REQUIRED_4PCT_OR_2R"

    def next_target(
        floor: float,
        previous: float,
        default_source: str,
    ) -> tuple[float, str]:
        candidates = [
            (price, source)
            for price, source in ordered
            if price >= floor and price > previous
        ]
        if candidates:
            return candidates[0]
        return max(floor, previous * 1.04), default_source

    tp2, tp2_source = next_target(
        max(tp1 * 1.04, entry + risk * 3.0),
        tp1,
        "STRUCTURAL_EXTENSION_3R",
    )
    tp3, tp3_source = next_target(
        max(tp2 * 1.04, entry + risk * 4.0),
        tp2,
        "STRUCTURAL_EXTENSION_4R",
    )
    targets = [
        {"price": round(tp1, 10), "source": tp1_source},
        {"price": round(tp2, 10), "source": tp2_source},
        {"price": round(tp3, 10), "source": tp3_source},
    ]
    reward_pct = (tp1 / entry - 1.0) * 100.0
    rr = reward_pct / risk_pct if risk_pct > 0 else 0.0
    rr_epsilon = float(CONFIG["RR_COMPARISON_EPSILON"])
    if rr + rr_epsilon < float(CONFIG["RR_MIN"]):
        plan_blockers.append("REWARD_RISK_BELOW_MIN")
    if not (
        float(targets[0]["price"])
        < float(targets[1]["price"])
        < float(targets[2]["price"])
    ):
        plan_blockers.append("TARGETS_NOT_STRICTLY_ASCENDING")
    zone = CONFIG["ENTRY_ZONE_PCT"] / 100.0

    return {
        "entry_reference": round(entry, 10),
        "entry_zone": [
            round(entry * (1 - zone), 10),
            round(entry * (1 + zone), 10),
        ],
        "invalid_below": round(invalid, 10),
        "invalid_source": invalid_source,
        "support_reference": (
            round(support, 10)
            if support is not None else None
        ),
        "support_tier": support_tier,
        "atr_1h": round(effective_atr, 10),
        "atr_reference_timeframe": (
            snr_tf
            if snr_atr and snr_atr > 0
            else (
                "15m"
                if mode == "CONTINUATION_RECLAIM" and local_atr
                else "1h"
            )
        ),
        "invalidation_atr_multiple": round(
            (entry - invalid) / effective_atr,
            4,
        ),
        "invalidation_policy": (
            "POINT_IN_TIME_SNR_STRUCTURAL_SUPPORT"
            if str(invalid_source).startswith("SNR_ZONE_")
            else (
                "LOCAL_CONTINUATION_SUPPORT_WITH_ATR_FLOOR"
                if mode == "CONTINUATION_RECLAIM"
                and support_tier == "EXECUTION"
                else "HTF_SUPPORT_WITH_MINIMUM_ATR_DISTANCE"
            )
        ),
        "support_resistance_evidence": snr_payload,
        "nearest_resistance_room_pct": nearest_resistance_room_pct,
        "room_distance_hard_gate": False,
        "tp1_min_distance_pct": float(CONFIG["PUMP_TP1_MIN_PCT"]),
        "nearest_resistance_before_tp1": bool(
            nearest_resistance_room_pct is not None
            and float(nearest_resistance_room_pct) + 1e-9 < reward_pct
        ),
        "support_candidates": [
            {
                "source": str(item["source"]),
                "price": round(float(item["price"]), 10),
                "tier": str(item["tier"]),
            }
            for item in sorted(
                supports,
                key=lambda item: float(item["price"]),
                reverse=True,
            )
        ],
        "targets": targets,
        "tp1_pct": round(reward_pct, 3),
        "tp1_cap_pct": round(tp1_cap_pct, 3),
        "risk_pct": round(risk_pct, 3),
        "risk_cap_pct": round(risk_cap_pct, 3),
        "rr": round(rr, 3),
        "plan_blockers": plan_blockers,
        "complete": (
            not plan_blockers
            and invalid < entry < tp1
            and reward_pct
            >= CONFIG["PUMP_TP1_MIN_PCT"]
            and reward_pct <= tp1_cap_pct
            and risk_pct <= risk_cap_pct
            and rr + rr_epsilon >= CONFIG["RR_MIN"]
            and float(targets[0]["price"])
            < float(targets[1]["price"])
            < float(targets[2]["price"])
        ),
    }




def recent_impulse_phase(
    df_15m: pd.DataFrame,
) -> dict[str, Any]:
    """Classify a persistent closed-15m impulse episode.

    The episode is reconstructed from up to 24 hours of closed candles.
    A qualifying peak remains authoritative until the persistence window
    expires; it is not forgotten merely because it left an 8-hour tail.
    """
    persist_bars = int(
        CONFIG["IMPULSE_EPISODE_PERSIST_BARS_15M"]
    )
    base_lookback = int(
        CONFIG["RECENT_PHASE_BASE_LOOKBACK_BARS"]
    )
    if len(df_15m) < base_lookback + 3:
        return {
            "phase": "UNKNOWN",
            "available": False,
            "blockers": ["INSUFFICIENT_PHASE_HISTORY"],
        }

    sample = (
        df_15m.tail(persist_bars)
        .copy()
        .reset_index(drop=True)
    )
    candidates: list[dict[str, Any]] = []
    threshold = float(
        CONFIG["PUMP_RELOAD_IMPULSE_MIN_PCT"]
    )

    for peak_index in range(base_lookback, len(sample)):
        base_start = max(0, peak_index - base_lookback)
        pre_peak = sample.iloc[base_start:peak_index]
        if pre_peak.empty:
            continue
        base_row_index = int(
            pre_peak["low"].astype(float).idxmin()
        )
        base_low = float(sample.loc[base_row_index, "low"])
        peak_price = float(sample.loc[peak_index, "high"])
        if base_low <= 0:
            continue
        impulse_pct = (
            (peak_price / base_low - 1.0) * 100.0
        )
        if impulse_pct < threshold:
            continue
        candidates.append({
            "base_index": base_row_index,
            "peak_index": peak_index,
            "base_low": base_low,
            "peak_price": peak_price,
            "impulse_pct": impulse_pct,
        })

    if not candidates:
        latest = sample.iloc[-1]
        return {
            "phase": "NO_RECENT_IMPULSE",
            "available": True,
            "episode_active": False,
            "latest_close": round(float(latest["close"]), 10),
            "latest_close_at": latest["close_time"].isoformat(),
            "impulse_threshold_pct": threshold,
        }

    # The highest qualifying peak owns the active episode. In a rising
    # continuation this naturally advances to the newest high; after a
    # dump it preserves the true completed pump peak.
    episode = max(
        candidates,
        key=lambda item: (
            float(item["peak_price"]),
            int(item["peak_index"]),
        ),
    )
    peak_index = int(episode["peak_index"])
    base_index = int(episode["base_index"])
    peak_price = float(episode["peak_price"])
    base_low = float(episode["base_low"])
    latest_close = float(sample["close"].iloc[-1])
    latest_at = sample["close_time"].iloc[-1]
    peak_at = sample.loc[peak_index, "close_time"]
    base_at = sample.loc[base_index, "close_time"]
    drawdown_pct = (
        (1.0 - latest_close / peak_price) * 100.0
        if peak_price > 0 else 0.0
    )
    bars_since_peak = len(sample) - 1 - peak_index
    post_pump_retrace = (
        drawdown_pct
        > CONFIG["PUMP_RELOAD_PULLBACK_MAX_PCT"]
    )

    if post_pump_retrace:
        phase = "POST_PUMP_RETRACE"
    elif (
        bars_since_peak <= 1
        and drawdown_pct
        <= CONFIG["MAIN_CONTINUATION_EXTENSION_MAX_PCT"]
    ):
        phase = "INITIAL_IMPULSE"
    else:
        phase = "ACTIVE_CONTINUATION"

    episode_id = (
        f"{base_at.isoformat()}::{peak_at.isoformat()}"
    )
    return {
        "phase": phase,
        "available": True,
        "episode_active": True,
        "episode_id": episode_id,
        "episode_started_at": base_at.isoformat(),
        "recent_peak": round(peak_price, 10),
        "recent_peak_at": peak_at.isoformat(),
        "base_low": round(base_low, 10),
        "impulse_pct": round(
            float(episode["impulse_pct"]),
            4,
        ),
        "drawdown_from_peak_pct": round(drawdown_pct, 4),
        "bars_since_peak": int(bars_since_peak),
        "episode_persist_bars": persist_bars,
        "latest_close": round(latest_close, 10),
        "latest_close_at": latest_at.isoformat(),
        "post_pump_retrace": bool(post_pump_retrace),
        "impulse_threshold_pct": threshold,
        "controlled_pullback_max_pct": float(
            CONFIG["PUMP_RELOAD_PULLBACK_MAX_PCT"]
        ),
    }



def detect_initial_impulse_15m(
    df_15m: pd.DataFrame,
    htf_structure: str,
    htf_alignment: str,
) -> dict[str, Any]:
    """Detect the first closed 15m impulse without allowing chase."""
    lookback = int(CONFIG["INITIAL_IMPULSE_LOOKBACK_BARS_15M"])
    required = max(CONFIG["EMA_FAST"] + 6, lookback + 3)
    if len(df_15m) < required:
        return {
            "detected": False,
            "status": "REJECT",
            "blockers": ["INSUFFICIENT_INITIAL_IMPULSE_HISTORY"],
        }

    frame = df_15m.copy().reset_index(drop=True)
    prior = frame.iloc[-(lookback + 1):-1]
    latest = frame.iloc[-1]
    base_low = float(prior["low"].min())
    prior_high = float(prior["high"].max())
    latest_close = float(latest["close"])
    latest_open = float(latest["open"])

    ema13_line = calc_ema(frame["close"], CONFIG["EMA_FAST"])
    ema13 = last_finite(ema13_line)
    prior_ema = (
        float(ema13_line.iloc[-4])
        if pd.notna(ema13_line.iloc[-4])
        else None
    )
    if ema13 is None or prior_ema is None or base_low <= 0:
        return {
            "detected": False,
            "status": "REJECT",
            "blockers": ["INITIAL_IMPULSE_EMA_UNAVAILABLE"],
        }

    impulse_pct = (latest_close / base_low - 1.0) * 100.0
    extension_pct = (latest_close / ema13 - 1.0) * 100.0
    baseline_volume = float(prior["quote_volume"].median())
    latest_volume = float(latest["quote_volume"])
    volume_acceleration = (
        latest_volume / baseline_volume
        if baseline_volume > 0 else 0.0
    )
    ema_rising = ema13 > prior_ema
    broke_prior_high = latest_close > prior_high
    htf_pass = (
        htf_structure not in {"DOWNTREND", "DISTRIBUTION"}
        and htf_alignment != "FULL_BEAR"
    )
    phase = recent_impulse_phase(frame)
    phase_pass = phase.get("phase") != "POST_PUMP_RETRACE"

    checks = {
        "INITIAL_IMPULSE_TOO_SMALL": (
            impulse_pct >= CONFIG["INITIAL_IMPULSE_MIN_PCT"]
        ),
        "INITIAL_MICRO_HIGH_NOT_BROKEN": broke_prior_high,
        "INITIAL_VOLUME_ACCELERATION_MISSING": (
            volume_acceleration
            >= CONFIG["INITIAL_IMPULSE_VOLUME_ACCEL_MIN"]
        ),
        "INITIAL_EMA13_NOT_RISING": ema_rising,
        "INITIAL_CANDLE_NOT_BULLISH": latest_close > latest_open,
        "INITIAL_HTF_CONTEXT_FAILED": htf_pass,
        "INITIAL_POST_PUMP_RETRACE": phase_pass,
    }
    blockers = [
        name for name, passed in checks.items()
        if not passed
    ]
    detected = not blockers

    # Extended first impulses remain watch-only and require a retest.
    status = (
        "WAIT_RETEST"
        if detected
        and extension_pct
        > CONFIG["INITIAL_IMPULSE_EXTENSION_MAX_PCT"]
        else ("WAIT_TRIGGER" if detected else "REJECT")
    )
    trigger_reference = (
        max(prior_high, ema13)
        if status == "WAIT_RETEST"
        else latest_close
    )
    return {
        "detected": bool(detected),
        "status": status,
        "blockers": blockers,
        "trigger_reference": round(trigger_reference, 10),
        "base_low": round(base_low, 10),
        "prior_high": round(prior_high, 10),
        "latest_close": round(latest_close, 10),
        "impulse_pct": round(impulse_pct, 4),
        "extension_from_ema13_pct": round(
            extension_pct,
            4,
        ),
        "ema13": round(ema13, 10),
        "ema13_rising": bool(ema_rising),
        "volume_acceleration": round(
            volume_acceleration,
            4,
        ),
        "latest_quote_volume": round(latest_volume, 4),
        "baseline_quote_volume_median": round(
            baseline_volume,
            4,
        ),
        "phase": phase,
    }


def detect_continuation_reclaim(
    df_15m: pd.DataFrame,
    df_1h: pd.DataFrame,
    htf_structure: str,
    htf_alignment: str,
    phase: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Detect EMA13-hold continuation and micro-LH reclaim.

    This lane is designed for a second leg after a valid impulse. It does
    not require a deep retest of the old base.
    """
    hold_bars = int(CONFIG["MAIN_CONTINUATION_HOLD_BARS"])
    hold_min = int(CONFIG["MAIN_CONTINUATION_HOLD_MIN"])
    micro_lookback = int(
        CONFIG["MAIN_CONTINUATION_MICRO_LOOKBACK"]
    )
    required_rows = max(
        hold_bars * 2 + 2,
        CONFIG["EMA_FAST"] + micro_lookback + 4,
    )
    if len(df_15m) < required_rows or len(df_1h) < 24:
        return {
            "detected": False,
            "status": "REJECT",
            "blockers": ["INSUFFICIENT_CONTINUATION_HISTORY"],
        }

    frame = df_15m.copy().reset_index(drop=True)
    ema13 = calc_ema(frame["close"], CONFIG["EMA_FAST"])
    latest = float(frame["close"].iloc[-1])
    latest_ema = last_finite(ema13)
    prior_ema = (
        float(ema13.iloc[-4])
        if pd.notna(ema13.iloc[-4]) else None
    )
    if latest_ema is None or prior_ema is None or latest <= 0:
        return {
            "detected": False,
            "status": "REJECT",
            "blockers": ["EMA13_UNAVAILABLE"],
        }

    tolerance = (
        CONFIG[
            "MAIN_CONTINUATION_EMA13_TOLERANCE_PCT"
        ] / 100.0
    )
    recent = frame.tail(hold_bars)
    recent_ema = ema13.tail(hold_bars)
    hold_count = int(
        (
            recent["close"].to_numpy(dtype=float)
            >= recent_ema.to_numpy(dtype=float)
            * (1.0 - tolerance)
        ).sum()
    )
    ema_rising = latest_ema > prior_ema

    previous = frame.iloc[-(micro_lookback + 1):-1]
    micro_lh = float(previous["high"].max())
    reclaimed = latest >= micro_lh

    recent_low = float(
        frame["low"].iloc[-hold_bars:].min()
    )
    prior_low = float(
        frame["low"].iloc[-2 * hold_bars:-hold_bars].min()
    )
    higher_low = recent_low > prior_low

    bearish = frame["close"] < frame["open"]
    quote = frame["quote_volume"].astype(float).clip(lower=0.0)
    sell_volume = quote.where(bearish, 0.0)
    recent_total = float(quote.iloc[-hold_bars:].sum())
    prior_total = float(quote.iloc[-2 * hold_bars:-hold_bars].sum())
    recent_sell = float(sell_volume.iloc[-hold_bars:].sum())
    prior_sell = float(sell_volume.iloc[-2 * hold_bars:-hold_bars].sum())
    recent_sell_share = recent_sell / recent_total if recent_total > 0 else 1.0
    prior_sell_share = prior_sell / prior_total if prior_total > 0 else 1.0
    sell_ratio = recent_sell_share / prior_sell_share if prior_sell_share > 0 else (
        0.0 if recent_sell_share == 0 else 999.0
    )
    sell_volume_contracting = (
        recent_sell_share < prior_sell_share
        and sell_ratio <= CONFIG["MAIN_CONTINUATION_SELL_VOLUME_RATIO_MAX"]
    )

    phase = dict(phase or recent_impulse_phase(df_15m))
    phase_peak = float(phase.get("recent_peak", 0.0) or 0.0)
    local_1h_resistance = float(df_1h["high"].tail(24).max())
    # A fresh active episode may target its own peak or the nearest higher
    # 1H resistance. Stale/no-impulse episodes are rejected separately.
    recent_high = max(
        phase_peak,
        local_1h_resistance,
        float(frame["high"].iloc[-(hold_bars * 2):].max()),
    )
    room_pct = (
        (recent_high / latest - 1.0) * 100.0
        if recent_high > latest else 0.0
    )
    extension_pct = (
        (latest / latest_ema - 1.0) * 100.0
        if latest_ema > 0 else 999.0
    )
    htf_pass = (
        htf_structure
        in {"UPTREND", "UPTREND_WEAK", "ACCUMULATION"}
        or htf_alignment in {"FULL_BULL", "BULL_PARTIAL"}
    )

    phase_name = str(phase.get("phase", "UNKNOWN"))
    phase_active = bool(phase.get("available", False) and phase.get("episode_active", False))
    phase_fresh = (
        phase_name in {"INITIAL_IMPULSE", "ACTIVE_CONTINUATION"}
        and int(phase.get("bars_since_peak", 10**9) or 10**9)
            <= int(CONFIG["MAIN_CONTINUATION_MAX_BARS_SINCE_PEAK"])
        and float(phase.get("drawdown_from_peak_pct", 999.0) or 999.0)
            <= float(CONFIG["MAIN_CONTINUATION_MAX_DRAWDOWN_PCT"])
    )
    checks = {
        "CONTINUATION_IMPULSE_EPISODE_REQUIRED": (
            phase_active if CONFIG["MAIN_CONTINUATION_REQUIRE_ACTIVE_IMPULSE"] else True
        ),
        "STALE_CONTINUATION_EPISODE": phase_fresh,
        "HTF_CONTEXT_FAILED": htf_pass,
        "EMA13_HOLD_FAILED": hold_count >= hold_min,
        "EMA13_NOT_RISING": ema_rising,
        "HIGHER_LOW_MISSING": higher_low,
        "SELL_VOLUME_NOT_CONTRACTING": sell_volume_contracting,
        "INSUFFICIENT_ROOM": (
            room_pct
            >= CONFIG["MAIN_CONTINUATION_ROOM_MIN_PCT"]
        ),
        "SEVERE_EXTENSION": (
            extension_pct
            <= CONFIG[
                "MAIN_CONTINUATION_EXTENSION_MAX_PCT"
            ]
        ),
    }
    blockers = [
        name for name, passed in checks.items()
        if not passed
    ]
    detected = not blockers
    status = (
        "READY_CANDIDATE"
        if detected and reclaimed
        else ("WAIT_TRIGGER" if detected else "REJECT")
    )
    return {
        "detected": detected,
        "status": status,
        "blockers": blockers,
        "micro_lh": round(micro_lh, 10),
        "reclaimed": bool(reclaimed),
        "ema13": round(latest_ema, 10),
        "ema13_rising": bool(ema_rising),
        "ema13_hold_count": hold_count,
        "ema13_hold_required": hold_min,
        "higher_low": bool(higher_low),
        "recent_low": round(recent_low, 10),
        "prior_low": round(prior_low, 10),
        "sell_volume_ratio": round(sell_ratio, 4),
        "recent_sell_volume": round(recent_sell, 4),
        "prior_sell_volume": round(prior_sell, 4),
        "recent_sell_volume_share": round(recent_sell_share, 6),
        "prior_sell_volume_share": round(prior_sell_share, 6),
        "recent_bearish_candle_count": int(bearish.iloc[-hold_bars:].sum()),
        "prior_bearish_candle_count": int(bearish.iloc[-2 * hold_bars:-hold_bars].sum()),
        "phase": phase,
        "sell_volume_contracting": bool(
            sell_volume_contracting
        ),
        "room_to_recent_high_pct": round(room_pct, 4),
        "extension_from_ema13_pct": round(
            extension_pct,
            4,
        ),
    }

def detect_fast_reload(df_1h: pd.DataFrame) -> dict[str, Any]:
    """Detect an early continuation reload after a closed-candle impulse.

    The pattern is intentionally point-in-time and uses only closed 1H bars:
    prior impulse, controlled pullback, tight reload range, EMA13 hold with a
    small tolerance, renewed quote-volume activity, and at least 4% room back
    to the recent impulse high. It is a watch pattern, not an execution signal.
    """
    required = {
        "open_time", "high", "low", "close", "quote_volume",
    }
    lookback = int(CONFIG["PUMP_RELOAD_LOOKBACK_HOURS"])
    recent_bars = int(CONFIG["PUMP_RELOAD_RECENT_BARS"])
    minimum_rows = max(lookback + 5, CONFIG["EMA_FAST"] + 2)
    if len(df_1h) < minimum_rows or not required.issubset(df_1h.columns):
        return {
            "detected": False,
            "blockers": ["INSUFFICIENT_1H_RELOAD_HISTORY"],
        }

    sample = df_1h.tail(lookback + recent_bars).reset_index(drop=True)
    current = float(sample["close"].iloc[-1])
    search = sample.iloc[:-recent_bars]
    if search.empty or current <= 0:
        return {"detected": False, "blockers": ["INVALID_RELOAD_WINDOW"]}

    impulse_position = int(search["high"].to_numpy(dtype=float).argmax())
    impulse_high = float(search["high"].iloc[impulse_position])
    pre_start = max(0, impulse_position - 8)
    pre_window = search.iloc[pre_start:impulse_position]
    if pre_window.empty:
        return {"detected": False, "blockers": ["NO_PRE_IMPULSE_BASE"]}

    base_low = float(pre_window["low"].min())
    impulse_pct = (impulse_high / base_low - 1.0) * 100.0 if base_low > 0 else 0.0
    pullback_pct = (1.0 - current / impulse_high) * 100.0 if impulse_high > 0 else 999.0
    hold_above_base_pct = (current / base_low - 1.0) * 100.0 if base_low > 0 else 0.0
    room_to_high_pct = (impulse_high / current - 1.0) * 100.0 if current > 0 else 0.0

    reload_window = sample.tail(recent_bars)
    reload_low = float(reload_window["low"].min())
    reload_high = float(reload_window["high"].max())
    reload_range_pct = (
        (reload_high / reload_low - 1.0) * 100.0 if reload_low > 0 else 999.0
    )

    ema13 = last_finite(calc_ema(sample["close"], CONFIG["EMA_FAST"]))
    ema_tolerance = CONFIG["PUMP_RELOAD_EMA13_TOLERANCE_PCT"] / 100.0
    ema13_hold = ema13 is not None and current >= ema13 * (1.0 - ema_tolerance)

    # Compare the newest closed bar against the quiet reload phase immediately
    # before it. Using the old impulse bars as baseline would suppress the exact
    # re-acceleration this lane is intended to detect.
    volume_baseline = sample["quote_volume"].iloc[-recent_bars:-1]
    baseline_median = float(volume_baseline.median()) if not volume_baseline.empty else 0.0
    latest_quote_volume = float(sample["quote_volume"].iloc[-1])
    volume_acceleration = (
        latest_quote_volume / baseline_median if baseline_median > 0 else 0.0
    )

    checks = {
        "IMPULSE_TOO_SMALL": impulse_pct >= CONFIG["PUMP_RELOAD_IMPULSE_MIN_PCT"],
        "PULLBACK_TOO_SHALLOW": pullback_pct >= CONFIG["PUMP_RELOAD_PULLBACK_MIN_PCT"],
        "PULLBACK_TOO_DEEP": pullback_pct <= CONFIG["PUMP_RELOAD_PULLBACK_MAX_PCT"],
        "FAILED_TO_HOLD_BASE": hold_above_base_pct >= CONFIG["PUMP_RELOAD_HOLD_ABOVE_BASE_MIN_PCT"],
        "RELOAD_RANGE_TOO_WIDE": reload_range_pct <= CONFIG["PUMP_RELOAD_RANGE_MAX_PCT"],
        "EMA13_HOLD_FAILED": ema13_hold,
        "VOLUME_REACCELERATION_MISSING": volume_acceleration >= CONFIG["PUMP_RELOAD_VOLUME_ACCEL_MIN"],
        "INSUFFICIENT_ROOM_TO_RECENT_HIGH": room_to_high_pct >= CONFIG["PUMP_RELOAD_ROOM_MIN_PCT"],
    }
    blockers = [name for name, passed in checks.items() if not passed]
    return {
        "detected": not blockers,
        "blockers": blockers,
        "impulse_high": round(impulse_high, 10),
        "base_low": round(base_low, 10),
        "impulse_pct": round(impulse_pct, 3),
        "pullback_pct": round(pullback_pct, 3),
        "hold_above_base_pct": round(hold_above_base_pct, 3),
        "room_to_high_pct": round(room_to_high_pct, 3),
        "reload_low": round(reload_low, 10),
        "reload_high": round(reload_high, 10),
        "reload_range_pct": round(reload_range_pct, 3),
        "ema13": round(ema13, 10) if ema13 is not None else None,
        "ema13_hold": bool(ema13_hold),
        "volume_acceleration": round(volume_acceleration, 3),
        "latest_quote_volume": round(latest_quote_volume, 4),
        "baseline_quote_volume_median": round(baseline_median, 4),
        "impulse_open_time": search["open_time"].iloc[impulse_position].isoformat(),
    }


def build_pump_trade_plan(
    df_1h: pd.DataFrame,
    current: float,
    recent_high: Optional[float] = None,
) -> dict[str, Any]:
    """Build a structural watch plan with minimum 4% TP1 and 2R protection."""
    recent_bars = int(CONFIG["PUMP_RELOAD_RECENT_BARS"])
    recent = df_1h.tail(recent_bars)
    trigger = float(recent["high"].max())
    support = float(recent["low"].min())
    atr = calc_atr(df_1h)
    buffer = (atr or current * 0.0025) * CONFIG["PUMP_INVALID_ATR_BUFFER"]
    invalid = support - buffer
    if invalid >= trigger:
        invalid = trigger * (1.0 + CONFIG["SL_ALTCOIN"] / 100.0)

    risk = max(trigger - invalid, trigger * 0.0025)
    minimum_tp1 = trigger * (1.0 + CONFIG["PUMP_TP1_MIN_PCT"] / 100.0)
    rr_tp1 = trigger + risk * CONFIG["PUMP_MIN_RR"]
    tp1 = max(minimum_tp1, rr_tp1)
    if recent_high is not None and recent_high > trigger:
        tp1 = min(tp1, recent_high) if recent_high >= minimum_tp1 else tp1
    tp2 = max(tp1 * 1.04, trigger + risk * 3.0)
    tp3 = max(tp2 * 1.04, trigger + risk * 4.0)

    zone = CONFIG["PUMP_TRIGGER_ZONE_PCT"] / 100.0
    entry_zone = [trigger * (1.0 - zone), trigger * (1.0 + zone)]
    chase_pct = (current / trigger - 1.0) * 100.0 if trigger > 0 else 999.0
    if current < entry_zone[0]:
        status = "WAIT_TRIGGER"
    elif current <= entry_zone[1]:
        status = "READY_CANDIDATE"
    else:
        status = "AVOID_CHASE"
    risk_pct = (trigger - invalid) / trigger * 100.0 if trigger > invalid else 0.0
    tp1_pct = (tp1 / trigger - 1.0) * 100.0 if trigger > 0 else 0.0
    rr = tp1_pct / risk_pct if risk_pct > 0 else 0.0
    return {
        "status": status,
        "entry_reference": round(trigger, 10),
        "entry_zone": [round(value, 10) for value in entry_zone],
        "invalid_below": round(invalid, 10),
        "targets": [
            {"price": round(tp1, 10), "source": "MIN_4PCT_OR_2R"},
            {"price": round(tp2, 10), "source": "STRUCTURAL_EXTENSION_3R"},
            {"price": round(tp3, 10), "source": "STRUCTURAL_EXTENSION_4R"},
        ],
        "risk_pct": round(risk_pct, 3),
        "tp1_pct": round(tp1_pct, 3),
        "rr": round(rr, 3),
        "chase_pct": round(chase_pct, 3),
        "anti_chase_pass": status != "AVOID_CHASE",
        "complete": invalid < trigger < tp1,
    }


def detect_range_compression(df: pd.DataFrame, n: int = 8) -> tuple[bool, float]:
    if len(df) < n * 2:
        return False, 1.0
    ranges = (df["high"] - df["low"]).to_numpy(dtype=float)
    recent = float(np.mean(ranges[-n:]))
    older = float(np.mean(ranges[-2 * n:-n]))
    ratio = recent / older if older > 0 else 1.0
    return ratio < 0.7, round(ratio, 3)


def resolve_first_event(
    future: pd.DataFrame,
    stop_price: float,
    target_price: float,
) -> dict[str, Any]:
    """Resolve first closed-candle intrabar touch; ties are ambiguous."""
    for _, row in future.iterrows():
        stop_hit = float(row["low"]) <= stop_price
        target_hit = float(row["high"]) >= target_price
        if stop_hit and target_hit:
            return {"outcome": "AMBIGUOUS_SAME_CANDLE", "time": row["close_time"].isoformat()}
        if stop_hit:
            return {"outcome": "STOP_FIRST", "time": row["close_time"].isoformat()}
        if target_hit:
            return {"outcome": "TARGET_FIRST", "time": row["close_time"].isoformat()}
    return {"outcome": "NO_EVENT", "time": None}



def resolve_watch_plan(
    future: pd.DataFrame,
    entry_price: float,
    stop_price: float,
    target_price: float,
) -> dict[str, Any]:
    """Resolve watchlist plan conservatively after entry trigger."""
    filled_at = None
    for _, row in future.iterrows():
        high = float(row["high"])
        low = float(row["low"])
        close_time = row["close_time"].isoformat()
        if filled_at is None:
            invalid_hit = low <= stop_price
            entry_hit = high >= entry_price
            if invalid_hit and not entry_hit:
                return {
                    "outcome": "INVALID_BEFORE_FILL",
                    "entry_time": None,
                    "event_time": close_time,
                    "invalidated_at": close_time,
                }
            if invalid_hit and entry_hit:
                return {
                    "outcome": "AMBIGUOUS_ENTRY_INVALID_SAME_CANDLE",
                    "entry_time": close_time,
                    "event_time": close_time,
                }
            if not entry_hit:
                continue
            if high >= target_price:
                return {
                    "outcome": "AMBIGUOUS_ENTRY_EVENT_SAME_CANDLE",
                    "entry_time": close_time,
                    "event_time": close_time,
                }
            filled_at = close_time
            continue
        stop_hit = low <= stop_price
        target_hit = high >= target_price
        if stop_hit and target_hit:
            return {"outcome": "AMBIGUOUS_SAME_CANDLE", "entry_time": filled_at, "event_time": close_time}
        if stop_hit:
            return {"outcome": "STOP_FIRST", "entry_time": filled_at, "event_time": close_time}
        if target_hit:
            return {"outcome": "TARGET_FIRST", "entry_time": filled_at, "event_time": close_time}
    if filled_at is None:
        return {"outcome": "NO_FILL", "entry_time": None, "event_time": None}
    return {"outcome": "FILLED_NO_EVENT", "entry_time": filled_at, "event_time": None}



def resolve_trade_sequence(
    trades: pd.DataFrame,
    entry_price: float,
    stop_price: float,
    target_price: float,
    already_filled: bool = False,
    initial_entry_time: Optional[str] = None,
) -> dict[str, Any]:
    """Resolve entry/stop/target using ordered public aggregate trades."""
    filled = bool(already_filled)
    entry_time = initial_entry_time

    for _, trade in trades.sort_values(["time", "agg_id"]).iterrows():
        price = float(trade["price"])
        event_time = trade["time"].isoformat()

        if not filled:
            if price <= stop_price:
                return {
                    "outcome": "INVALID_BEFORE_FILL",
                    "entry_time": None,
                    "event_time": event_time,
                    "invalidated_at": event_time,
                }
            if price < entry_price:
                continue
            filled = True
            entry_time = event_time
            if price >= target_price:
                return {
                    "outcome": "TARGET_FIRST",
                    "entry_time": entry_time,
                    "event_time": event_time,
                }
            continue

        if price <= stop_price:
            return {
                "outcome": "STOP_FIRST",
                "entry_time": entry_time,
                "event_time": event_time,
            }
        if price >= target_price:
            return {
                "outcome": "TARGET_FIRST",
                "entry_time": entry_time,
                "event_time": event_time,
            }

    if not filled:
        return {"outcome": "NO_FILL", "entry_time": None, "event_time": None}
    return {
        "outcome": "FILLED_NO_EVENT",
        "entry_time": entry_time,
        "event_time": None,
    }
