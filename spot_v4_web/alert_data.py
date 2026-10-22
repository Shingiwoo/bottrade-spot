from __future__ import annotations

from .g1b_spot_rest_sender_telemetry_v1 import observed_public_urlopen

from copy import deepcopy
from datetime import datetime, timezone
import json
import threading
import time
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


MODEL = "SPOT_V4_CANDIDATE_ALERT_PRICE_V1"
SCHEMA_VERSION = "1.0.0"
PRICE_URL = "https://api.binance.com/api/v3/ticker/price"
CACHE_TTL_SECONDS = 2.0
STALE_AFTER_SECONDS = 10.0
REQUEST_TIMEOUT_SECONDS = 5.0


class AlertPriceError(RuntimeError):
    pass


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _fetch_json(url: str, timeout: float = REQUEST_TIMEOUT_SECONDS) -> dict[str, Any]:
    req = Request(url, headers={"User-Agent": "bottrade-spot-alert1/1"})
    with observed_public_urlopen(req, timeout=timeout, opener=urlopen) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise AlertPriceError("PRICE_PAYLOAD_INVALID")
    return payload


def _normalize_symbol(symbol: str) -> str:
    normalized = str(symbol or "").strip().upper()
    if not normalized or not normalized.isalnum() or len(normalized) > 32:
        raise AlertPriceError("INVALID_SYMBOL")
    return normalized


class SpotAlertPriceCache:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._rows: dict[str, dict[str, Any]] = {}
        # Fixed lock stripes: no unbounded per-symbol lock allocation.
        self._key_locks = tuple(threading.Lock() for _ in range(64))

    def _project(
        self,
        row: dict[str, Any],
        *,
        now_mono: float,
        cache_hit: bool,
        fetch_error: str | None = None,
    ) -> dict[str, Any]:
        age_seconds = max(0.0, now_mono - float(row["fetched_mono"]))
        payload = deepcopy(row["payload"])
        payload["age_ms"] = round(age_seconds * 1000.0, 3)
        payload["stale"] = age_seconds > STALE_AFTER_SECONDS
        payload["fetch_error"] = fetch_error
        payload["cache"] = {
            "hit": cache_hit,
            "ttl_seconds": CACHE_TTL_SECONDS,
            "stale_after_seconds": STALE_AFTER_SECONDS,
        }
        return payload

    def snapshot(
        self,
        symbol: str,
        *,
        fetcher=_fetch_json,
        now_mono: float | None = None,
    ) -> dict[str, Any]:
        normalized = _normalize_symbol(symbol)
        clock_override = now_mono is not None
        now_mono = time.monotonic() if now_mono is None else float(now_mono)

        with self._lock:
            cached = self._rows.get(normalized)
            if cached and now_mono - float(cached["fetched_mono"]) <= CACHE_TTL_SECONDS:
                return self._project(cached, now_mono=now_mono, cache_hit=True)

        # Serialize only identical symbol keys (or a bounded stripe collision).
        # A second caller must read the fresh cached first response.
        with self._key_locks[hash(normalized) % len(self._key_locks)]:
            checked_at = now_mono if clock_override else time.monotonic()
            with self._lock:
                cached = self._rows.get(normalized)
                if cached and checked_at - float(cached["fetched_mono"]) <= CACHE_TTL_SECONDS:
                    return self._project(cached, now_mono=checked_at, cache_hit=True)

            url = PRICE_URL + "?" + urlencode({
                "symbol": normalized,
                "symbolStatus": "TRADING",
            })
            try:
                raw = fetcher(url, timeout=REQUEST_TIMEOUT_SECONDS)
                response_symbol = str(raw.get("symbol") or "").upper()
                try:
                    price = float(raw.get("price"))
                except (TypeError, ValueError):
                    price = 0.0
                if response_symbol != normalized or price <= 0:
                    raise AlertPriceError("PRICE_PAYLOAD_INVALID")
                payload = {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "symbol": normalized,
                    "price": price,
                    "observed_at_utc": _utc_now_iso(),
                    "source": "BINANCE_SPOT_REST_SYMBOL_PRICE_TICKER",
                    "source_endpoint_class": "GET_API_V3_TICKER_PRICE",
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "browser_binance_connections": 0,
                }
                row = {"payload": payload, "fetched_mono": now_mono if clock_override else time.monotonic()}
                with self._lock:
                    self._rows[normalized] = row
                return self._project(row, now_mono=now_mono, cache_hit=False)
            except Exception as exc:
                with self._lock:
                    cached = self._rows.get(normalized)
                if cached:
                    return self._project(
                        cached,
                        now_mono=now_mono,
                        cache_hit=True,
                        fetch_error=f"{type(exc).__name__}:{exc}"[:240],
                    )
                if isinstance(exc, AlertPriceError):
                    raise
                raise AlertPriceError(f"PRICE_SOURCE_UNAVAILABLE:{type(exc).__name__}") from exc


SPOT_ALERT_PRICE_CACHE = SpotAlertPriceCache()
