"""Offline UID980 Micro-only market request admission.

No production server, credential, direct HTTP, or live shared-IP quota bootstrap.
A separately reviewed, real whole-IP governor is required before activation.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Callable, Mapping, Protocol

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MarketOnlyRejected, parse_untrusted_packet, public_request_path,
)
from screener_v33.spot_v4.s8_market_only_weight_gate_v1 import endpoint_weight

MICRO_UID = 980
MAX_UNIVERSE = 2000
ALLOWED = frozenset(("/api/v3/exchangeInfo", "/api/v3/ticker/24hr", "/api/v3/ticker"))
DENY = {"ok": False, "reason": "MARKET_ONLY_DENIED"}
UNAVAILABLE = {"ok": False, "reason": "PUBLIC_DATA_UNAVAILABLE"}


class SharedIPBudget(Protocol):
    """Future cross-process, all-sender quota backend; NOT the synthetic ledger."""
    def reserve(self, path: str, params: Mapping[str, str], *, peer_uid: int) -> int: ...
    def observe(self, status: int, headers: Mapping[str, Any]) -> None: ...
    def poison(self) -> None: ...


@dataclass(frozen=True)
class MicroCycleEstimate:
    universe_size: int
    rolling_batches: int
    rolling_weight: int
    metadata_weight: int
    total_weight: int
    production_admitted: bool = False


def estimated_cycle_weight(count: int) -> MicroCycleEstimate:
    if type(count) is not int or not 1 <= count <= MAX_UNIVERSE:
        raise MarketOnlyRejected("untrusted Micro universe count")
    full, remainder = divmod(count, 100)
    rolling = full * 200 + min(4 * remainder, 200)
    return MicroCycleEstimate(count, math.ceil(count / 100), rolling,
                              100, rolling + 100)


def micro_path_policy(path: str, params: Mapping[str, str]) -> None:
    if path not in ALLOWED:
        raise MarketOnlyRejected("unapproved Micro path")
    if path == "/api/v3/exchangeInfo":
        if params != {"showPermissionSets": "false"}:
            raise MarketOnlyRejected("exchange info minimal only")
    elif path == "/api/v3/ticker/24hr":
        if params:
            raise MarketOnlyRejected("all market 24h only")
    elif (set(params) != {"symbols", "windowSize", "type"}
          or params.get("windowSize") != "1m"
          or params.get("type") != "FULL"):
        raise MarketOnlyRejected("1m full rolling only")
    endpoint_weight(path, params)


def handle_offline_micro_packet(
    raw: bytes, *, kernel_peer_uid: int, shared_ip_budget: SharedIPBudget | None,
    fetch: Callable[[str, Mapping[str, str]], tuple[Any, int, Mapping[str, Any]]],
) -> dict[str, Any]:
    """Validate the future kernel-identified peer and mock-only quota contract."""
    if type(kernel_peer_uid) is not int or kernel_peer_uid != MICRO_UID:
        return dict(DENY)
    if shared_ip_budget is None:
        return dict(DENY)
    try:
        packet = parse_untrusted_packet(raw)
        path, params = public_request_path(packet)
        micro_path_policy(path, params)
        cost = shared_ip_budget.reserve(path, params, peer_uid=MICRO_UID)
        if type(cost) is not int or cost != endpoint_weight(path, params):
            shared_ip_budget.poison()
            return dict(DENY)
    except (MarketOnlyRejected, TypeError, ValueError, AttributeError, OSError):
        return dict(DENY)
    try:
        result, status, headers = fetch(path, params)
        shared_ip_budget.observe(status, headers)
        if status != 200:
            shared_ip_budget.poison()
            return dict(UNAVAILABLE)
        return {"ok": True, "data": result}
    except Exception:
        shared_ip_budget.poison()
        return dict(UNAVAILABLE)
