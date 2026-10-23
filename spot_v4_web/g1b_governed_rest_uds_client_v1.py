"""Exclusive governed Web Spot REST UDS client, not enabled by default.

The only eventual sender is an operator-attested UID977 market-only broker.
If the socket is absent/invalid, this module MUST fail closed; direct
urllib fallback would bypass the whole-IP governor.
"""
from __future__ import annotations

from email.message import Message
import binascii
from io import BytesIO
import json
import os
import socket
import struct
import subprocess
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urlsplit
from urllib.request import Request

UDS_SOCKET = "/run/bottrade-spot-public-market/governor-web/market.sock"
UNIFIED_SOCKET = "/run/bottrade-spot-public-market/governor-all/market.sock"
UNIFIED_SERVICE = "spot-v4-s8-global-market-egress-hold.service"
BROKER_UID = 977
MAX_QUERY_BYTES = 3000
MAX_RESPONSE_BYTES = 12 * 1024 * 1024
MAX_FRAME_BYTES = MAX_RESPONSE_BYTES + 1024
ALLOWED_ORIGINS = frozenset({"api.binance.com", "data-api.binance.vision"})
ALLOWED_ENDPOINTS = {
    "/api/v3/exchangeInfo": frozenset(),
    "/api/v3/klines": frozenset({"symbol", "interval", "limit"}),
    "/api/v3/ticker/price": frozenset({"symbol", "symbolStatus"}),
}
ALLOWED_RESPONSE_HEADERS = frozenset({
    "content-type", "retry-after", "x-mbx-used-weight-1m",
})


class WebGovernorUnavailable(OSError):
    """No direct Binance REST fallback may occur."""


class GovernedResponse(BytesIO):
    def __init__(self, body: bytes, *, original_url: str, headers: Message):
        super().__init__(body)
        self.status = 200
        self.code = 200
        self.headers = headers
        self.url = original_url

    def geturl(self) -> str:
        return self.url

    def info(self) -> Message:
        return self.headers

    def getcode(self) -> int:
        return self.status


def approved_public_request(request: Request) -> tuple[str, dict[str, str]]:
    if not isinstance(request, Request) or request.get_method() != "GET":
        raise WebGovernorUnavailable("WEB_GOVERNOR_GET_ONLY")
    url = request.full_url
    if len(url) > MAX_QUERY_BYTES:
        raise WebGovernorUnavailable("WEB_GOVERNOR_OVERSIZE_URL")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc not in ALLOWED_ORIGINS
            or parsed.username or parsed.password or parsed.port
            or parsed.fragment or parsed.path not in ALLOWED_ENDPOINTS):
        raise WebGovernorUnavailable("WEB_GOVERNOR_UNAPPROVED_ORIGIN_OR_ROUTE")
    try:
        pairs = parse_qsl(parsed.query, strict_parsing=True, keep_blank_values=True)
        params = dict(pairs)
        if len(pairs) != len(params):
            raise ValueError("duplicate query param")
    except ValueError as exc:
        raise WebGovernorUnavailable("WEB_GOVERNOR_INVALID_QUERY") from exc
    if not set(params).issubset(ALLOWED_ENDPOINTS[parsed.path]):
        raise WebGovernorUnavailable("WEB_GOVERNOR_UNAPPROVED_PARAMETER")
    if parsed.path == "/api/v3/klines":
        if set(params) != {"symbol", "interval", "limit"}:
            raise WebGovernorUnavailable("WEB_GOVERNOR_KLINES_PARAM_SET")
        if not params["symbol"].isalnum() or not 2 <= len(params["symbol"]) <= 20:
            raise WebGovernorUnavailable("WEB_GOVERNOR_INVALID_SYMBOL")
        if params["interval"] not in {"1m","3m","5m","15m","30m","1h","2h","4h","6h","8h","12h","1d","3d","1w","1M"}:
            raise WebGovernorUnavailable("WEB_GOVERNOR_INVALID_INTERVAL")
        if not params["limit"].isdigit() or not 1 <= int(params["limit"]) <= 1000:
            raise WebGovernorUnavailable("WEB_GOVERNOR_INVALID_LIMIT")
    if parsed.path == "/api/v3/ticker/price":
        if not params or "symbol" not in params or not params["symbol"].isalnum():
            raise WebGovernorUnavailable("WEB_GOVERNOR_TICKER_NEEDS_SYMBOL")
        if "symbolStatus" in params and params["symbolStatus"] != "TRADING":
            raise WebGovernorUnavailable("WEB_GOVERNOR_INVALID_TICKER_STATUS")
    return parsed.path, params


def _unified_gateway_pid_verified(pid: int) -> bool:
    if type(pid) is not int or pid <= 1:
        return False
    try:
        result = subprocess.run(
            ["/usr/bin/systemctl","show",UNIFIED_SERVICE,
             "-p","MainPID","-p","ActiveState","--no-pager"],
            capture_output=True,text=True,timeout=3,check=True,
            env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
        )
        fields=dict(row.split("=",1) for row in result.stdout.splitlines() if "=" in row)
        return fields.get("ActiveState")=="active" and fields.get("MainPID")==str(pid)
    except (OSError,ValueError,subprocess.SubprocessError):
        return False


def open_governed(request: Request, *, timeout: float,
                  unified: bool = False) -> GovernedResponse:
    """Request exactly once via kernel-verified local market-only egress."""
    path, params = approved_public_request(request)
    if type(timeout) not in (int, float) or not 0 < timeout <= 15:
        raise WebGovernorUnavailable("WEB_GOVERNOR_TIMEOUT_NOT_BOUNDED")
    packet = json.dumps(
        {"method": "GET", "path": path, "params": params},
        sort_keys=True, separators=(",", ":")).encode() + b"\n"
    if len(packet) > 4096:
        raise WebGovernorUnavailable("WEB_GOVERNOR_FRAME_TOO_LARGE")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(timeout)
            conn.connect(UNIFIED_SOCKET if unified else UDS_SOCKET)
            creds = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            pid, uid, gid = struct.unpack("3i", creds)
            if uid != BROKER_UID or (unified and (
                    gid != 971 or not _unified_gateway_pid_verified(pid))):
                raise WebGovernorUnavailable("WEB_GOVERNOR_SERVER_IDENTITY_MISMATCH")
            conn.sendall(packet)
            chunks = bytearray()
            while len(chunks) <= MAX_FRAME_BYTES:
                chunk = conn.recv(min(65536, MAX_FRAME_BYTES + 1 - len(chunks)))
                if not chunk:
                    break
                chunks.extend(chunk)
                if chunk.endswith(b"\n"):
                    break
            if not chunks.endswith(b"\n") or len(chunks) > MAX_FRAME_BYTES:
                raise WebGovernorUnavailable("WEB_GOVERNOR_RESPONSE_INVALID_SIZE")
        doc = json.loads(chunks)
    except (OSError, ValueError, TypeError) as exc:
        raise WebGovernorUnavailable("WEB_GOVERNOR_SOCKET_UNAVAILABLE") from exc
    if not isinstance(doc, dict) or set(doc) != {"status", "headers", "body"}:
        raise WebGovernorUnavailable("WEB_GOVERNOR_RESPONSE_SCHEMA_INVALID")
    status, raw_headers, body = doc["status"], doc["headers"], doc["body"]
    if type(status) is not int or status not in (200, 418, 429, 503):
        raise WebGovernorUnavailable("WEB_GOVERNOR_RESPONSE_STATUS_UNTRUSTED")
    if (not isinstance(raw_headers, dict) or
            any(not isinstance(k, str) or k.lower() not in ALLOWED_RESPONSE_HEADERS or
                not isinstance(v, str) or len(v) > 100
                for k, v in raw_headers.items())):
        raise WebGovernorUnavailable("WEB_GOVERNOR_RESPONSE_HEADERS_UNTRUSTED")
    headers = Message()
    for k,v in raw_headers.items():
        headers[k]=v
    if status != 200:
        # HTTPError retains actual rate-limit headers for existing backoff.
        raise HTTPError(request.full_url, status, "GOVERNED_PUBLIC_REST_HOLD", headers, None)
    if headers.get("Content-Type", "").split(";",1)[0].lower() != "application/json":
        raise WebGovernorUnavailable("WEB_GOVERNOR_UNTRUSTED_CONTENT_TYPE")
    if not isinstance(body, str):
        raise WebGovernorUnavailable("WEB_GOVERNOR_UNTRUSTED_BODY")
    # The eventual broker promises JSON bodies. Bound post-decoding size.
    import base64
    try:
        data = base64.b64decode(body, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise WebGovernorUnavailable("WEB_GOVERNOR_INVALID_BODY") from exc
    if len(data) > MAX_RESPONSE_BYTES:
        raise WebGovernorUnavailable("WEB_GOVERNOR_OVERSIZED_BODY")
    try:
        json.loads(data)
    except ValueError as exc:
        raise WebGovernorUnavailable("WEB_GOVERNOR_NON_JSON_BODY") from exc
    return GovernedResponse(data, original_url=request.full_url, headers=headers)
