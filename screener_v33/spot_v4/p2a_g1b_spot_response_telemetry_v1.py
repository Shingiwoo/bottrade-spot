"""Optional final-HTTP-response telemetry for existing Spot REST client.

Never generates a request, throttles an owner, grants quota or authorizes a
trade. Disabled unless caller opts in explicitly. One line to existing process
stderr/journald, with no request parameters, symbol, URL, IP, credentials,
response body, cookies or arbitrary header values. Does NOT count retries.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import re
import sys
from typing import Any, Mapping

PREFIX = "P2A_G1B_SPOT_FINAL_RESPONSE_V1"
ENABLED_ENV = "SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY"
OWNER_ENV = "SPOT_V4_P2A_G1B_OWNER"
OWNERS = frozenset({
    "ORIGINAL_UNIFIED_BS",
    "SIGNAL_DEV_PAPER",
    "OTHER_SPOT_AND_SHARED_EGRESS",
})
# These tags are static and do not expose symbol, query string or original URL.
PATH_CLASSES = {
    "/api/v3/exchangeInfo": "SPOT_EXCHANGE_INFO",
    "/api/v3/ticker/24hr": "SPOT_24H_TICKER",
    "/api/v3/ticker/bookTicker": "SPOT_BEST_QUOTE",
    "/api/v3/ticker": "SPOT_ROLLING_TICKER",
    "/api/v3/klines": "SPOT_KLINES",
    "/api/v3/aggTrades": "SPOT_AGG_TRADES",
    "/api/v3/depth": "SPOT_DEPTH",
    "/api/v3/time": "SPOT_SERVER_TIME",
}


def sanitize_final_http_event(
    *,
    path: object,
    status: object,
    headers: Mapping[str, Any] | None,
    owner: object,
    pid: object,
    timestamp: datetime | None = None,
) -> dict[str, Any]:
    """Sanitize only IP-wide Binance headers from final visible response.

    Missing or invalid headers are tagged missing, NEVER assumed to be 0.
    """
    if timestamp is None:
        timestamp = datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        raise ValueError("NAIVE_TIME_FORBIDDEN")
    at = timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    safe_owner = owner if isinstance(owner, str) and owner in OWNERS else "UNATTRIBUTED"
    safe_path = PATH_CLASSES.get(path, "UNKNOWN_ENDPOINT") if isinstance(path, str) else "UNKNOWN_ENDPOINT"
    safe_status = status if type(status) is int and 100 <= status <= 599 else None
    used_weight: int | None = None
    if isinstance(headers, Mapping):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == "x-mbx-used-weight-1m":
                if isinstance(v, str) and re.fullmatch(r"[0-9]{1,12}", v):
                    used_weight = int(v)
                elif type(v) is int and v >= 0:
                    used_weight = v
                break
    return {
        "event": PREFIX,
        "recorded_at_utc": at,
        "owner_declared": safe_owner,
        "pid": pid if type(pid) is int and pid > 0 else None,
        "endpoint_class": safe_path,
        "http_status": safe_status,
        "ip_used_weight_1m": used_weight,
        "weight_header_present_valid": used_weight is not None,
        "coverage": "EXISTING_DIRECT_CLIENT_FINAL_HTTP_RESPONSE_ONLY",
        "internal_http_adapter_retries_visible": False,
        "owner_weight_attributable": False,
        "extra_binance_request": False,
        "budget_granted": False,
        "production_ip_weight_governor_installed": False,
        "p2a_four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
    }


def observe_final_response(
    *,
    path: object,
    status: object,
    headers: Mapping[str, Any] | None,
    environment: Mapping[str, str] | None = None,
    out: Any = None,
) -> None:
    """Best effort: observability failure cannot modify existing client result."""
    try:
        env = os.environ if environment is None else environment
        if env.get(ENABLED_ENV) != "1":
            return
        event = sanitize_final_http_event(
            path=path, status=status, headers=headers,
            owner=env.get(OWNER_ENV), pid=os.getpid(),
        )
        line = json.dumps(event, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
        # One bounded line, no query, response text or arbitrary user inputs.
        if len(line) > 1200:
            return
        dest = sys.stderr if out is None else out
        dest.write(line + "\n")
        dest.flush()
    except Exception:
        return
