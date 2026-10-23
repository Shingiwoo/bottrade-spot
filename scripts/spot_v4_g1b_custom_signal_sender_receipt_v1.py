"""Observe actual Custom Signal Binance klines HTTP sender, without quota authority.

The original direct requests.get call, request parameters, response and errors
remain identical. Source class, HTTP status and numeric IP weight headers are
the ONLY information written to systemd journal; no symbol, URL or payload.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import re
import sys
from typing import Any

import requests
import os

MODEL = "SPOT_V4_G1B_CUSTOM_SIGNAL_ACTUAL_SENDER_V1"
ENDPOINT = "https://api.binance.com/api/v3/klines"
WEIGHT_HEADER = re.compile(r"x-mbx-used-weight(?:-([1-9][0-9]{0,2}[smhd]))?", re.I)
DIGITS = re.compile(r"[0-9]{1,9}")


def _valid_int(value: Any) -> int | None:
    text = str(value).strip()
    return int(text) if DIGITS.fullmatch(text) else None


def response_receipt(response: Any) -> dict[str, Any]:
    headers = response.headers
    intervals = {}
    for name, value in headers.items():
        m = WEIGHT_HEADER.fullmatch(str(name))
        if m and len(intervals) < 8:
            n = _valid_int(value)
            if n is not None:
                intervals[(m.group(1) or "total").lower()] = n
    code = response.status_code if type(response.status_code) is int else None
    retry = _valid_int(headers.get("Retry-After")) if code in (403, 418, 429) else None
    return {
        "model": MODEL,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "owner": "CUSTOM_SIGNAL_1M_LIFECYCLE",
        "endpoint_class": "KLINES_1M",
        "http_status": code,
        "used_weight_intervals": intervals,
        "retry_after_seconds": retry,
        "global_ip_admission_enabled": False,
        "execution_effect": "NONE",
    }


def _emit(payload: dict[str, Any]) -> None:
    try:
        value = MODEL + " " + json.dumps(payload, separators=(",", ":"), sort_keys=True)
        if len(value) < 1024:
            print(value, file=sys.stderr, flush=True)
    except Exception:
        pass


def observed_klines_get(url: str, **kwargs: Any) -> requests.Response:
    """One original synchronous GET. Never request twice or retry here."""
    if url != ENDPOINT:
        raise ValueError("NONCANONICAL_CUSTOM_SIGNAL_BINANCE_ENDPOINT")
    mode = os.environ.get("SPOT_V4_G1B_CUSTOM_SIGNAL_BINANCE_EGRESS", "direct")
    if mode not in ("direct", "hold"):
        raise ValueError("UNREVIEWED_CUSTOM_SIGNAL_BINANCE_EGRESS_MODE")
    if mode == "hold":
        # The lifecycle timer may still run in development, but must not
        # make a direct Binance REST request while a shared-IP governor
        # owner is missing. No HTTP fallback or retry.
        _emit({
            "model": MODEL, "captured_at_utc": datetime.now(timezone.utc).isoformat(),
            "owner": "CUSTOM_SIGNAL_1M_LIFECYCLE",
            "outcome": "CUTOVER_UNGOVERNED_DIRECT_HOLD",
            "endpoint_class": "KLINES_1M",
            "global_ip_admission_enabled": False, "execution_effect": "NONE",
        })
        raise requests.ConnectionError("CUSTOM_SIGNAL_DIRECT_BINANCE_EGRESS_HOLD")
    try:
        response = requests.get(url, **kwargs)
    except requests.RequestException as exc:
        _emit({
            "model": MODEL, "captured_at_utc": datetime.now(timezone.utc).isoformat(),
            "owner": "CUSTOM_SIGNAL_1M_LIFECYCLE",
            "endpoint_class": "KLINES_1M", "outcome": "TRANSPORT_ERROR",
            "error_type": type(exc).__name__,
            "http_status": None, "used_weight_intervals": {},
            "global_ip_admission_enabled": False, "execution_effect": "NONE",
        })
        raise
    try:
        _emit(response_receipt(response))
    except Exception:
        pass
    return response
