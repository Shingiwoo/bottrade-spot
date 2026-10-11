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
from typing import Any

import requests

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MAX_PACKET_BYTES, MAX_RESPONSE_BYTES, MarketOnlyRejected, fetch_public_json,
    parse_untrusted_packet,
)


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


def handle_untrusted_payload(payload: bytes, session: Any) -> dict:
    """Pure request handling entrypoint, also used by synthetic offline tests."""
    try:
        req = parse_untrusted_packet(payload)
        return {"ok": True, "data": fetch_public_json(req, session=session)}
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
            if peer_uid != server.allowed_peer_uid:
                return
            self.request.settimeout(12)
            payload = self.rfile.readline(MAX_PACKET_BYTES + 1)
            if not payload.endswith(b"\n") or len(payload) > MAX_PACKET_BYTES:
                answer = {"ok": False, "reason": "MARKET_ONLY_DENIED"}
            else:
                answer = handle_untrusted_payload(payload.rstrip(b"\n"), server.session)
            data = json.dumps(answer, separators=(",", ":"), ensure_ascii=True).encode() + b"\n"
            # Sending 16MiB market snapshots is permitted but bounded.
            if len(data) <= MAX_RESPONSE_BYTES + 2048:
                self.wfile.write(data)
        except (OSError, TimeoutError):
            return


class PublicMarketServer(socketserver.UnixStreamServer):
    allow_reuse_address = False

    def __init__(self, socket_path: str, allowed_peer_uid: int, session: Any):
        self.allowed_peer_uid = allowed_peer_uid
        self.session = session
        super().__init__(socket_path, BrokerHandler)


def run(socket_path: Path, allowed_peer_uid: int) -> None:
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
    session = credentialless_session()
    with PublicMarketServer(str(socket_path), allowed_peer_uid, session) as server:
        try:
            os.chmod(socket_path, 0o660)  # group must be separately vetted
            server.serve_forever(poll_interval=0.2)
        finally:
            try:
                socket_path.unlink()
            except FileNotFoundError:
                pass
            session.close()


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
