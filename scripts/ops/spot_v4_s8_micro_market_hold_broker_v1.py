#!/usr/bin/env python3
"""UID980-only, *non-networked* Micro market UDS — always deny real requests.

Permanent HOLD until a separately accepted real all-IP governor covers BS,
PAPER and Web public REST clients. Never import requests, urllib, or Binance.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import socketserver
import stat
import struct

BROKER_UID = 977
MICRO_PEER_UID = 980
SOCKET = Path("/run/bottrade-spot-public-market/micro/market.sock")
MAX_FRAME_BYTES = 65536
HOLD = {"ok": False, "reason": "GLOBAL_IP_GOVERNOR_HOLD"}


def peer_admitted(uid: object) -> bool:
    return type(uid) is int and uid == MICRO_PEER_UID


def safe_runtime_root(path: Path = SOCKET) -> bool:
    if path != SOCKET:
        return False
    try:
        parent = path.parent.lstat()
    except OSError:
        return False
    return (
        stat.S_ISDIR(parent.st_mode)
        and not stat.S_ISLNK(parent.st_mode)
        and parent.st_uid == BROKER_UID
        and parent.st_gid == 974
        and not parent.st_mode & 0o007
        and not path.exists()
        and not path.is_symlink()
    )


class DenyHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            self.request.settimeout(3)
            creds = self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            _pid, uid, _gid = struct.unpack("3i", creds)
            if not peer_admitted(uid):
                return
            packet = self.rfile.readline(MAX_FRAME_BYTES + 1)
            if not packet.endswith(b"\n") or len(packet) > MAX_FRAME_BYTES:
                return
            # No parsing or dispatch to an upstream request; all inputs HOLD.
            self.wfile.write(
                json.dumps(HOLD, separators=(",", ":")).encode("ascii") + b"\n"
            )
        except (OSError, TimeoutError, ValueError):
            return


class DenyServer(socketserver.UnixStreamServer):
    allow_reuse_address = False
    request_queue_size = 16


def run() -> None:
    if os.geteuid() != BROKER_UID or os.getegid() != 974:
        raise RuntimeError("MICRO_MARKET_BROKER_IDENTITY_UNTRUSTED")
    if not safe_runtime_root():
        raise RuntimeError("MICRO_MARKET_BROKER_SOCKET_PATH_UNTRUSTED")
    prior_umask = os.umask(0o117)  # socket mode 0660, no global traverse
    try:
        with DenyServer(str(SOCKET), DenyHandler) as server:
            os.chmod(SOCKET, 0o660)
            os.umask(prior_umask)
            print("MICRO_BROKER_HOLD_READY uid=977 peer_uid=980 market_requests=0",
                  flush=True)
            try:
                server.serve_forever(poll_interval=0.3)
            finally:
                SOCKET.unlink(missing_ok=True)
    finally:
        os.umask(prior_umask)


if __name__ == "__main__":
    run()
