"""Exact Web Spot GET sender observation; never reserves or grants shared-IP quota.

Every attempt uses the exact existing urllib opener once. Only enum endpoint class
and vetted numeric Binance response headers reach stdout/journald. Never symbol,
query, URL, API keys, IP, body, arbitrary headers or exception messages.
"""
from __future__ import annotations

from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request
import json
import os
import re
import threading
import time
from typing import Any, Callable

MODEL = "SPOT_V4_WEB_G1B_REST_SENDER_RESPONSE_V1"
ALLOWED_ORIGINS = frozenset(("api.binance.com", "data-api.binance.vision"))
ALLOWED_PATHS = frozenset((
    "/api/v3/klines", "/api/v3/ticker/price", "/api/v3/exchangeInfo",
))
USED_WEIGHT = re.compile(r"^x-mbx-used-weight-([1-9][0-9]{0,2}[smhd])$", re.I)
NUMERIC = re.compile(r"^[0-9]{1,9}$")
MAX_WEIGHT_HEADERS = 8
MAX_RETRY_AFTER_SECONDS = 259200  # Binance longest documented IP ban: 3 days
_local_lock = threading.RLock()
_local_blocked_until_mono = 0.0


class WebRESTLocalCooldown(OSError):
    """No HTTP request was sent: local shared REST retry-after is active."""


def _local_protection_enabled() -> bool:
    return os.environ.get("SPOT_V4_G1B_WEB_REST_BACKOFF", "0") == "1"


def _check_local_rest_admission() -> None:
    if not _local_protection_enabled():
        return
    with _local_lock:
        if time.monotonic() < _local_blocked_until_mono:
            raise WebRESTLocalCooldown("WEB_G1B_REST_LOCAL_RETRY_AFTER_HOLD")


def _apply_local_rest_backoff(response: Any) -> int | None:
    """Share Binance backoff across Web REST callers, not other IP senders."""
    if not _local_protection_enabled():
        return None
    status = getattr(response, "status", getattr(response, "code", None))
    if status not in (403, 418, 429):
        return None
    headers = getattr(response, "headers", None)
    retry = None
    try:
        retry = _numeric(headers.get("Retry-After")) if headers else None
    except (AttributeError, TypeError, ValueError):
        retry = None
    # No or malformed retry-after: conservative fallback; never busy-retry.
    fallback = 3600 if status == 418 else (300 if status == 403 else 120)
    seconds = max(1, min(MAX_RETRY_AFTER_SECONDS, retry if retry is not None else fallback))
    global _local_blocked_until_mono
    with _local_lock:
        _local_blocked_until_mono = max(_local_blocked_until_mono, time.monotonic() + seconds)
    return seconds


def _numeric(value: Any) -> int | None:
    raw = str(value or "").strip()
    return int(raw) if NUMERIC.fullmatch(raw) else None


def _safe_emit(event: dict[str, Any]) -> None:
    if os.environ.get("SPOT_V4_G1B_WEB_REST_TELEMETRY", "1") != "1":
        return
    try:
        print(MODEL + " " + json.dumps(event, sort_keys=True, separators=(",", ":")), flush=True)
    except (OSError, ValueError, TypeError):
        # Telemetry may not interrupt an otherwise successful public Web fetch.
        pass


def _event(endpoint: str, elapsed: float, response: Any = None, *, error: bool = False) -> dict[str, Any]:
    status = getattr(response, "status", None)
    if status is None:
        status = getattr(response, "code", None)
    if isinstance(status, bool) or not isinstance(status, int) or status < 100 or status > 599:
        status = None
    headers = getattr(response, "headers", None)
    used: dict[str, int] = {}
    if headers is not None:
        try:
            for key, value in headers.items():
                match = USED_WEIGHT.fullmatch(str(key))
                if match and len(used) < MAX_WEIGHT_HEADERS:
                    number = _numeric(value)
                    if number is not None:
                        used[match.group(1).lower()] = number
        except (ValueError, TypeError, AttributeError):
            used = {}
    retry = None
    if headers is not None and status in (418, 429, 403):
        try:
            retry = _numeric(headers.get("Retry-After"))
        except (ValueError, AttributeError):
            retry = None
    return {
        "model": MODEL,
        "owner": "WEB_PRESENTATION",
        "endpoint_class": endpoint,
        "http_status": status,
        "latency_ms": min(120000, int(max(0.0, elapsed) * 1000)),
        "used_weight_intervals": used,
        "retry_after_seconds": retry,
        "retry_after_present_unparsed": bool(
            headers is not None and status in (403, 418, 429)
            and getattr(headers, "get", lambda _k: None)("Retry-After") is not None and retry is None
        ),
        "transport_error": bool(error),
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def observed_public_urlopen(
    request: Request, *, timeout: float, opener: Callable[..., Any],
) -> Any:
    """Invoke the supplied existing opener once, record response/error and return unchanged."""
    if not isinstance(request, Request) or request.get_method() != "GET":
        raise ValueError("WEB_G1B_PUBLIC_GET_ONLY")
    parsed = urlsplit(request.full_url)
    if (
        parsed.scheme != "https" or parsed.username or parsed.password
        or parsed.port is not None or parsed.fragment
        or parsed.hostname not in ALLOWED_ORIGINS or parsed.path not in ALLOWED_PATHS
    ):
        raise ValueError("WEB_G1B_PUBLIC_ROUTE_DENIED")
    endpoint = parsed.path.removeprefix("/api/v3/").replace("/", "_").upper()
    # A 429/418 in any public Web REST caller suppresses later calls from
    # all wrapper users in this Web process, independently of logging settings.
    # Already-in-flight calls are not cancelled; whole-IP governor is separate.
    _check_local_rest_admission()
    # Explicitly exclusive: when the reviewed governed UDS mode is enabled,
    # an absent or denied socket MUST NOT fall back to the direct opener.
    uds_mode = os.environ.get("SPOT_V4_G1B_WEB_REST_TRANSPORT", "direct")
    if uds_mode not in ("direct", "governed_uds", "governed_uds_unified"):
        raise ValueError("WEB_G1B_REST_TRANSPORT_CONFIG_INVALID")
    started = time.monotonic()
    try:
        if uds_mode in ("governed_uds", "governed_uds_unified"):
            from .g1b_governed_rest_uds_client_v1 import open_governed
            response = open_governed(
                request, timeout=timeout,
                unified=(uds_mode == "governed_uds_unified"),
            )
        else:
            response = opener(request, timeout=timeout)
    except HTTPError as exc:
        cooldown = _apply_local_rest_backoff(exc)
        observation = _event(endpoint, time.monotonic() - started, exc)
        if cooldown is not None:
            observation["local_backoff_seconds"] = cooldown
        _safe_emit(observation)
        raise
    except (OSError, TimeoutError, ValueError):
        _safe_emit(_event(endpoint, time.monotonic() - started, error=True))
        raise
    cooldown = _apply_local_rest_backoff(response)
    observation = _event(endpoint, time.monotonic() - started, response)
    if cooldown is not None:
        observation["local_backoff_seconds"] = cooldown
    _safe_emit(observation)
    return response
