"""Inert S8 shared-IP Spot weighted admission for source-only integration tests.

ONE in-process lock only: not proof of external same-IP tenant coordination.
No production bootstrap or service installation; unidentified headers deny.
"""
from __future__ import annotations
import json
import re
import threading
import time
from typing import Any, Mapping
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    PUBLIC_PATH_PARAMS, MarketOnlyRejected,
)

HEADER = "x-mbx-used-weight-1m"
MAX_OBSERVATION_AGE = 12


def symbols_count(params: Mapping[str, str]) -> int | None:
    if "symbol" in params and "symbols" in params:
        raise MarketOnlyRejected("conflicting symbol fields")
    if "symbol" in params:
        if not re.fullmatch(r"[A-Z0-9]{2,20}", params["symbol"]):
            raise MarketOnlyRejected("invalid symbol")
        return 1
    if "symbols" not in params:
        return None
    try:
        values = json.loads(params["symbols"])
    except (TypeError, ValueError) as exc:
        raise MarketOnlyRejected("invalid symbols list") from exc
    if not isinstance(values, list) or not 1 <= len(values) <= 100:
        raise MarketOnlyRejected("invalid symbols count")
    if any(not isinstance(x, str) or not re.fullmatch(r"[A-Z0-9]{2,20}", x) for x in values):
        raise MarketOnlyRejected("invalid symbols")
    if len(set(values)) != len(values):
        raise MarketOnlyRejected("duplicate symbols")
    return len(values)


def endpoint_weight(path: str, params: Mapping[str, str]) -> int:
    if path not in PUBLIC_PATH_PARAMS or not isinstance(params, Mapping):
        raise MarketOnlyRejected("unapproved public market endpoint")
    if path == "/api/v3/exchangeInfo":
        return 20
    if path == "/api/v3/klines":
        return 2
    if path == "/api/v3/aggTrades":
        return 4
    if path == "/api/v3/ticker":
        count = symbols_count(params)
        if count is None:
            raise MarketOnlyRejected("ticker symbols required")
        return min(4 * count, 200)
    if path == "/api/v3/ticker/24hr":
        count = symbols_count(params)
        if count is None or count >= 101:
            return 80
        return 2 if count <= 20 else 40
    raise MarketOnlyRejected("unsupported weight")


def dynamic_minute_limit(info: Mapping[str, Any]) -> int:
    if not isinstance(info, Mapping) or not isinstance(info.get("rateLimits"), list):
        raise MarketOnlyRejected("dynamic quota missing")
    matches = [r["limit"] for r in info["rateLimits"] if isinstance(r, dict)
               and r.get("rateLimitType") == "REQUEST_WEIGHT"
               and r.get("interval") == "MINUTE" and r.get("intervalNum") == 1
               and type(r.get("limit")) is int and 0 < r["limit"] <= 1000000]
    if len(matches) != 1:
        raise MarketOnlyRejected("dynamic minute quota ambiguous")
    return matches[0]


def used_header(headers: Mapping[str, Any]) -> int:
    if not isinstance(headers, Mapping):
        raise MarketOnlyRejected("upstream IP counter missing")
    matches = [v for k, v in headers.items() if isinstance(k, str) and k.lower() == HEADER]
    if len(matches) != 1 or not re.fullmatch(r"(0|[1-9][0-9]{0,7})", str(matches[0])):
        raise MarketOnlyRejected("upstream IP counter malformed")
    return int(matches[0])


class S8SpotWeightGate:
    """One-process offline prototype, never proof of whole-IP coordination."""
    def __init__(self, *, limit: int, used: int, observed_at: float,
                 peer_uid: int, cap_percent: int = 80):
        if any(type(v) is not int for v in (limit, used, peer_uid, cap_percent)):
            raise MarketOnlyRejected("invalid rate policy")
        if not (0 < limit <= 1000000 and 0 <= used <= limit and
                peer_uid > 0 and 1 <= cap_percent <= 80):
            raise MarketOnlyRejected("invalid quota bounds")
        self._limit = limit
        self._cap = limit * cap_percent // 100
        self._used = used
        self._observed = float(observed_at)
        self._minute = int(self._observed // 60)
        self._peer_uid = peer_uid
        self._lock = threading.Lock()
        self._blocked = False
        self._pending = 0

    def reserve(self, path: str, params: Mapping[str, str], *,
                peer_uid: int, now: float | None = None) -> int:
        cost = endpoint_weight(path, params)
        t = time.time() if now is None else float(now)
        with self._lock:
            if self._blocked or type(peer_uid) is not int or peer_uid != self._peer_uid:
                raise MarketOnlyRejected("quota inactive or untrusted peer")
            if not (self._observed <= t < self._observed + MAX_OBSERVATION_AGE):
                raise MarketOnlyRejected("stale or future IP evidence")
            if int(t // 60) != self._minute:
                raise MarketOnlyRejected("unobserved quota rollover")
            if self._used + cost > self._cap:
                raise MarketOnlyRejected("conservative IP weight cap exceeded")
            self._used += cost
            self._pending += 1
            return cost

    def observe(self, status: int, headers: Mapping[str, Any], *,
                now: float | None = None) -> None:
        t = time.time() if now is None else float(now)
        with self._lock:
            if type(status) is not int or status != 200:
                self._blocked = True
                raise MarketOnlyRejected("upstream error: deny subsequent admission")
            try:
                used = used_header(headers)
            except MarketOnlyRejected:
                self._blocked = True
                raise
            if (not self._observed <= t < self._observed + MAX_OBSERVATION_AGE
                    or int(t // 60) != self._minute or
                    used < self._used or used > self._limit):
                self._blocked = True
                raise MarketOnlyRejected("unreconciled shared IP weight")
            self._used = used
            self._observed = t
            self._pending = max(0, self._pending - 1)

    def poison(self) -> None:
        with self._lock:
            self._blocked = True

    @property
    def blocked(self) -> bool:
        with self._lock:
            return self._blocked
