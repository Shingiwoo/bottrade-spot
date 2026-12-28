"""Candidate-only Unix transport for Binance public-market data.

S8 opt-in MUST NOT fallback to the network-capable legacy HTTP client.
No order, account, arbitrary URL, host, credentials or redirect support.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import stat
import struct
from typing import Any, Mapping

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MarketOnlyRejected, MAX_PACKET_BYTES, MAX_RESPONSE_BYTES, public_request_path,
)

SOCKET_ENV = "SPOT_V4_S8_PUBLIC_MARKET_SOCKET"
BROKER_UID_ENV = "SPOT_V4_S8_MARKET_BROKER_UID"
MAX_FRAME_BYTES = MAX_RESPONSE_BYTES + 2048


def trusted_socket_path(value: str) -> Path:
    path = Path(value)
    if not value or not path.is_absolute() or ".." in path.parts or len(value) > 220:
        raise MarketOnlyRejected("public market socket path invalid")
    # Prevent arbitrary sockets under /tmp or legacy mutable research trees.
    if not path.is_relative_to(Path("/run/bottrade-spot-public-market")):
        raise MarketOnlyRejected("public market socket path outside dedicated runtime")
    parent = path.parent
    try:
        pm = parent.lstat()
        sm = path.lstat()
    except OSError as exc:
        raise MarketOnlyRejected("public market socket unavailable") from exc
    if (not stat.S_ISDIR(pm.st_mode) or stat.S_ISLNK(pm.st_mode)
            or pm.st_mode & 0o007 or not stat.S_ISSOCK(sm.st_mode)
            or stat.S_ISLNK(sm.st_mode) or sm.st_mode & 0o007):
        raise MarketOnlyRejected("public market socket boundary untrusted")
    return path


def get_public_market_json(path: str, params: Mapping[str, Any] | None,
                           *, environment: Mapping[str, str] | None = None) -> Any:
    env = os.environ if environment is None else environment
    if not env.get("SPOT_V4_S8_TRUSTED_CODE_ROOT"):
        raise MarketOnlyRejected("not S8 opted in")
    uid_text = env.get(BROKER_UID_ENV, "")
    if not uid_text.isdecimal() or int(uid_text) == 0:
        raise MarketOnlyRejected("dedicated nonroot broker UID not configured")
    uid = int(uid_text)
    requested_params = {} if params is None else dict(params)
    # Binance includes symbols with Unicode characters in legitimate USDT
    # markets. The upstream rolling-ticker endpoint accepts them as raw UTF-8
    # and rejects \uXXXX escapes with HTTP 400 -1100 (Illegal characters).
    # Keep the exact canonical JSON form: the contract validates it strictly
    # and the broker forwards it percent-encoded by the HTTP client.
    if path == "/api/v3/ticker" and "symbols" in requested_params:
        raw_symbols = requested_params["symbols"]
        if not isinstance(raw_symbols, str):
            raise MarketOnlyRejected("rolling symbols must be JSON string")
        try:
            parsed_symbols = json.loads(raw_symbols)
        except (ValueError, TypeError) as exc:
            raise MarketOnlyRejected("rolling symbols JSON invalid") from exc
        if (not isinstance(parsed_symbols, list)
                or not 1 <= len(parsed_symbols) <= 100
                or any(not isinstance(v, str) or not v or len(v) > 64
                       for v in parsed_symbols)):
            raise MarketOnlyRejected("rolling symbols list invalid")
        requested_params["symbols"] = json.dumps(
            parsed_symbols, separators=(",", ":"), ensure_ascii=False,
        )
    permitted_path, permitted_params = public_request_path({
        "method": "GET", "path": path, "params": requested_params,
    })
    # Binance includes permissionSets by default. The complete exchangeInfo
    # reply now exceeds our intentional 16 MiB broker cap. Only the isolated S8
    # Unix client opts out of this unused field; status, trading eligibility,
    # order types, quote/base assets and filters remain in the public response.
    # Preserve an explicit caller preference and never relax the response cap.
    if permitted_path == "/api/v3/exchangeInfo":
        permitted_params.setdefault("showPermissionSets", "false")
    socket_path = trusted_socket_path(env.get(SOCKET_ENV, ""))
    payload = json.dumps(
        {"method": "GET", "path": permitted_path, "params": permitted_params},
        separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8") + b"\n"
    if len(payload) > MAX_PACKET_BYTES:
        raise MarketOnlyRejected("market request too large")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(12)
        sock.connect(str(socket_path))
        peer = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        _, peer_uid, _ = struct.unpack("3i", peer)
        if peer_uid != uid:
            raise MarketOnlyRejected("market broker UID mismatch")
        sock.sendall(payload)
        out = bytearray()
        while len(out) <= MAX_FRAME_BYTES:
            part = sock.recv(min(65536, MAX_FRAME_BYTES + 1 - len(out)))
            if not part:
                break
            out.extend(part)
            if b"\n" in part:
                break
        if len(out) > MAX_FRAME_BYTES or not out.endswith(b"\n"):
            raise MarketOnlyRejected("missing or oversized broker response")
        if out.count(b"\n") != 1:
            raise MarketOnlyRejected("multiple broker frames")
    try:
        response = json.loads(out)
    except (ValueError, UnicodeError) as exc:
        raise MarketOnlyRejected("malformed broker JSON") from exc
    if (not isinstance(response, dict) or response.get("ok") is not True
            or set(response) != {"ok", "data"}):
        raise MarketOnlyRejected("broker rejected or malformed public data")
    return response["data"]
