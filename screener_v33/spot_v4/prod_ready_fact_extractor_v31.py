from __future__ import annotations

"""Causal fact extraction for the Spot V4 PROD READY V3.1 observer.

The extractor joins an immutable P4F READY snapshot to the exact current
``generation_id`` checkpoint, then reconstructs V3-compatible market facts
only from candles whose close time is strictly earlier than ``trigger_at``.
Outcome, settlement, MFE/MAE, and future bars are never read.
"""

from datetime import datetime
import json
import math
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import urlencode
from urllib.request import urlopen

MODEL = "SPOT_V4_PROD_READY_FACT_EXTRACTOR_V31"
SCHEMA_VERSION = "1.2.0"
MARKET_SOURCE = "BINANCE_SPOT_PUBLIC_KLINES"


class FactExtractionError(RuntimeError):
    pass


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _parse_timestamp(value: Any) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise FactExtractionError("TRIGGER_TIMESTAMP_MISSING")
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise FactExtractionError("TRIGGER_TIMESTAMP_INVALID") from exc


def _fetch_klines(symbol: str, interval: str, end_ms: int, limit: int = 220) -> list[list[Any]]:
    query = urlencode(
        {"symbol": str(symbol).upper(), "interval": interval, "endTime": int(end_ms), "limit": int(limit)}
    )
    url = f"https://api.binance.com/api/v3/klines?{query}"
    try:
        with urlopen(url, timeout=12) as response:  # nosec B310 - fixed Binance HTTPS endpoint
            payload = json.load(response)
    except Exception as exc:
        raise FactExtractionError(f"MARKET_FETCH_FAILED:{symbol}:{interval}:{type(exc).__name__}") from exc
    if not isinstance(payload, list):
        raise FactExtractionError(f"MARKET_PAYLOAD_INVALID:{symbol}:{interval}")
    return payload


def _closed_before(rows: Sequence[Sequence[Any]], trigger_ms: int) -> list[Sequence[Any]]:
    output: list[Sequence[Any]] = []
    for row in rows:
        if len(row) < 7:
            continue
        try:
            close_ms = int(row[6])
        except (TypeError, ValueError):
            continue
        if close_ms < trigger_ms:
            output.append(row)
    return output


def _ema_series(values: Sequence[float], period: int = 13) -> list[float]:
    if not values:
        raise FactExtractionError("EMA_SOURCE_EMPTY")
    alpha = 2.0 / (float(period) + 1.0)
    ema = float(values[0])
    output = [ema]
    for value in values[1:]:
        ema = alpha * float(value) + (1.0 - alpha) * ema
        output.append(ema)
    return output


def _ema_hold_above(values: Sequence[float], period: int = 13) -> tuple[int, float]:
    """Match the producer contract: consecutive closed bars with close >= EMA13."""
    ema_values = _ema_series(values, period)
    hold = 0
    for value, ema in zip(reversed(values), reversed(ema_values)):
        if float(value) >= float(ema):
            hold += 1
        else:
            break
    return hold, float(ema_values[-1])


def _return_pct(values: Sequence[float], bars: int) -> float:
    if len(values) <= bars:
        raise FactExtractionError(f"RETURN_HISTORY_INSUFFICIENT:{bars}")
    base = float(values[-1 - bars])
    if base == 0.0:
        raise FactExtractionError("RETURN_BASE_ZERO")
    return (float(values[-1]) / base - 1.0) * 100.0


def _generation_feed(checkpoint: Mapping[str, Any], generation_id: str) -> Mapping[str, Any]:
    terminal = checkpoint.get("terminal_projection")
    terminal = terminal if isinstance(terminal, Mapping) else {}
    feed = terminal.get("latest_feed")
    feed = feed if isinstance(feed, Mapping) else {}
    stage = checkpoint.get("latest_stage")
    stage = stage if isinstance(stage, Mapping) else {}
    candidates = {
        str(stage.get("generation_id") or ""),
        str(terminal.get("generation_id") or ""),
        str(feed.get("generation_id") or ""),
        str(feed.get("rearm_generation_id") or ""),
    }
    if generation_id not in candidates:
        raise FactExtractionError("GENERATION_CHECKPOINT_MISMATCH")
    return feed


def build_prod_ready_facts(
    snapshot: Mapping[str, Any],
    checkpoint: Mapping[str, Any],
    *,
    fetch_klines: Callable[[str, str, int, int], list[list[Any]]] = _fetch_klines,
) -> tuple[dict[str, Any], dict[str, Any]]:
    snapshot_id = str(snapshot.get("snapshot_id") or "")
    symbol = str(snapshot.get("symbol") or "").upper()
    generation_id = str(snapshot.get("generation_id") or "")
    if not snapshot_id or not symbol or not generation_id:
        raise FactExtractionError("SNAPSHOT_IDENTITY_INCOMPLETE")

    trigger_at = _parse_timestamp(snapshot.get("trigger_at"))
    trigger_ms = int(trigger_at.timestamp() * 1000)
    entry_reference = _float(snapshot.get("entry_reference"))
    if entry_reference is None or entry_reference <= 0.0:
        raise FactExtractionError("ENTRY_REFERENCE_INVALID")

    feed = _generation_feed(checkpoint, generation_id)
    ex_ante = feed.get("ex_ante_features")
    ex_ante = ex_ante if isinstance(ex_ante, Mapping) else {}
    support_source = str(ex_ante.get("support_source") or "").upper() or None

    coin_5m_rows = _closed_before(fetch_klines(symbol, "5m", trigger_ms, 220), trigger_ms)
    coin_15m_rows = _closed_before(fetch_klines(symbol, "15m", trigger_ms, 220), trigger_ms)
    btc_5m_rows = _closed_before(fetch_klines("BTCUSDT", "5m", trigger_ms, 220), trigger_ms)
    if len(coin_5m_rows) < 60 or len(coin_15m_rows) < 60 or len(btc_5m_rows) < 60:
        raise FactExtractionError("CLOSED_BAR_HISTORY_INSUFFICIENT")

    coin_5m_closes = [float(row[4]) for row in coin_5m_rows]
    coin_5m_lows = [float(row[3]) for row in coin_5m_rows]
    coin_15m_closes = [float(row[4]) for row in coin_15m_rows]
    btc_5m_closes = [float(row[4]) for row in btc_5m_rows]

    ema5_hold, ema13_5m = _ema_hold_above(coin_5m_closes, 13)
    ema15_hold, _ = _ema_hold_above(coin_15m_closes, 13)
    higher_low_5m = bool(len(coin_5m_lows) >= 3 and coin_5m_lows[-1] > coin_5m_lows[-2])

    coin_ret_15m = _return_pct(coin_5m_closes, 3)
    coin_ret_1h = _return_pct(coin_5m_closes, 12)
    coin_ret_4h = _return_pct(coin_5m_closes, 48)
    btc_ret_15m = _return_pct(btc_5m_closes, 3)
    btc_ret_1h = _return_pct(btc_5m_closes, 12)
    btc_ret_4h = _return_pct(btc_5m_closes, 48)

    prev1h_high = max(float(row[2]) for row in coin_5m_rows[-12:])
    prev4h_high = max(float(row[2]) for row in coin_5m_rows[-48:])

    facts = {
        "detection_id": f"PROD-{snapshot_id}",
        "symbol": symbol,
        "detection_at": snapshot.get("trigger_at"),
        "observer_detection_age_min": 0.0,
        # P4F does not freeze the pre-READY checkpoint displacement. Historical
        # 145-signal sensitivity showed zero profile changes when canonicalized to zero.
        "fill_move_pct": 0.0,
        "ema5_hold": ema5_hold,
        "ema15_hold": ema15_hold,
        "higher_low_5m": higher_low_5m,
        "above_ema13_5m": coin_5m_closes[-1] >= ema13_5m,
        "dist_ema13_5m_pct": (entry_reference / ema13_5m - 1.0) * 100.0,
        "vs_prev1h_high_pct": (entry_reference / prev1h_high - 1.0) * 100.0,
        "vs_prev4h_high_pct": (entry_reference / prev4h_high - 1.0) * 100.0,
        "macro_available": True,
        "macro_regime": None,
        "btc_stress_state": None,
        "coin_ret_15m_pct": coin_ret_15m,
        "coin_ret_1h_pct": coin_ret_1h,
        "coin_ret_4h_pct": coin_ret_4h,
        "rs_15m_vs_btc_pp": coin_ret_15m - btc_ret_15m,
        "rs_1h_vs_btc_pp": coin_ret_1h - btc_ret_1h,
        "rs_4h_vs_btc_pp": coin_ret_4h - btc_ret_4h,
        "usdt_d_delta_1h_pp": None,
        "usdt_d_delta_4h_pp": None,
    }
    provenance = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "snapshot_id": snapshot_id,
        "generation_id": generation_id,
        "market_source": MARKET_SOURCE,
        "market_fetch_count": 3,
        "bar_cutoff_contract": "CLOSE_TIME_STRICTLY_LT_TRIGGER_AT",
        "coin_5m_closed_bar_cutoff_ms": int(coin_5m_rows[-1][6]),
        "coin_15m_closed_bar_cutoff_ms": int(coin_15m_rows[-1][6]),
        "btc_5m_closed_bar_cutoff_ms": int(btc_5m_rows[-1][6]),
        "ema5_persistence_source": "STRICT_PRE_TRIGGER_BINANCE_5M_PRODUCER_PARITY",
        "ema15_persistence_source": "STRICT_PRE_TRIGGER_BINANCE_15M_PRODUCER_PARITY",
        "higher_low_source": "STRICT_PRE_TRIGGER_BINANCE_5M_LAST_TWO_LOWS",
        "fill_move_source": "PROD_READY_ADAPTER_CANONICAL_ZERO_PROFILE_PARITY_VALIDATED_145",
        "checkpoint_join": "EXACT_GENERATION_ID",
        "checkpoint_support_source": support_source,
        "outcome_read": False,
    }
    return facts, provenance


__all__ = [
    "FactExtractionError",
    "MARKET_SOURCE",
    "MODEL",
    "SCHEMA_VERSION",
    "build_prod_ready_facts",
]
