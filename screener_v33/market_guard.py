from __future__ import annotations

from typing import Any, Mapping, Optional

import pandas as pd

from .config import CONFIG, ensure_utc_timestamp


INTERVAL_SECONDS: dict[str, int] = {
    "1s": 1,
    "1m": 60,
    "3m": 180,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "2h": 7200,
    "4h": 14_400,
    "6h": 21_600,
    "8h": 28_800,
    "12h": 43_200,
    "1d": 86_400,
    "3d": 259_200,
    "1w": 604_800,
}


def _float(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _timestamp_from_millis(value: Any) -> Optional[pd.Timestamp]:
    try:
        milliseconds = int(value)
    except (TypeError, ValueError):
        return None
    if milliseconds <= 0:
        return None
    return pd.to_datetime(milliseconds, unit="ms", utc=True)


def interval_max_age_seconds(interval: str) -> float:
    configured = CONFIG.get("LIVE_KLINE_MAX_AGE_SECONDS", {})
    if isinstance(configured, Mapping) and interval in configured:
        return float(configured[interval])
    base = float(INTERVAL_SECONDS.get(interval, 300))
    return max(base * 2.0, 180.0)


def evaluate_live_ticker_guard(
    ticker: Mapping[str, Any],
    *,
    validated_at: pd.Timestamp,
    quote_asset: str = "USDT",
) -> dict[str, Any]:
    """Validate exchange status, executable book, and ticker freshness.

    Production Binance client rows carry ``_market_guard_required=True``.
    Historical/synthetic test payloads without that marker remain explicitly
    non-applicable so historical replay contracts stay deterministic.
    """

    applicable = bool(ticker.get("_market_guard_required", False))
    if not applicable:
        return {
            "applicable": False,
            "passed": True,
            "reason": "UNANNOTATED_OR_HISTORICAL_TICKER",
            "checks": {},
        }

    observed_at = ensure_utc_timestamp(validated_at)
    status = str(
        ticker.get("exchange_status")
        or ticker.get("_exchange_status")
        or "UNKNOWN"
    ).upper()
    spot_allowed = bool(
        ticker.get("is_spot_trading_allowed", False)
        or ticker.get("_is_spot_trading_allowed", False)
    )
    actual_quote = str(
        ticker.get("quote_asset")
        or ticker.get("_quote_asset")
        or ""
    ).upper()
    order_types_raw = ticker.get("order_types") or ticker.get("_order_types") or []
    order_types = {str(item).upper() for item in order_types_raw}

    bid = _float(ticker.get("bidPrice"))
    ask = _float(ticker.get("askPrice"))
    bid_qty = _float(ticker.get("bidQty"))
    ask_qty = _float(ticker.get("askQty"))

    ticker_close = _timestamp_from_millis(
        ticker.get("closeTime") or ticker.get("ticker_close_time_ms")
    )
    ticker_age_seconds: Optional[float]
    if ticker_close is None:
        ticker_age_seconds = None
    else:
        ticker_age_seconds = (observed_at - ticker_close).total_seconds()

    maximum_age = float(CONFIG.get("LIVE_TICKER_MAX_AGE_SECONDS", 180.0))
    clock_skew_tolerance = float(
        CONFIG.get("LIVE_CLOCK_SKEW_TOLERANCE_SECONDS", 10.0)
    )

    checks = {
        "exchange_status_trading": status == "TRADING",
        "spot_trading_allowed": spot_allowed,
        "quote_asset_match": actual_quote == str(quote_asset).upper(),
        "market_order_supported": "MARKET" in order_types,
        "limit_order_supported": "LIMIT" in order_types,
        "bid_positive": bid > 0,
        "ask_positive": ask > 0,
        "bid_quantity_positive": bid_qty > 0,
        "ask_quantity_positive": ask_qty > 0,
        "book_not_crossed": ask >= bid > 0,
        "ticker_close_time_available": ticker_close is not None,
        "ticker_not_from_future": (
            ticker_age_seconds is not None
            and ticker_age_seconds >= -clock_skew_tolerance
        ),
        "ticker_fresh": (
            ticker_age_seconds is not None
            and ticker_age_seconds <= maximum_age
        ),
    }

    market_status_pass = all(
        checks[name]
        for name in (
            "exchange_status_trading",
            "spot_trading_allowed",
            "quote_asset_match",
            "market_order_supported",
            "limit_order_supported",
        )
    )
    book_executable = all(
        checks[name]
        for name in (
            "bid_positive",
            "ask_positive",
            "bid_quantity_positive",
            "ask_quantity_positive",
            "book_not_crossed",
        )
    )
    ticker_fresh = all(
        checks[name]
        for name in (
            "ticker_close_time_available",
            "ticker_not_from_future",
            "ticker_fresh",
        )
    )

    if not market_status_pass:
        reason = "NON_TRADING_SPOT_MARKET"
        status_code = "NON_TRADING_MARKET"
    elif not book_executable:
        reason = "LIVE_ORDERBOOK_UNAVAILABLE"
        status_code = "NON_EXECUTABLE_MARKET"
    elif not ticker_fresh:
        reason = "STALE_TICKER_DATA"
        status_code = "STALE_MARKET_DATA"
    else:
        reason = "ACTIVE_EXECUTABLE_FRESH_SPOT_MARKET"
        status_code = "PASS"

    return {
        "applicable": True,
        "passed": market_status_pass and book_executable and ticker_fresh,
        "reason": reason,
        "failure_status": status_code,
        "exchange_status": status,
        "is_spot_trading_allowed": spot_allowed,
        "quote_asset": actual_quote,
        "order_types": sorted(order_types),
        "book_executable": book_executable,
        "bid": bid,
        "ask": ask,
        "bid_qty": bid_qty,
        "ask_qty": ask_qty,
        "ticker_close_time": (
            ticker_close.isoformat() if ticker_close is not None else None
        ),
        "ticker_age_seconds": (
            round(ticker_age_seconds, 3)
            if ticker_age_seconds is not None else None
        ),
        "maximum_ticker_age_seconds": maximum_age,
        "checks": checks,
    }


def evaluate_frame_freshness(
    frame: pd.DataFrame,
    *,
    interval: str,
    as_of: pd.Timestamp,
) -> dict[str, Any]:
    observed_at = ensure_utc_timestamp(as_of)
    maximum_age = interval_max_age_seconds(interval)
    clock_skew_tolerance = float(
        CONFIG.get("LIVE_CLOCK_SKEW_TOLERANCE_SECONDS", 10.0)
    )

    if frame is None or frame.empty:
        return {
            "interval": interval,
            "passed": False,
            "reason": "FRAME_EMPTY",
            "latest_close_time": None,
            "age_seconds": None,
            "maximum_age_seconds": maximum_age,
        }
    if "close_time" not in frame.columns:
        return {
            "interval": interval,
            "passed": False,
            "reason": "CLOSE_TIME_MISSING",
            "latest_close_time": None,
            "age_seconds": None,
            "maximum_age_seconds": maximum_age,
        }

    latest = ensure_utc_timestamp(frame["close_time"].iloc[-1])
    age = (observed_at - latest).total_seconds()
    if age < -clock_skew_tolerance:
        passed = False
        reason = "FRAME_CLOSE_TIME_FROM_FUTURE"
    elif age > maximum_age:
        passed = False
        reason = "STALE_CLOSED_CANDLE"
    else:
        passed = True
        reason = "FRESH_CLOSED_CANDLE"

    return {
        "interval": interval,
        "passed": passed,
        "reason": reason,
        "latest_close_time": latest.isoformat(),
        "age_seconds": round(age, 3),
        "maximum_age_seconds": maximum_age,
    }


def evaluate_frame_set_freshness(
    frames: Mapping[str, pd.DataFrame],
    *,
    as_of: pd.Timestamp,
) -> dict[str, Any]:
    results = {
        interval: evaluate_frame_freshness(
            frame,
            interval=interval,
            as_of=as_of,
        )
        for interval, frame in frames.items()
    }
    failed = [
        interval
        for interval, result in results.items()
        if not bool(result.get("passed", False))
    ]
    return {
        "passed": not failed,
        "failed_intervals": failed,
        "frames": results,
    }


__all__ = [
    "evaluate_frame_freshness",
    "evaluate_frame_set_freshness",
    "evaluate_live_ticker_guard",
    "interval_max_age_seconds",
]
