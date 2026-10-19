#!/usr/bin/env python3
"""Non-root, credentialless S8 market-only Unix broker, NOT installed or enabled.

Must run as a separately reviewed restricted service. BS/PAPER must have no
INET or access to Binance TRADE keys and may only connect to this specific UDS.
Telegram must use a different separately approved notifier authority.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import socket
import socketserver
import stat
import threading
from typing import Any, Mapping
from types import MappingProxyType

import requests

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MAX_PACKET_BYTES, MAX_RESPONSE_BYTES, MarketOnlyRejected, fetch_public_json,
    parse_untrusted_packet, public_request_path,
)
from screener_v33.spot_v4.s8_market_only_weight_gate_v1 import S8SpotWeightGate
from screener_v33.spot_v4.s8_market_only_shared_ip_ledger_v1 import OWNERS as G1B_OWNER_NAMES


def validated_two_owner_peer_map(value: Mapping[int, str]) -> Mapping[int, str]:
    """Nonroot SO_PEERCRED UIDs, exactly one for each original data reader.

    Source-only candidate. Actual root-run services cannot pass this gate.
    Caller JSON owner names are NEVER trusted. The production S8 CLI remains
    legacy single UID + default OFF pending a separately gated cutover.
    """
    if not isinstance(value, dict) or len(value) != len(G1B_OWNER_NAMES):
        raise MarketOnlyRejected("two-owner peer map incomplete")
    if (set(value.values()) != G1B_OWNER_NAMES or
        any(type(uid) is not int or uid <= 0 for uid in value) or
        len(set(value)) != len(G1B_OWNER_NAMES)):
        raise MarketOnlyRejected("two-owner UID identities ambiguous or root")
    return MappingProxyType(dict(value))


def credentialless_session() -> requests.Session:
    s = requests.Session()
    s.trust_env = False  # never inherit http_proxy / HTTPS_PROXY / .netrc
    s.auth = None
    s.headers.clear()
    s.headers.update({"Accept": "application/json"})
    s.cookies.clear()
    s.proxies.clear()
    s.cert = None
    s.verify = True
    return s


def handle_untrusted_payload(payload: bytes, session: Any, *,
                             governor: S8SpotWeightGate | None = None,
                             peer_uid: int | None = None) -> dict:
    """Offline fakes may omit governor; actual broker runtime MUST supply it."""
    try:
        req = parse_untrusted_packet(payload)
        if governor is not None and getattr(governor, "synthetic_only", False):
            # Synthetic cross-process reservations must NEVER authorize actual
            # upstream HTTP, even when injected into the sender source.
            if isinstance(session, requests.Session):
                raise MarketOnlyRejected("synthetic shared-IP ledger is not real HTTP permission")
        if governor is None:
            # Existing offline fake-session tests retain their behavior.
            # A genuine requests.Session must NEVER bypass admission.
            if isinstance(session, requests.Session):
                raise MarketOnlyRejected("trusted upstream quota gate missing")
            return {"ok": True, "data": fetch_public_json(req, session=session)}
        path, params = public_request_path(req)
        governor.reserve(path, params, peer_uid=peer_uid)
        try:
            result = fetch_public_json(
                req, session=session,
                on_response=lambda status, headers: governor.observe(status, headers),
            )
        except BaseException:
            governor.poison()
            raise
        return {"ok": True, "data": result}
    except MarketOnlyRejected:
        return {"ok": False, "reason": "MARKET_ONLY_DENIED"}
    except (requests.RequestException, OSError, ValueError, TypeError):
        return {"ok": False, "reason": "PUBLIC_DATA_UNAVAILABLE"}


class BrokerHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        server: "PublicMarketServer" = self.server
        try:
            cred = self.request.getsockopt(
                socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            import struct
            _pid, peer_uid, _gid = struct.unpack("3i", cred)
            # SO_PEERCRED is supplied by the local kernel, never by the
            # caller's JSON; no fallback to a caller-supplied owner label.
            if server.owner_for_peer_uid(peer_uid) is None:
                return
            self.request.settimeout(12)
            payload = self.rfile.readline(MAX_PACKET_BYTES + 1)
            if not payload.endswith(b"\n") or len(payload) > MAX_PACKET_BYTES:
                answer = {"ok": False, "reason": "MARKET_ONLY_DENIED"}
            else:
                # requests.Session is not thread-safe. Production uses an
                # independent credentialless session for each bounded handler.
                session = server.session if server.session is not None else credentialless_session()
                try:
                    answer = handle_untrusted_payload(
                        payload.rstrip(b"\n"), session,
                        governor=server.governor, peer_uid=peer_uid,
                    )
                finally:
                    if server.session is None:
                        session.close()
            data = json.dumps(answer, separators=(",", ":"), ensure_ascii=True).encode() + b"\n"
            # Sending 16MiB market snapshots is permitted but bounded.
            if len(data) <= MAX_RESPONSE_BYTES + 2048:
                self.wfile.write(data)
        except (OSError, TimeoutError):
            return


# Match scanner's bounded worker model, but never create unbounded threads.
# On saturation, close the incoming UDS socket immediately and fail closed:
# a caller must not silently fall back to HTTP or queue past its deadline.
MAX_INFLIGHT_REQUESTS = 16


class PublicMarketServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    allow_reuse_address = False
    daemon_threads = True
    block_on_close = True
    request_queue_size = 32

    def __init__(self, socket_path: str, allowed_peer_uid: int,
                 session: Any = None, *, max_inflight: int = MAX_INFLIGHT_REQUESTS,
                 governor: S8SpotWeightGate | None = None,
                 trusted_owner_uids: Mapping[int, str] | None = None):
        if type(max_inflight) is not int or not 1 <= max_inflight <= MAX_INFLIGHT_REQUESTS:
            raise MarketOnlyRejected("invalid broker concurrency bound")
        if trusted_owner_uids is not None:
            if allowed_peer_uid is not None:
                raise MarketOnlyRejected("single peer and two-owner policy conflict")
            # The original broker has no multi-owner real-IP quota bootstrap,
            # no approved nonroot UID deployment and no proven no-bypass
            # isolation. Permit socket policy trials ONLY with fake HTTP.
            if session is None or isinstance(session, requests.Session):
                raise MarketOnlyRejected("multi-owner UDS policy requires offline fake transport")
            self.trusted_owner_uids = validated_two_owner_peer_map(trusted_owner_uids)
            self.allowed_peer_uid = None
        else:
            if type(allowed_peer_uid) is not int or allowed_peer_uid < 0:
                raise MarketOnlyRejected("invalid single peer UID")
            self.allowed_peer_uid = allowed_peer_uid
            self.trusted_owner_uids = None
        self.governor = governor
        # Non-None session is only for offline fakes; runtime passes None.
        self.session = session
        self._slots = threading.BoundedSemaphore(max_inflight)
        super().__init__(socket_path, BrokerHandler)

    def owner_for_peer_uid(self, uid: int) -> str | None:
        """Resolve trusted kernel peer identity, not packet content."""
        if type(uid) is not int:
            return None
        if self.trusted_owner_uids is not None:
            return self.trusted_owner_uids.get(uid)
        if uid == self.allowed_peer_uid:
            return "S8_SINGLE_PEER_LEGACY"
        return None

    def process_request(self, request: Any, client_address: Any) -> None:
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request: Any, client_address: Any) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()


def run(socket_path: Path, allowed_peer_uid: int, *,
        governor: S8SpotWeightGate | None = None) -> None:
    if os.geteuid() == 0 or allowed_peer_uid <= 0:
        raise MarketOnlyRejected("root or unsigned peer not permitted")
    if not socket_path.is_absolute() or ".." in socket_path.parts:
        raise MarketOnlyRejected("absolute normalized socket required")
    parent = socket_path.parent
    meta = parent.lstat()
    if (not stat.S_ISDIR(meta.st_mode) or meta.st_uid != os.geteuid()
            or (meta.st_mode & 0o007) or socket_path.exists() or
            socket_path.is_symlink()):
        raise MarketOnlyRejected("socket directory unsafe or socket already exists")
    # CLI has NO production quota bootstrap, so default service cannot start.
    # Only separately reviewed owner-scoped rollout can supply this gate.
    if governor is None:
        raise MarketOnlyRejected("S8 weighted sender NOT approved for activation")
    with PublicMarketServer(str(socket_path), allowed_peer_uid,
                            governor=governor) as server:
        try:
            os.chmod(socket_path, 0o660)  # group must be separately vetted
            server.serve_forever(poll_interval=0.2)
        finally:
            try:
                socket_path.unlink()
            except FileNotFoundError:
                pass


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--socket", required=True)
    p.add_argument("--allowed-peer-uid", required=True, type=int)
    args = p.parse_args()
    try:
        run(Path(args.socket), args.allowed_peer_uid)
    except (OSError, MarketOnlyRejected):
        print("PUBLIC_MARKET_ONLY_BROKER_BLOCKED")
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
