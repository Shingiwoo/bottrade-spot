"""Optional fail-closed shared-IP reserve/send/observe for existing S8 public brokers.

Use only inside root-pinned UID977 fixed-owner BS/PAPER wrappers. Activation is
separate from deployment and requires COMPLETE real-IP sender admission.
"""
from __future__ import annotations

import os
from pathlib import Path
import uuid
from urllib.parse import urlsplit
from typing import Any

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MarketOnlyRejected, MARKET_DATA_ORIGIN, public_request_path,
)
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import (
    GovernorDenied, LockedIPGovernor,
)

MODE_ENV = "SPOT_V4_G1B_PUBLIC_SENDER_MODE"
ROOT = Path("/var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1")
POLICY = Path("/etc/bottrade-spot/spot_v4_s8_global_ip_owners_attestation_v1.json")
FIXED_OWNER_UIDS = frozenset((978, 979))


def guarded_public_session(session: Any, *, fixed_owner_uid: int) -> Any:
    """Direct mode is byte-for-byte transport-equivalent; governed never falls back."""
    mode = os.environ.get(MODE_ENV, "direct")
    if mode not in ("direct", "governed", "governed_uds"):
        raise MarketOnlyRejected("UNRECOGNIZED_G1B_SENDER_MODE")
    if type(fixed_owner_uid) is not int or fixed_owner_uid not in FIXED_OWNER_UIDS:
        raise MarketOnlyRejected("G1B_FIXED_OWNER_IDENTITY_NOT_APPROVED")
    if mode == "direct":
        return session
    if mode == "governed_uds":
        # Network-isolated senders use the single kernel-authenticated
        # market egress gateway. No local requests.get remains available.
        from scripts.ops.spot_v4_s8_g1b_unified_uds_session_v1 import attach
        return attach(session, fixed_owner_uid=fixed_owner_uid)

    # Fail before any network call if policy, ownership or initialization
    # is absent. No test fixture or synthetic source may authorize a send.
    try:
        governor = LockedIPGovernor(ROOT, POLICY)
    except (OSError, ValueError, GovernorDenied) as exc:
        raise MarketOnlyRejected("G1B_REAL_IP_ADMISSION_NOT_ATTESTED") from exc
    original_get = session.get
    original_close = session.close
    pending_probe: dict[str, Any] = {}

    def complete_exchange_info(data: Any) -> None:
        if not pending_probe:
            return
        try:
            governor.complete_minute_probe(
                pending_probe["request_id"], data,
                pending_probe["headers"], status=pending_probe["status"],
            )
        finally:
            pending_probe.clear()

    def guarded_close() -> None:
        try:
            if pending_probe:
                governor.poison()
                pending_probe.clear()
        finally:
            original_close()

    session.close = guarded_close
    session._g1b_complete_exchangeinfo = complete_exchange_info

    def governed_get(url: str, *args: Any, **kwargs: Any) -> Any:
        # Fixed market-data origin; never admit caller-provided URL or signed
        # parameters. The frozen market-only contract validates them again.
        p = urlsplit(url)
        if (p.scheme != "https" or p.netloc != urlsplit(MARKET_DATA_ORIGIN).netloc
                or p.path not in (
                    "/api/v3/exchangeInfo", "/api/v3/klines",
                    "/api/v3/ticker", "/api/v3/ticker/24hr", "/api/v3/aggTrades")
                or p.query or p.fragment or p.username or p.password):
            raise MarketOnlyRejected("G1B_PUBLIC_SENDER_ROUTE_DENIED")
        if args or set(kwargs) != {
            "params", "headers", "allow_redirects", "verify", "timeout", "stream"
        }:
            raise MarketOnlyRejected("G1B_PUBLIC_SENDER_CALL_SIGNATURE_MISMATCH")
        if (kwargs["headers"] != {"Accept": "application/json"}
                or kwargs["allow_redirects"] is not False
                or kwargs["verify"] is not True or kwargs["stream"] is not True
                or kwargs["timeout"] != (3, 8)):
            raise MarketOnlyRejected("G1B_PUBLIC_SENDER_HTTP_CONTRACT_MISMATCH")
        path, params = public_request_path({
            "method": "GET", "path": p.path, "params": kwargs["params"],
        })
        request_id = "g1b-" + uuid.uuid4().hex
        is_probe = False
        try:
            governor.reserve(path, params, peer_uid=fixed_owner_uid, request_id=request_id)
        except GovernorDenied:
            if fixed_owner_uid != 979 or path != "/api/v3/exchangeInfo":
                raise
            governor.begin_minute_probe(peer_uid=979, request_id=request_id)
            is_probe = True
        response = None
        try:
            response = original_get(url, *args, **kwargs)
        except BaseException:
            try:
                governor.poison()
            finally:
                raise
        try:
            if is_probe:
                if response.status_code != 200:
                    governor.poison(headers=response.headers)
                    raise GovernorDenied("minute probe HTTP status rejected")
                pending_probe.update({
                    "request_id": request_id,
                    "status": response.status_code,
                    "headers": dict(response.headers),
                })
            else:
                governor.observe(request_id, response.status_code, response.headers)
        except BaseException:
            try:
                response.close()
            finally:
                raise
        return response

    session.get = governed_get
    return session
