"""DEV ONLY: UID980-only micro Unix market broker; original public Binance GETs.

The broker is the network-enabled boundary, NOT the UID980 observer.
Never admit signed orders, arbitrary URLs, accounts, credentials or POST.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import socketserver
import struct

from scripts.ops.spot_v4_s8_micro_market_hold_broker_v1 import (
    BROKER_UID, MICRO_PEER_UID, SOCKET, safe_runtime_root,
)
from scripts.ops.spot_v4_s8_public_market_bs_singleflight_v1 import (
    ExchangeInfoSingleflight, handle_packet,
)
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MAX_PACKET_BYTES, MAX_RESPONSE_BYTES,
)


def authorized(uid: object, gid: object, packet: bytes) -> bool:
    return (
        type(uid) is int and uid == MICRO_PEER_UID
        and type(gid) is int and gid == 974
        and isinstance(packet, bytes)
        and packet.endswith(b"\n")
        and len(packet) <= MAX_PACKET_BYTES
    )


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            self.request.settimeout(12)
            pid, uid, gid = struct.unpack(
                "3i", self.request.getsockopt(
                    socket.SOL_SOCKET, socket.SO_PEERCRED, 12
                )
            )
            if pid <= 1 or uid != MICRO_PEER_UID or gid != 974:
                return
            packet = self.rfile.readline(MAX_PACKET_BYTES + 1)
            if not authorized(uid, gid, packet):
                return
            reply = handle_packet(packet[:-1], self.server.exchange_info)
            encoded = json.dumps(reply, separators=(",", ":"), ensure_ascii=True).encode() + b"\n"
            if len(encoded) <= MAX_RESPONSE_BYTES + 2048:
                self.wfile.write(encoded)
        except (OSError, ValueError, TypeError, TimeoutError):
            return


class Server(socketserver.UnixStreamServer):
    allow_reuse_address = False
    request_queue_size = 8


def run() -> None:
    if os.geteuid() != BROKER_UID or os.getegid() != 974:
        raise RuntimeError("MICRO_DEV_BROKER_WRONG_IDENTITY")
    if os.environ.get("SPOT_V4_G1B_PUBLIC_SENDER_MODE") != "direct":
        raise RuntimeError("MICRO_DEV_REQUIRES_EXPLICIT_MARKET_ONLY_DIRECT_MODE")
    if not safe_runtime_root():
        raise RuntimeError("MICRO_DEV_UNTRUSTED_SOCKET_PARENT")
    umask = os.umask(0o117)
    try:
        with Server(str(SOCKET), Handler) as server:
            server.exchange_info = ExchangeInfoSingleflight()
            os.chmod(SOCKET, 0o660)
            os.umask(umask)
            print("MICRO_DEV_PUBLIC_GET_BROKER_READY uid=977 peer_uid=980 orders=NONE",flush=True)
            try:
                server.serve_forever(poll_interval=0.3)
            finally:
                SOCKET.unlink(missing_ok=True)
    finally:
        os.umask(umask)


if __name__ == "__main__":
    run()
