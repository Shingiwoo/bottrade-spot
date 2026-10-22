"""Actual S8 public-only broker response metadata, with zero extra HTTP work.

Trusted owner is fixed by the existing broker service and SO_PEERCRED, not a
caller field. This is observation, NOT shared-IP quota authorization.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import re
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_G1B_S8_BS_ACTUAL_SENDER_RESPONSE_V1"
OWNER = "UNIFIED_BS_PUBLIC_BROKER"
ALLOWED_ENDPOINTS = {
    "/api/v3/exchangeInfo": "EXCHANGE_INFO",
    "/api/v3/ticker/24hr": "TICKER_24H",
    "/api/v3/ticker": "TICKER",
    "/api/v3/klines": "KLINES",
    "/api/v3/aggTrades": "AGG_TRADES",
}
INTERVAL = re.compile(r"^x-mbx-used-weight-([1-9][0-9]{0,2}[smhd])$", re.I)
NUMBER = re.compile(r"^[0-9]{1,9}$")


def _number(raw: Any) -> int | None:
    value = str(raw or "").strip()
    return int(value) if NUMBER.fullmatch(value) else None


def sanitized_response(path: str, status: Any, headers: Mapping[str, Any] | None) -> dict[str, Any]:
    if path not in ALLOWED_ENDPOINTS:
        raise ValueError("NOT_A_PUBLIC_BROKER_ROUTE")
    used: dict[str, int] = {}
    if headers is not None and callable(getattr(headers, "items", None)):
        for key, value in headers.items():
            match = INTERVAL.fullmatch(str(key))
            if match and len(used) < 8:
                number = _number(value)
                if number is not None:
                    used[match.group(1).lower()] = number
    code = status if type(status) is int and 100 <= status <= 599 else None
    retry = _number(headers.get("Retry-After")) if (
        headers is not None and callable(getattr(headers, "get", None)) and code in (403, 418, 429)
    ) else None
    return {
        "model": MODEL,
        "owner": OWNER,
        "endpoint_class": ALLOWED_ENDPOINTS[path],
        "http_status": code,
        "used_weight_intervals": used,
        "retry_after_seconds": retry,
        "retry_after_unparsed": bool(
            headers is not None and callable(getattr(headers, "get", None)) and code in (403, 418, 429)
            and headers.get("Retry-After") is not None and retry is None
        ),
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "actual_http_response": True,
        "owner_only_usage_attributable": False,
        "live_quota_governor": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def observe_sender_response(path: str, status: Any, headers: Mapping[str, Any] | None) -> None:
    """Never interrupt a market fetch; no user data or caller-provided labels."""
    if os.environ.get("SPOT_V4_G1B_BS_SENDER_TELEMETRY", "1") != "1":
        return
    try:
        event = sanitized_response(path, status, headers)
        line = MODEL + " " + json.dumps(event, separators=(",", ":"), sort_keys=True)
        if len(line) <= 1024:
            print(line, file=sys.stderr, flush=True)
    except Exception:
        pass
