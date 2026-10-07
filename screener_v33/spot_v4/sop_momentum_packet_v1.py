from __future__ import annotations

"""Causal RSI/MACD multi-timeframe evidence for SOP Analysis Data Packet V2."""

from datetime import UTC, datetime
import math
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_SOP_MOMENTUM_PACKET_V1"
SCHEMA_VERSION = "1.0.0"
TIMEFRAME_MAP = {
    "1d": "D1",
    "12h": "12H",
    "8h": "8H",
    "6h": "6H",
    "4h": "4H",
    "1h": "1H",
    "15m": "15M",
    "5m": "5M",
}
REQUIRED_TFS = tuple(TIMEFRAME_MAP.values())
MIN_MACD_BARS = 35
MINIMAL_FIELDS = (
    "rsi14",
    "rsi_slope",
    "macd_line",
    "macd_signal",
    "macd_histogram",
    "macd_histogram_prev",
    "macd_histogram_slope",
    "macd_zero_line_state",
    "candle_closed",
)


def _decision_ms(value: Any) -> int:
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("SOP_MOMENTUM_DECISION_AT_NAIVE")
    return int(dt.astimezone(UTC).timestamp() * 1000)


def _iso_ms(value: Any) -> str | None:
    try:
        ms = int(value)
    except (TypeError, ValueError):
        return None
    return datetime.fromtimestamp(ms / 1000.0, tz=UTC).isoformat().replace("+00:00", "Z")


def _ema_series(values: Sequence[float], period: int) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    out = [float(values[0])]
    for value in values[1:]:
        out.append(float(value) * alpha + out[-1] * (1.0 - alpha))
    return out


def _rsi14(values: Sequence[float], period: int = 14) -> float | None:
    if len(values) < period + 1:
        return None
    gains = 0.0
    losses = 0.0
    for idx in range(len(values) - period, len(values)):
        delta = float(values[idx]) - float(values[idx - 1])
        if delta >= 0:
            gains += delta
        else:
            losses -= delta
    if losses == 0:
        return 100.0
    avg_gain = gains / period
    avg_loss = losses / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def _macd(values: Sequence[float]) -> dict[str, float] | None:
    if len(values) < MIN_MACD_BARS:
        return None
    ema12 = _ema_series(values, 12)
    ema26 = _ema_series(values, 26)
    line = [a - b for a, b in zip(ema12, ema26)]
    signal = _ema_series(line, 9)
    hist = [a - b for a, b in zip(line, signal)]
    if len(hist) < 2:
        return None
    return {
        "macd_line": float(line[-1]),
        "macd_signal": float(signal[-1]),
        "macd_histogram": float(hist[-1]),
        "macd_histogram_prev": float(hist[-2]),
        "macd_histogram_slope": float(hist[-1] - hist[-2]),
    }


def _zero_state(value: float | None) -> str:
    if value is None:
        return "UNAVAILABLE"
    if value > 0:
        return "ABOVE_ZERO"
    if value < 0:
        return "BELOW_ZERO"
    return "AT_ZERO"


def build_timeframe_momentum(
    bars: Sequence[Mapping[str, Any]],
    *,
    decision_at: Any,
) -> dict[str, Any]:
    cutoff = _decision_ms(decision_at)
    ordered = sorted(
        [dict(row) for row in bars if isinstance(row, Mapping)],
        key=lambda row: int(row.get("close_time") or 0),
    )
    closed = [
        row for row in ordered
        if row.get("close_time") is not None and int(row["close_time"]) <= cutoff
    ]
    live = [
        row for row in ordered
        if row.get("close_time") is not None and int(row["close_time"]) > cutoff
    ]
    if not closed:
        return {
            "status": "UNAVAILABLE",
            **{field: None for field in MINIMAL_FIELDS if field != "candle_closed"},
            "candle_closed": False,
            "closed_bar_count": 0,
            "live_candle_present": bool(live),
            "source_event_at": None,
            "authority": "CLOSED_CANDLE_ONLY",
        }

    closes = [float(row["close"]) for row in closed if row.get("close") is not None]
    rsi = _rsi14(closes)
    rsi_prev = _rsi14(closes[:-1])
    macd = _macd(closes)
    complete = rsi is not None and rsi_prev is not None and macd is not None
    payload = {
        "status": "COMPLETE" if complete else "PARTIAL",
        "rsi14": rsi,
        "rsi_slope": (
            float(rsi - rsi_prev)
            if rsi is not None and rsi_prev is not None
            else None
        ),
        "macd_line": macd["macd_line"] if macd else None,
        "macd_signal": macd["macd_signal"] if macd else None,
        "macd_histogram": macd["macd_histogram"] if macd else None,
        "macd_histogram_prev": macd["macd_histogram_prev"] if macd else None,
        "macd_histogram_slope": macd["macd_histogram_slope"] if macd else None,
        "macd_zero_line_state": _zero_state(macd["macd_line"] if macd else None),
        "candle_closed": True,
        "closed_bar_count": len(closed),
        "live_candle_present": bool(live),
        "source_event_at": _iso_ms(closed[-1].get("close_time")),
        "authority": "CLOSED_CANDLE_ONLY",
        "provisional_live_candle_ignored_for_authority": bool(live),
        "calculation": {
            "rsi": "RSI14",
            "macd": "EMA12-EMA26",
            "signal": "EMA9(MACD)",
            "histogram": "MACD-SIGNAL",
        },
    }
    return payload


def build_momentum_packet(
    bars_by_interval: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    decision_at: Any,
) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for interval, label in TIMEFRAME_MAP.items():
        rows[label] = build_timeframe_momentum(
            bars_by_interval.get(interval, ()),
            decision_at=decision_at,
        )
    complete = all(
        rows[tf].get("status") == "COMPLETE"
        and rows[tf].get("candle_closed") is True
        for tf in REQUIRED_TFS
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "COMPLETE" if complete else "MOMENTUM_DATA_PARTIAL",
        "required_order": list(REQUIRED_TFS),
        "timeframes": rows,
        "closed_candle_authority": True,
        "live_candle_role": "PROVISIONAL_DEVELOPING_ONLY",
        "all_timeframes_must_agree": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def validate_momentum_packet(packet: Mapping[str, Any]) -> None:
    if packet.get("model") != MODEL:
        raise ValueError("SOP_MOMENTUM_MODEL_INVALID")
    if packet.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("SOP_MOMENTUM_SCHEMA_INVALID")
    if packet.get("required_order") != list(REQUIRED_TFS):
        raise ValueError("SOP_MOMENTUM_TF_ORDER_INVALID")
    if packet.get("closed_candle_authority") is not True:
        raise ValueError("SOP_MOMENTUM_CLOSED_CANDLE_AUTHORITY_INVALID")
    if packet.get("all_timeframes_must_agree") is not False:
        raise ValueError("SOP_MOMENTUM_ALL_GREEN_RULE_FORBIDDEN")
    rows = packet.get("timeframes")
    if not isinstance(rows, Mapping):
        raise ValueError("SOP_MOMENTUM_TIMEFRAMES_INVALID")
    for tf in REQUIRED_TFS:
        row = rows.get(tf)
        if not isinstance(row, Mapping):
            raise ValueError(f"SOP_MOMENTUM_TF_MISSING:{tf}")
        for field in MINIMAL_FIELDS:
            if field not in row:
                raise ValueError(f"SOP_MOMENTUM_FIELD_MISSING:{tf}:{field}")
        if row.get("status") == "COMPLETE" and row.get("candle_closed") is not True:
            raise ValueError(f"SOP_MOMENTUM_COMPLETE_REQUIRES_CLOSED_CANDLE:{tf}")


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "REQUIRED_TFS",
    "MINIMAL_FIELDS",
    "build_timeframe_momentum",
    "build_momentum_packet",
    "validate_momentum_packet",
]
