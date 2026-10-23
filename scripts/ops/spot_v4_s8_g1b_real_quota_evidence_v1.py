"""Passive, no-HTTP, sanitized Binance Spot IP weight evidence from one real response.

Observe ONLY a successful public exchangeInfo response whose TLS/no-auth
transport is the existing S8 BS broker. Never authorize a governor policy
or quota from this observation alone.
"""
from __future__ import annotations

import datetime
import json
import sys
import time
from typing import Any, Mapping

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_market_only_weight_gate_v1 import (
    dynamic_minute_limit, used_header,
)

MODEL = "SPOT_V4_G1B_BS_REAL_EXCHANGEINFO_IP_WEIGHT_EVIDENCE_V1"


def compact_evidence(
    data: Mapping[str, Any],
    headers: Mapping[str, Any],
    status: int,
    *,
    now: float | None = None,
) -> dict[str, Any] | None:
    if type(status) is not int or status != 200:
        return None
    t = time.time() if now is None else now
    if type(t) not in (float, int) or not 0 <= t < 4102444800:
        return None
    try:
        limit = dynamic_minute_limit(data)
        used = used_header(headers)
    except (MarketOnlyRejected, TypeError, KeyError, ValueError):
        return None
    if used > limit:
        return None
    return {
        "model": MODEL,
        "observed_at_utc": datetime.datetime.fromtimestamp(
            t, tz=datetime.timezone.utc).isoformat(),
        "source": "BS_EXISTING_PUBLIC_EXCHANGEINFO_RESPONSE",
        "source_http_status": 200,
        "source_endpoint": "/api/v3/exchangeInfo",
        "rate_limit_type": "REQUEST_WEIGHT",
        "rate_limit_interval": "MINUTE",
        "rate_limit_interval_num": 1,
        "dynamic_limit_1m": limit,
        "real_used_weight_1m": used,
        "same_response_verified": True,
        "operator_all_ip_attestation": False,
        "global_ip_enforcement_live": False,
        "new_market_requests": 0,
        "state_mutations": 0,
        "execution_effect": "NONE",
    }


def emit_passive_evidence(
    data: Mapping[str, Any], headers: Mapping[str, Any], status: int,
) -> None:
    # Logging must NEVER compromise normal live public-market functionality.
    try:
        receipt = compact_evidence(data, headers, status)
        if receipt is not None:
            print(MODEL + " " + json.dumps(
                receipt, sort_keys=True, separators=(",", ":")),
                file=sys.stderr, flush=True)
    except (OSError, ValueError, TypeError):
        pass
