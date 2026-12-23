"""S8 PUBLIC-market ONLY egress contract (INERT until independently deployed).

Must execute inside a separate non-root, credential-free gateway account.
The BS/PAPER service remains network-airgapped and must only reach a
narrowly-authorized Unix socket. This source file does not install such a socket.
"""
from __future__ import annotations

import json
import re
from typing import Any, Mapping

# Binance officially documents data-api.binance.vision as PUBLIC MARKET DATA ONLY.
# Do not substitute api.binance.com/api*.binance.com or an unrestricted proxy.
MARKET_DATA_ORIGIN = "https://data-api.binance.vision"
PUBLIC_PATH_PARAMS: dict[str, frozenset[str]] = {
    "/api/v3/exchangeInfo": frozenset(("symbol", "symbols", "permissions", "showPermissionSets", "symbolStatus")),
    "/api/v3/ticker/24hr": frozenset(("symbol", "symbols", "type")),
    "/api/v3/ticker": frozenset(("symbol", "symbols", "windowSize", "type")),
    "/api/v3/klines": frozenset(("symbol", "interval", "startTime", "endTime", "timeZone", "limit")),
    "/api/v3/aggTrades": frozenset(("symbol", "fromId", "startTime", "endTime", "limit")),
}
PARAM_NAME = re.compile(r"^[a-zA-Z][a-zA-Z0-9]{0,36}$")
MAX_PACKET_BYTES = 8192
MAX_RESPONSE_BYTES = 16 * 1024 * 1024
SECRET_WORDS = ("signature", "recvwindow", "apikey", "api_key", "api-secret",
                "secret", "token", "authorization", "password", "passphrase",
                "private", "credential", "cookie", "x-mbx", "listenkey")
SENSITIVE_REQUEST_FIELDS = frozenset((
    "headers", "header", "auth", "key", "credentials", "body", "data",
    "json", "url", "host", "origin", "proxy", "base_url", "baseUrl",
    "methodOverride", "allow_redirects",
))


class MarketOnlyRejected(ValueError):
    """Rejected before any request reaches the transport."""


# Binance publishes a few legitimate Spot markets whose ticker is not ASCII
# (for example 币安人生USDT). GET /api/v3/ticker accepts those tickers as raw
# UTF-8 and answers HTTP 400 -1100 for RFC 8259 \uXXXX escapes, so this one
# parameter keeps its canonical raw form. Everything else stays ASCII-only.
ROLLING_SYMBOLS_PATH = "/api/v3/ticker"
ROLLING_SYMBOL_MAX_CHARS = 64
ROLLING_SYMBOLS_MAX_ITEMS = 100


def _validate_rolling_symbols(value: Any) -> str:
    """Lock the rolling symbols parameter to a plain canonical JSON list."""
    if not isinstance(value, str) or not value or len(value) > 4096:
        raise MarketOnlyRejected("rolling symbols value invalid")
    try:
        parsed = json.loads(value)
    except (ValueError, TypeError) as exc:
        raise MarketOnlyRejected("rolling symbols JSON invalid") from exc
    if (not isinstance(parsed, list)
            or not 1 <= len(parsed) <= ROLLING_SYMBOLS_MAX_ITEMS
            or any(not isinstance(item, str) for item in parsed)):
        raise MarketOnlyRejected("rolling symbols list invalid")
    for symbol in parsed:
        if not 1 <= len(symbol) <= ROLLING_SYMBOL_MAX_CHARS:
            raise MarketOnlyRejected("rolling symbol length invalid")
        if any(ord(c) < 33 or ord(c) == 127 or c in '"\\'
               or 0xD800 <= ord(c) <= 0xDFFF for c in symbol):
            raise MarketOnlyRejected("rolling symbol characters invalid")
    canonical = json.dumps(parsed, separators=(",", ":"), ensure_ascii=False)
    if canonical != value:
        raise MarketOnlyRejected("rolling symbols not canonical")
    return canonical


def _validate_scalar(value: Any) -> str:
    if isinstance(value, bool) or value is None:
        raise MarketOnlyRejected("query value must be scalar")
    if isinstance(value, int):
        return str(value)
    if not isinstance(value, str):
        raise MarketOnlyRejected("query value type forbidden")
    if not value or len(value) > 4096 or any(ord(c) < 32 or ord(c) > 126 for c in value):
        raise MarketOnlyRejected("query value invalid")
    if "://" in value or "\\\\" in value or "\x7f" in value:
        raise MarketOnlyRejected("query value looks like URL/escape")
    return value


def public_request_path(packet: Mapping[str, Any]) -> tuple[str, dict[str, str]]:
    """Validate all client-controlled fields. NEVER forward arbitrary URLs or headers."""
    if not isinstance(packet, dict):
        raise MarketOnlyRejected("packet must be object")
    if len(json.dumps(packet, separators=(",", ":"), ensure_ascii=True).encode()) > MAX_PACKET_BYTES:
        raise MarketOnlyRejected("oversized packet")
    keys = set(packet)
    if keys != {"method", "path", "params"}:
        raise MarketOnlyRejected("unsupported packet fields")
    if packet["method"] != "GET" or not isinstance(packet["path"], str):
        raise MarketOnlyRejected("GET only")
    path = packet["path"]
    if path not in PUBLIC_PATH_PARAMS:
        raise MarketOnlyRejected("not a market-only endpoint")
    params = packet["params"]
    if not isinstance(params, dict):
        raise MarketOnlyRejected("params must be object")
    out = {}
    for key, value in params.items():
        if not isinstance(key, str) or not PARAM_NAME.fullmatch(key):
            raise MarketOnlyRejected("query key invalid")
        if key not in PUBLIC_PATH_PARAMS[path] or any(word in key.lower() for word in SECRET_WORDS):
            raise MarketOnlyRejected("unsupported or auth query key")
        if key == "symbols" and path == ROLLING_SYMBOLS_PATH:
            out[key] = _validate_rolling_symbols(value)
            continue
        out[key] = _validate_scalar(value)
    return path, out


def fetch_public_json(packet: Mapping[str, Any], *, session: Any, on_response: Any = None) -> Any:
    """Bounded GET, no auth or proxies, no redirect; session must be isolated.

    External caller must ensure session.trust_env=False, no credentials, TLS
    verification, and no user-supplied adapter/proxy. A privileged sandbox with
    direct market Internet access must NOT use this as sole egress control.
    """
    path, params = public_request_path(packet)
    if getattr(session, "trust_env", True) is not False:
        raise MarketOnlyRejected("transport inherits environment proxies/credentials")
    if getattr(session, "auth", None) is not None:
        raise MarketOnlyRejected("authenticated transport prohibited")
    if getattr(session, "proxies", None):
        raise MarketOnlyRejected("proxy-capable transport prohibited")
    if getattr(session, "cert", None) is not None:
        raise MarketOnlyRejected("client certificates prohibited")
    if getattr(session, "cookies", None):
        raise MarketOnlyRejected("cookies prohibited")
    transport_headers = getattr(session, "headers", {})
    if (not isinstance(transport_headers, Mapping) or
            any(str(k).lower() not in ("user-agent", "accept", "accept-encoding", "connection")
                for k in transport_headers)):
        raise MarketOnlyRejected("unexpected transport headers")
    # No request headers are accepted from the caller. No signed endpoint.
    response = session.get(
        MARKET_DATA_ORIGIN + path,
        params=params,
        headers={"Accept": "application/json"},
        allow_redirects=False,
        verify=True,
        timeout=(3, 8),
        stream=True,
    )
    try:
        # The actual outbound sender reconciles every upstream attempt before
        # interpreting the payload. No caller-supplied response headers.
        if on_response is not None:
            on_response(response.status_code, response.headers)
        if not isinstance(response.status_code, int) or response.status_code != 200:
            raise MarketOnlyRejected("upstream status not 200, redirects forbidden")
        content_type = str(response.headers.get("Content-Type", "")).lower().split(";", 1)[0]
        if content_type != "application/json":
            raise MarketOnlyRejected("non-JSON response")
        n = 0
        chunks = []
        for chunk in response.iter_content(chunk_size=65536):
            if not isinstance(chunk, bytes):
                raise MarketOnlyRejected("upstream chunk invalid")
            n += len(chunk)
            if n > MAX_RESPONSE_BYTES:
                raise MarketOnlyRejected("upstream response too large")
            chunks.append(chunk)
        try:
            return json.loads(b"".join(chunks))
        except (ValueError, UnicodeError) as exc:
            raise MarketOnlyRejected("malformed upstream JSON") from exc
    finally:
        response.close()


def parse_untrusted_packet(raw: bytes) -> dict[str, Any]:
    if not isinstance(raw, bytes) or len(raw) > MAX_PACKET_BYTES:
        raise MarketOnlyRejected("invalid frame length")
    try:
        obj = json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise MarketOnlyRejected("malformed frame") from exc
    public_request_path(obj)
    return obj
