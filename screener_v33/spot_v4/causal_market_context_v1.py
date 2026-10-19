from __future__ import annotations

"""Source-neutral point-in-time market context for BOTTRADE-SPOT.

This module captures BTC, USDT.D and coin-vs-BTC relative-strength telemetry
for one immutable decision identity. Market data is always queried as-of the
decision timestamp, and USDT.D history is filtered to samples at or before the
same boundary. It has no strategy, READY, entry, qualification, Telegram or
execution authority.
"""

from datetime import UTC, datetime, timedelta
import json
import math
import statistics
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_CAUSAL_MARKET_CONTEXT_V1"
SCHEMA_VERSION = "1.3.0"
EXECUTION_EFFECT = "NONE"
USDTD_MAX_SAMPLE_AGE_MIN = 15.0
USDTD_DELTA_LOOKBACKS_MIN = (5, 15, 60, 240, 1440)
USDTD_FRAME_THRESHOLDS_REL_PCT = {"5m": 0.015, "15m": 0.015, "1h": 0.015, "4h": 0.025, "1d": 0.04}
USDTD_FRAME_MAX_LOOKBACK_DRIFT_MIN = 10.0
SUPPORTED_SOURCE_IDENTITIES = frozenset({"detection_id", "generation_id"})


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: Any) -> str:
    dt = _parse_dt(value)
    if dt is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return dt.isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _pct(now: float | None, then: float | None) -> float | None:
    if now is None or then in (None, 0):
        return None
    return (now / then - 1.0) * 100.0


def _ema(values: list[float], period: int = 13) -> float | None:
    if not values:
        return None
    alpha = 2.0 / (period + 1.0)
    result = values[0]
    for value in values[1:]:
        result = alpha * value + (1.0 - alpha) * result
    return result


def _horizon_return(closes: list[float], bars: int) -> float | None:
    if len(closes) < bars + 1:
        return None
    return _pct(closes[-1], closes[-(bars + 1)])


def _frame_values(frame: Any, column: str) -> list[float]:
    if frame is None or getattr(frame, "empty", True):
        return []
    return [float(value) for value in frame[column].tolist()]


def _latest_close_time(frame: Any) -> str | None:
    if frame is None or getattr(frame, "empty", True):
        return None
    value = frame["close_time"].iloc[-1]
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    return _iso(value)


def _verified_closed_15m_return_24h(frame: Any, decision_at: datetime) -> float | None:
    """24h = 96 * 15m, strictly contiguous CLOSED exchange candles.

    Never compress a missing interval into a 24h return or use an unclosed bar.
    """
    import pandas as pd

    if frame is None or getattr(frame, 'empty', True) or len(frame) < 97:
        return None
    if not {'close', 'close_time'}.issubset(frame.columns):
        return None
    tail = frame.tail(97)
    closes = pd.to_numeric(tail['close'], errors='coerce')
    times = pd.to_datetime(tail['close_time'], errors='coerce', utc=True)
    if closes.isna().any() or times.isna().any():
        return None
    if not all(math.isfinite(float(price)) and float(price) > 0 for price in closes):
        return None
    if not (times.diff().iloc[1:] == pd.Timedelta(minutes=15)).all():
        return None
    last = times.iloc[-1]
    as_of = pd.Timestamp(decision_at).tz_convert('UTC')
    if last > as_of or as_of - last > pd.Timedelta(minutes=15, seconds=1):
        return None
    return _pct(float(closes.iloc[-1]), float(closes.iloc[0]))


def market_features(client: Any, symbol: str, decision_at: datetime) -> dict[str, Any]:
    """Build point-in-time coin/BTC features from closed Spot candles only."""

    import pandas as pd

    as_of = pd.Timestamp(decision_at)
    frame5 = client.get_klines(str(symbol).upper(), "5m", 100, as_of=as_of)
    frame15 = client.get_klines(str(symbol).upper(), "15m", 120, as_of=as_of)

    closes5 = _frame_values(frame5, "close")
    highs5 = _frame_values(frame5, "high")
    closes15 = _frame_values(frame15, "close")

    latest5 = closes5[-1] if closes5 else None
    latest15 = closes15[-1] if closes15 else None
    ema5 = _ema(closes5[-60:], 13)
    ema15 = _ema(closes15[-40:], 13)
    high1h = max(highs5[-12:]) if len(highs5) >= 12 else None
    high4h = max(highs5[-48:]) if len(highs5) >= 48 else None

    return {
        "symbol": str(symbol).upper(),
        "closed_bar_cutoff_at": _latest_close_time(frame5),
        "latest_closed_5m_price": latest5,
        "ret_5m_pct": _horizon_return(closes5, 1),
        "ret_15m_pct": _horizon_return(closes5, 3),
        "ret_15m_prev_pct": _horizon_return(closes5[:-1], 3),
        "ret_1h_pct": _horizon_return(closes5, 12),
        "ret_1h_prev_pct": _horizon_return(closes5[:-1], 12),
        "ret_4h_pct": _horizon_return(closes5, 48),
        "ret_4h_prev_pct": _horizon_return(closes5[:-1], 48),
        "ret_24h_pct": _verified_closed_15m_return_24h(frame15, decision_at),
        "vs_ema13_5m_pct": _pct(latest5, ema5),
        "vs_ema13_15m_pct": _pct(latest15, ema15),
        "from_1h_high_pct": _pct(latest5, high1h),
        "from_4h_high_pct": _pct(latest5, high4h),
        "bars_5m": len(closes5),
        "bars_15m": len(closes15),
    }


def btc_context(client: Any, decision_at: datetime) -> dict[str, Any]:
    base = market_features(client, "BTCUSDT", decision_at)

    import pandas as pd

    volatility_frame = client.get_klines(
        "BTCUSDT", "5m", 30, as_of=pd.Timestamp(decision_at)
    )
    volatility_closes = _frame_values(volatility_frame, "close")
    one_bar_returns = [
        _pct(volatility_closes[index], volatility_closes[index - 1])
        for index in range(1, len(volatility_closes))
    ]
    last12_returns = [value for value in one_bar_returns[-12:] if value is not None]
    volatility_1h = (
        statistics.pstdev(last12_returns)
        if len(last12_returns) >= 12
        else None
    )

    r5 = _float(base.get("ret_5m_pct"))
    r1 = _float(base.get("ret_1h_pct"))
    r4 = _float(base.get("ret_4h_pct"))
    from1 = _float(base.get("from_1h_high_pct"))
    e5 = _float(base.get("vs_ema13_5m_pct"))

    # Keep the existing descriptive Macro Context V1 classification semantics.
    if r1 is None or r4 is None or from1 is None:
        stress = "INSUFFICIENT"
    elif r1 <= -1.5 or r4 <= -3.0 or from1 <= -2.0:
        stress = "STRESS"
    elif r1 <= -0.5 or r4 <= -1.5:
        stress = "WEAK"
    elif r1 >= 0.5 and r4 >= 0.0 and (e5 is None or e5 >= 0.0):
        stress = "STRONG"
    else:
        stress = "NEUTRAL"

    complete = all(
        base.get(key) is not None
        for key in (
            "ret_5m_pct",
            "ret_15m_pct",
            "ret_1h_pct",
            "ret_4h_pct",
            "vs_ema13_5m_pct",
            "from_1h_high_pct",
            "from_4h_high_pct",
        )
    ) and volatility_1h is not None
    return {
        "btc_ret_5m_pct": r5,
        "btc_ret_15m_pct": base.get("ret_15m_pct"),
        "btc_ret_15m_prev_pct": base.get("ret_15m_prev_pct"),
        "btc_ret_1h_pct": r1,
        "btc_ret_1h_prev_pct": base.get("ret_1h_prev_pct"),
        "btc_ret_4h_pct": r4,
        "btc_ret_4h_prev_pct": base.get("ret_4h_prev_pct"),
        "btc_ret_24h_pct": base.get("ret_24h_pct"),
        "btc_vs_ema13_5m_pct": e5,
        "btc_vs_ema13_15m_pct": base.get("vs_ema13_15m_pct"),
        "btc_from_1h_high_pct": from1,
        "btc_from_4h_high_pct": base.get("from_4h_high_pct"),
        "btc_volatility_1h_pct": volatility_1h,
        "btc_stress_state": stress,
        "btc_closed_bar_cutoff_at": base.get("closed_bar_cutoff_at"),
        "btc_context_complete": complete,
    }


def relative_strength(
    client: Any,
    symbol: str,
    decision_at: datetime,
    btc: Mapping[str, Any],
) -> dict[str, Any]:
    coin = market_features(client, symbol, decision_at)
    result: dict[str, Any] = {
        "coin_ret_5m_pct": coin.get("ret_5m_pct"),
        "coin_ret_15m_pct": coin.get("ret_15m_pct"),
        "coin_ret_1h_pct": coin.get("ret_1h_pct"),
        "coin_ret_4h_pct": coin.get("ret_4h_pct"),
        "coin_ret_4h_prev_pct": coin.get("ret_4h_prev_pct"),
        "coin_ret_24h_pct": coin.get("ret_24h_pct"),
        "coin_closed_bar_cutoff_at": coin.get("closed_bar_cutoff_at"),
    }
    for label, coin_key, btc_key in (
        ("5m", "ret_5m_pct", "btc_ret_5m_pct"),
        ("15m", "ret_15m_pct", "btc_ret_15m_pct"),
        ("1h", "ret_1h_pct", "btc_ret_1h_pct"),
        ("4h", "ret_4h_pct", "btc_ret_4h_pct"),
        ("24h", "ret_24h_pct", "btc_ret_24h_pct"),
    ):
        coin_return = _float(coin.get(coin_key))
        btc_return = _float(btc.get(btc_key))
        result[f"coin_vs_btc_{label}_pct_points"] = (
            coin_return - btc_return
            if coin_return is not None and btc_return is not None
            else None
        )
    for label in ("15m", "1h", "4h"):
        current = _float(result.get(f"coin_vs_btc_{label}_pct_points"))
        coin_prev = _float(coin.get(f"ret_{label}_prev_pct"))
        btc_prev = _float(btc.get(f"btc_ret_{label}_prev_pct"))
        previous = (
            coin_prev - btc_prev
            if coin_prev is not None and btc_prev is not None
            else None
        )
        result[f"coin_vs_btc_{label}_prev_pct_points"] = previous
        result[f"rs_slope_{label}_pp"] = (
            current - previous
            if current is not None and previous is not None
            else None
        )

    result["relative_strength_complete"] = all(
        result.get(key) is not None
        for key in (
            "coin_vs_btc_5m_pct_points",
            "coin_vs_btc_15m_pct_points",
            "coin_vs_btc_1h_pct_points",
            "coin_vs_btc_4h_pct_points",
        )
    )
    result["relative_strength_multi_horizon_complete"] = all(
        result.get(key) is not None
        for key in (
            "coin_vs_btc_15m_pct_points",
            "coin_vs_btc_1h_pct_points",
            "coin_vs_btc_4h_pct_points",
            "coin_vs_btc_24h_pct_points",
            "rs_slope_15m_pp",
            "rs_slope_1h_pp",
            "rs_slope_4h_pp",
        )
    )
    return result


def load_usdt_history(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                observed = _parse_dt(item.get("observed_at"))
                dominance = _float(item.get("usdt_d_pct"))
                if observed is None or dominance is None:
                    continue
                row = dict(item)
                row["_observed_dt"] = observed
                rows.append(row)
    except FileNotFoundError:
        return []
    rows.sort(key=lambda item: item["_observed_dt"])
    return rows


def _usdt_frame_key(minutes: int) -> str:
    return {
        5: "5m",
        15: "15m",
        60: "1h",
        240: "4h",
        1440: "1d",
    }[int(minutes)]


def _usdt_frame(
    *,
    latest: Mapping[str, Any],
    old: Mapping[str, Any] | None,
    minutes: int,
) -> dict[str, Any]:
    key = _usdt_frame_key(minutes)
    current = _float(latest.get("usdt_d_pct"))
    current_ema = _float(latest.get("usdt_d_pct_ema"))
    if old is None:
        return {
            "ready": False,
            "trend": "UNKNOWN",
            "change_pct": None,
            "delta_pct_points": None,
            "delta_ema_pct_points": None,
            "actual_lookback_min": None,
        }

    actual_lookback_min = (
        latest["_observed_dt"] - old["_observed_dt"]
    ).total_seconds() / 60.0
    continuity_ok = bool(
        actual_lookback_min
        <= float(minutes) + USDTD_FRAME_MAX_LOOKBACK_DRIFT_MIN
    )

    old_value = _float(old.get("usdt_d_pct"))
    old_ema = _float(old.get("usdt_d_pct_ema"))
    relative_change = _pct(current, old_value) if continuity_ok else None
    delta = (
        current - old_value
        if continuity_ok and current is not None and old_value is not None
        else None
    )
    delta_ema = (
        current_ema - old_ema
        if continuity_ok and current_ema is not None and old_ema is not None
        else None
    )
    threshold = USDTD_FRAME_THRESHOLDS_REL_PCT[key]
    trend = (
        "UP"
        if relative_change is not None and relative_change > threshold
        else "DOWN"
        if relative_change is not None and relative_change < -threshold
        else "FLAT"
        if relative_change is not None
        else "UNKNOWN"
    )
    return {
        "ready": bool(relative_change is not None),
        "trend": trend,
        "change_pct": relative_change,
        "delta_pct_points": delta,
        "delta_ema_pct_points": delta_ema,
        "actual_lookback_min": actual_lookback_min,
        "continuity_ok": continuity_ok,
        "max_lookback_drift_min": USDTD_FRAME_MAX_LOOKBACK_DRIFT_MIN,
    }


def _usdt_transition(frames: Mapping[str, Mapping[str, Any]]) -> str:
    f5 = frames.get("5m") or {}
    f15 = frames.get("15m") or {}
    f1h = frames.get("1h") or {}

    if f15.get("ready") and f1h.get("ready"):
        a, b = f15.get("trend"), f1h.get("trend")
        if a == b == "UP":
            return "CONFIRMED_UP"
        if a == b == "DOWN":
            return "CONFIRMED_DOWN"
        if a != "UNKNOWN" and b != "UNKNOWN":
            return "MIXED_TRANSITION"

    if f5.get("ready") and f15.get("ready"):
        a, b = f5.get("trend"), f15.get("trend")
        if a == b == "UP":
            return "EARLY_UP"
        if a == b == "DOWN":
            return "EARLY_DOWN"
        if a == b == "FLAT":
            return "EARLY_FLAT"
        return "MIXED_TRANSITION"

    if f5.get("ready"):
        trend = str(f5.get("trend") or "UNKNOWN")
        return {
            "UP": "EARLY_UP",
            "DOWN": "EARLY_DOWN",
            "FLAT": "EARLY_FLAT",
        }.get(trend, "IMMATURE")
    return "IMMATURE"


def usdt_context_at(history: list[dict[str, Any]], decision_at: datetime) -> dict[str, Any]:
    prior = [row for row in history if row["_observed_dt"] <= decision_at]
    if not prior:
        return {
            "usdt_d_available": False,
            "usdt_d_context_complete": False,
            "usdt_d_unavailable_reason": "NO_CAUSAL_SAMPLE_AT_OR_BEFORE_DECISION",
            "usdt_d_riskoff": None,
            "usdt_d_riskoff_policy": "NOT_APPLIED_TELEMETRY_ONLY_V1",
            "usdt_d_frames": {},
            "usdt_d_ready_timeframes": [],
            "usdt_d_maturity": "UNAVAILABLE",
            "usdt_d_transition_state": "IMMATURE",
        }

    latest = prior[-1]
    age_min = (decision_at - latest["_observed_dt"]).total_seconds() / 60.0
    if age_min > USDTD_MAX_SAMPLE_AGE_MIN:
        return {
            "usdt_d_available": False,
            "usdt_d_context_complete": False,
            "usdt_d_unavailable_reason": "CAUSAL_SAMPLE_STALE",
            "usdt_d_sample_at": _iso(latest["_observed_dt"]),
            "usdt_d_sample_age_at_decision_min": age_min,
            "usdt_d_riskoff": None,
            "usdt_d_riskoff_policy": "NOT_APPLIED_TELEMETRY_ONLY_V1",
            "usdt_d_frames": {},
            "usdt_d_ready_timeframes": [],
            "usdt_d_maturity": "EXPIRED",
            "usdt_d_transition_state": "IMMATURE",
            "usdt_d_freshness": "EXPIRED",
        }

    context: dict[str, Any] = {
        "usdt_d_available": True,
        "usdt_d_pct": _float(latest.get("usdt_d_pct")),
        "usdt_d_pct_ema": _float(latest.get("usdt_d_pct_ema")),
        "usdt_d_sample_at": _iso(latest["_observed_dt"]),
        "usdt_d_sample_age_at_decision_min": age_min,
        "usdt_d_source": latest.get("source"),
        "usdt_d_provider": latest.get("provider"),
        "usdt_d_source_mode": latest.get("source_mode"),
        "usdt_d_credential_mode": latest.get("credential_mode"),
        "usdt_d_refresh_owner": latest.get("refresh_owner"),
        "usdt_d_riskoff": None,
        "usdt_d_riskoff_policy": "NOT_APPLIED_TELEMETRY_ONLY_V1",
        "usdt_d_freshness": "FRESH",
    }

    frames: dict[str, dict[str, Any]] = {}
    for minutes in USDTD_DELTA_LOOKBACKS_MIN:
        key = _usdt_frame_key(minutes)
        target = decision_at - timedelta(minutes=minutes)
        candidates = [row for row in prior if row["_observed_dt"] <= target]
        old = candidates[-1] if candidates else None
        frame = _usdt_frame(latest=latest, old=old, minutes=minutes)
        frames[key] = frame

        context[f"usdt_d_delta_{key}_pct_points"] = frame["delta_pct_points"]
        context[f"usdt_d_delta_ema_{key}_pct_points"] = frame["delta_ema_pct_points"]
        context[f"usdt_d_delta_{key}_actual_lookback_min"] = frame["actual_lookback_min"]

    ready_timeframes = [
        key for key in ("5m", "15m", "1h", "4h", "1d")
        if bool(frames.get(key, {}).get("ready"))
    ]
    context["usdt_d_frames"] = frames
    context["usdt_d_ready_timeframes"] = ready_timeframes
    context["usdt_d_history_span_min"] = (
        latest["_observed_dt"] - prior[0]["_observed_dt"]
    ).total_seconds() / 60.0
    context["usdt_d_maturity"] = (
        "FULL"
        if len(ready_timeframes) == 5
        else "PARTIAL"
        if ready_timeframes
        else "IMMATURE"
    )
    context["usdt_d_transition_state"] = _usdt_transition(frames)

    context["usdt_d_delta"] = context.get("usdt_d_delta_1h_pct_points")
    context["usdt_d_delta_ema"] = context.get("usdt_d_delta_ema_1h_pct_points")
    context["usdt_d_context_complete"] = bool(
        context.get("usdt_d_pct") is not None
        and context.get("usdt_d_pct_ema") is not None
        and frames.get("1h", {}).get("ready")
    )
    return context

def macro_regime(btc: Mapping[str, Any], usdt: Mapping[str, Any]) -> str:
    state = btc.get("btc_stress_state")
    if not usdt.get("usdt_d_available"):
        return f"BTC_{state}_USDTD_UNAVAILABLE"
    delta = _float(usdt.get("usdt_d_delta_ema_1h_pct_points"))
    direction = (
        "RISING"
        if delta is not None and delta > 0
        else "FALLING"
        if delta is not None and delta < 0
        else "FLAT_OR_UNKNOWN"
    )
    return f"BTC_{state}_USDTD_{direction}"


def _verify_cutoff(value: Any, decision_at: datetime, field: str) -> None:
    if value in (None, ""):
        return
    stamp = _parse_dt(value)
    if stamp is None:
        raise ValueError(f"CAUSAL_MARKET_CONTEXT_TIMESTAMP_INVALID:{field}")
    if stamp > decision_at:
        raise ValueError(f"CAUSAL_MARKET_CONTEXT_FUTURE_SOURCE:{field}")


def build_causal_market_context(
    *,
    client: Any,
    symbol: str,
    source_identity_type: str,
    source_identity: str,
    decision_at: Any,
    usdt_history_path: Path,
    captured_at: Any | None = None,
) -> dict[str, Any]:
    """Capture one immutable, source-neutral market context at decision time."""

    identity_type = str(source_identity_type or "").strip()
    identity = str(source_identity or "").strip()
    if identity_type not in SUPPORTED_SOURCE_IDENTITIES:
        raise ValueError(f"CAUSAL_MARKET_CONTEXT_IDENTITY_TYPE_INVALID:{identity_type}")
    if not identity:
        raise ValueError("CAUSAL_MARKET_CONTEXT_SOURCE_IDENTITY_MISSING")

    decision = _parse_dt(decision_at)
    if decision is None:
        raise ValueError("CAUSAL_MARKET_CONTEXT_DECISION_AT_INVALID")
    captured = _parse_dt(captured_at) if captured_at is not None else datetime.now(UTC)
    if captured is None:
        raise ValueError("CAUSAL_MARKET_CONTEXT_CAPTURED_AT_INVALID")

    normalized_symbol = str(symbol or "").upper().strip()
    if not normalized_symbol:
        raise ValueError("CAUSAL_MARKET_CONTEXT_SYMBOL_MISSING")

    btc = btc_context(client, decision)
    strength = relative_strength(client, normalized_symbol, decision, btc)
    usdt = usdt_context_at(load_usdt_history(Path(usdt_history_path)), decision)

    _verify_cutoff(btc.get("btc_closed_bar_cutoff_at"), decision, "btc_closed_bar_cutoff_at")
    _verify_cutoff(
        strength.get("coin_closed_bar_cutoff_at"),
        decision,
        "coin_closed_bar_cutoff_at",
    )
    _verify_cutoff(usdt.get("usdt_d_sample_at"), decision, "usdt_d_sample_at")

    complete = bool(
        btc.get("btc_context_complete")
        and strength.get("relative_strength_complete")
        and usdt.get("usdt_d_context_complete")
    )

    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "authority": "POINT_IN_TIME_TELEMETRY_ONLY",
        "source_identity_type": identity_type,
        "source_identity": identity,
        "detection_id": identity if identity_type == "detection_id" else None,
        "generation_id": identity if identity_type == "generation_id" else None,
        "symbol": normalized_symbol,
        "decision_at": _iso(decision),
        "captured_at": _iso(captured),
        "capture_boundary": "BEFORE_IMMUTABLE_DECISION_SNAPSHOT_FREEZE",
        "market_data_as_of": _iso(decision),
        "retrospective_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "btc": btc,
        "usdt_d": usdt,
        "relative_strength": strength,
        "macro_regime": macro_regime(btc, usdt),
        "context_complete": complete,
        "source_cutoffs": {
            "btc_closed_bar_cutoff_at": btc.get("btc_closed_bar_cutoff_at"),
            "coin_closed_bar_cutoff_at": strength.get("coin_closed_bar_cutoff_at"),
            "usdt_d_sample_at": usdt.get("usdt_d_sample_at"),
        },
        "causal_boundary_verified": True,
    }
    return payload
