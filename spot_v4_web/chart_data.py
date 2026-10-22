from __future__ import annotations

from .g1b_spot_rest_sender_telemetry_v1 import observed_public_urlopen

from copy import deepcopy
from datetime import datetime, timezone
import json
import threading
import time
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .chart_overlays import build_presentation_overlays

MODEL = "SPOT_V4_CANDIDATE_CHART_DATA_V1"
SCHEMA_VERSION = "1.0.0"
KLINES_URL = "https://api.binance.com/api/v3/klines"
ALLOWED_INTERVALS = {"5m", "15m", "30m", "1h", "4h", "1d"}
DEFAULT_LIMIT = 180
MIN_LIMIT = 60
MAX_LIMIT = 240
CACHE_TTL_SECONDS = 5.0


class ChartDataError(RuntimeError):
    pass


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _bounded_limit(value: int | str | None) -> int:
    try:
        parsed = int(value if value is not None else DEFAULT_LIMIT)
    except (TypeError, ValueError):
        raise ChartDataError("INVALID_LIMIT") from None
    if parsed < MIN_LIMIT or parsed > MAX_LIMIT:
        raise ChartDataError(f"LIMIT_OUT_OF_RANGE_{MIN_LIMIT}_{MAX_LIMIT}")
    return parsed


def _fetch_json(url: str, *, timeout: float = 8.0):
    req = Request(url, headers={"User-Agent": "bottrade-spot-ui/1"})
    with observed_public_urlopen(req, timeout=timeout, opener=urlopen) as response:
        return json.load(response)


def _parse_kline(row: list[Any]) -> dict[str, Any]:
    if not isinstance(row, list) or len(row) < 11:
        raise ChartDataError("INVALID_KLINE_ROW")
    try:
        open_time_ms = int(row[0])
        close_time_ms = int(row[6])
        open_price = float(row[1])
        high_price = float(row[2])
        low_price = float(row[3])
        close_price = float(row[4])
        volume = float(row[5])
        quote_volume = float(row[7])
        trades = int(row[8])
        taker_buy_base = float(row[9])
        taker_buy_quote = float(row[10])
    except (TypeError, ValueError, IndexError) as exc:
        raise ChartDataError("INVALID_KLINE_VALUE") from exc
    if min(open_price, high_price, low_price, close_price) <= 0:
        raise ChartDataError("NON_POSITIVE_OHLC")
    if high_price < max(open_price, close_price, low_price):
        raise ChartDataError("INVALID_HIGH")
    if low_price > min(open_price, close_price, high_price):
        raise ChartDataError("INVALID_LOW")
    return {
        "open_time_ms": open_time_ms,
        "open": open_price,
        "high": high_price,
        "low": low_price,
        "close": close_price,
        "volume": volume,
        "close_time_ms": close_time_ms,
        "quote_volume": quote_volume,
        "trade_count": trades,
        "taker_buy_base_volume": taker_buy_base,
        "taker_buy_quote_volume": taker_buy_quote,
    }


class SpotKlineCache:
    """Bounded backend-only Binance Spot candle cache for presentation."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._cache: dict[tuple[str, str, int], dict[str, Any]] = {}
        # Bounded lock stripes coalesce identical concurrent public GETs.
        self._key_locks = tuple(threading.Lock() for _ in range(64))

    def snapshot(
        self,
        symbol: str,
        *,
        interval: str = "5m",
        limit: int | str | None = DEFAULT_LIMIT,
        fetcher: Callable[..., Any] | None = None,
        now_mono: float | None = None,
    ) -> dict[str, Any]:
        normalized = str(symbol or "").strip().upper()
        interval = str(interval or "").strip()
        if not normalized or not normalized.endswith("USDT"):
            raise ChartDataError("INVALID_SPOT_USDT_SYMBOL")
        if interval not in ALLOWED_INTERVALS:
            raise ChartDataError("INTERVAL_NOT_ENABLED_CW4")
        bounded = _bounded_limit(limit)
        key = (normalized, interval, bounded)
        clock_override = now_mono is not None
        now_mono = time.monotonic() if now_mono is None else float(now_mono)

        with self._lock:
            cached = self._cache.get(key)
            if cached and now_mono - cached["cached_mono"] <= CACHE_TTL_SECONDS:
                payload = deepcopy(cached["payload"])
                payload["cache"] = {"hit": True, "ttl_seconds": CACHE_TTL_SECONDS}
                return payload

        # Re-check after lock acquisition: waiters consume the first response,
        # never issue an identical concurrent upstream request.
        with self._key_locks[hash(key) % len(self._key_locks)]:
            checked_at = now_mono if clock_override else time.monotonic()
            with self._lock:
                cached = self._cache.get(key)
                if cached and checked_at - cached["cached_mono"] <= CACHE_TTL_SECONDS:
                    payload = deepcopy(cached["payload"])
                    payload["cache"] = {"hit": True, "ttl_seconds": CACHE_TTL_SECONDS}
                    return payload

            query = urlencode({"symbol": normalized, "interval": interval, "limit": bounded})
            url = f"{KLINES_URL}?{query}"
            fetcher = fetcher or _fetch_json
            started = time.monotonic()
            rows = fetcher(url, timeout=8.0)
            latency_ms = round((time.monotonic() - started) * 1000.0, 3)
            if not isinstance(rows, list) or not rows:
                raise ChartDataError("EMPTY_KLINES")

            candles = [_parse_kline(row) for row in rows]
            if len(candles) > bounded:
                candles = candles[-bounded:]
            open_times = [row["open_time_ms"] for row in candles]
            if open_times != sorted(open_times) or len(open_times) != len(set(open_times)):
                raise ChartDataError("NON_MONOTONIC_KLINES")

            presentation_overlays = build_presentation_overlays(candles)
            payload = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "symbol": normalized,
                "interval": interval,
                "candle_count": len(candles),
                "limit": bounded,
                "captured_at_utc": _utc_now_iso(),
                "source": "BINANCE_SPOT_REST_KLINES",
                "source_endpoint_class": "GET_API_V3_KLINES",
                "source_latency_ms": latency_ms,
                "candles": candles,
                "presentation_overlays": presentation_overlays,
                "cache": {"hit": False, "ttl_seconds": CACHE_TTL_SECONDS},
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "backend_market_fetch": True,
                    "browser_binance_connections": 0,
                    "bs_price_lines": False,
                    "overlays": ["SNR", "HH_HL_LH_LL"],
                    "overlay_provenance": "PRESENTATION_CANDLE_PROJECTION_V1",
                    "overlay_bs_authority": False,
                },
            }
            with self._lock:
                self._cache[key] = {"cached_mono": now_mono if clock_override else time.monotonic(), "payload": deepcopy(payload)}
            return payload


SPOT_KLINE_CACHE = SpotKlineCache()
