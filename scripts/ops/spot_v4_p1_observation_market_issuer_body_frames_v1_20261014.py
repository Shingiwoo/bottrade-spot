"""P1 nonroot market-issuer source: carry actual Binance decoded body to root.

This is the candidate DATA PLANE producer, not an approval/signer/socket
listener. A future independently reviewed dedicated nonroot issuer service
must own the real AF_UNIX socket. Root MUST pin that peer's kernel identity
and release, challenge, and recompute rows/native HTF from returned body.
Neither client-supplied hashes nor this module's content check authorize Stage.

Only bounded credentialless fixed Binance public-market GETs; import is inert.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
import os
import re
from typing import Any, Mapping

from screener_v33.spot_v4.native_htf_structure_v1 import HTF_SPECS
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MARKET_DATA_ORIGIN, fetch_public_json,
)
from scripts.ops.spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014 import (
    _asof, select_closed_from_canonical_binance_response,
)
from scripts.ops.spot_v4_s8_p1_g211_market_http_body_observer_20261014 import (
    _CapturedSession,
)

MODEL = "SPOT_V4_P1_OBSERVATION_MARKET_ISSUER_BODY_FRAMES_V1"
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
SYMBOL = re.compile(r"[A-Z0-9]{3,20}\Z")
# A frame will be transmitted via future dedicated SOCK_SEQPACKET protocol,
# not legacy T17 Stage 16-KiB frame. Root receiver must enforce same bounds.
MAX_DECODED_BODY_PER_FRAME = 131072
MAX_CANONICAL_FRAME_BYTES = 200000
EXPECTED_FRAMES = frozenset(HTF_SPECS)


class IssuerBodyRejected(ValueError):
    """Public market response is malformed or has no bounded original body."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          allow_nan=False, ensure_ascii=True).encode("ascii")
    except (ValueError, TypeError, UnicodeError) as exc:
        raise IssuerBodyRejected("ISSUER_CANONICAL_JSON_INVALID") from exc


def _decode_frame(frame: Mapping[str, Any], *, nonce: str,
                  symbol: str, asof: str, interval: str) -> list:
    """Root-review reusable DATA validation, without peer authentication.

    A root consumer must verify kernel sender provenance on its own trusted
    socket, not take an application-supplied peer claim or signed=true flag.
    """
    if not isinstance(frame, Mapping) or set(frame) != {
        "model", "run_challenge_sha256", "symbol", "market_data_as_of",
        "interval", "request", "request_packet_sha256", "http_status",
        "response_content_type", "decoded_http_body_sha256",
        "decoded_http_body_bytes", "decoded_http_body_b64",
    }:
        raise IssuerBodyRejected("ISSUER_FRAME_SCHEMA_DRIFT")
    if (frame["model"] != MODEL or frame["run_challenge_sha256"] != nonce
            or frame["symbol"] != symbol or frame["market_data_as_of"] != asof
            or frame["interval"] != interval
            or type(frame["http_status"]) is not int
            or frame["http_status"] != 200
            or frame["response_content_type"] != "application/json"):
        raise IssuerBodyRejected("ISSUER_FRAME_BOUNDARY_MISMATCH")
    required = {
        "method": "GET", "path": "/api/v3/klines",
        "params": {
            "symbol": symbol, "interval": interval,
            "limit": str(int(HTF_SPECS[interval]["limit"]) + 2),
            "endTime": str(int(_asof(asof).timestamp() * 1000)),
        },
    }
    if frame["request"] != required:
        raise IssuerBodyRejected("ISSUER_FIXED_BINANCE_REQUEST_DRIFT")
    if not isinstance(frame["request_packet_sha256"], str) or (
            frame["request_packet_sha256"] != hashlib.sha256(
                _canonical(required)).hexdigest()):
        raise IssuerBodyRejected("ISSUER_REQUEST_DIGEST_MISMATCH")
    encoded = frame["decoded_http_body_b64"]
    if not isinstance(encoded, str) or len(encoded) > 180000:
        raise IssuerBodyRejected("ISSUER_BODY_ENCODED_SIZE_EXCEEDED")
    try:
        body = base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise IssuerBodyRejected("ISSUER_BODY_BASE64_INVALID") from exc
    if (not 1 <= len(body) <= MAX_DECODED_BODY_PER_FRAME
            or type(frame["decoded_http_body_bytes"]) is not int
            or frame["decoded_http_body_bytes"] != len(body)
            or frame["decoded_http_body_sha256"] != hashlib.sha256(body).hexdigest()
            or base64.b64encode(body).decode("ascii") != encoded):
        raise IssuerBodyRejected("ISSUER_ORIGINAL_BODY_DIGEST_DRIFT")
    try:
        def no_dupes(pairs):
            out = {}
            for key, val in pairs:
                if key in out:
                    raise IssuerBodyRejected("ISSUER_BODY_DUPLICATE_JSON_KEY")
                out[key] = val
            return out
        def no_const(_):
            raise IssuerBodyRejected("ISSUER_BODY_NONFINITE_NUMBER")
        data = json.loads(body, object_pairs_hook=no_dupes,
                          parse_constant=no_const)
    except (UnicodeError, ValueError) as exc:
        if isinstance(exc, IssuerBodyRejected):
            raise
        raise IssuerBodyRejected("ISSUER_ORIGINAL_BODY_BAD_JSON") from exc
    if (not isinstance(data, list)
            or len(data) != int(HTF_SPECS[interval]["limit"]) + 2):
        raise IssuerBodyRejected("ISSUER_CANONICAL_PAGE_LENGTH_DRIFT")
    if len(_canonical(frame)) > MAX_CANONICAL_FRAME_BYTES:
        raise IssuerBodyRejected("ISSUER_BODY_FRAME_EXCEEDS_WIRE_LIMIT")
    return data


def decode_issuer_body_frames_untrusted(
    *, frames: Mapping[str, Any], challenge_sha256: str,
    symbol: str, market_data_as_of: str,
) -> dict[str, Any]:
    """Validate original response bytes, *not* trusted issuer identity.

    Root needs independent origin attestation; never accept extra frames,
    client asserted peer credentials, or partial candle timeframes.
    """
    if (not isinstance(challenge_sha256, str)
            or not HEX64.fullmatch(challenge_sha256)
            or not isinstance(symbol, str) or not SYMBOL.fullmatch(symbol)
            or not isinstance(frames, Mapping) or set(frames) != EXPECTED_FRAMES):
        raise IssuerBodyRejected("ISSUER_BUNDLE_SCOPE_INVALID")
    stamp = _asof(market_data_as_of)
    if stamp.second or stamp.microsecond:
        raise IssuerBodyRejected("ISSUER_NON_MINUTE_BOUNDARY")
    parsed = {}
    for tf in HTF_SPECS:
        parsed[tf] = _decode_frame(
            frames[tf], nonce=challenge_sha256, symbol=symbol,
            asof=market_data_as_of, interval=tf,
        )
    checked = select_closed_from_canonical_binance_response(
        symbol=symbol, market_data_as_of=market_data_as_of,
        raw_responses=parsed,
    )
    # The root must recompute closed rows and Native HTF, not rely on this
    # content-only result or a claimed fixture issuer identity.
    return {
        "model": MODEL,
        "status": "PUBLIC_BINANCE_ORIGINAL_BODIES_CONTENT_MATCH_ONLY",
        "symbol": symbol,
        "market_data_as_of": market_data_as_of,
        "challenge_sha256": challenge_sha256,
        "original_response_frame_count": len(frames),
        "closed_integrity_status": checked["closed_integrity"]["status"],
        "issuer_process_authenticated": False,
        "root_native_htf_authenticated": False,
        "root_stage_fact_authenticated": False,
        "root_prior_verified": False,
        "root_native_commit_signed": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def fetch_issuer_body_frames_nonroot(
    *, symbol: str, market_data_as_of: str, challenge_sha256: str,
    credentialless_session: Any,
) -> dict[str, dict[str, Any]]:
    """Real fixed public HTTPS data fetch. Root REFUSED. No IO on import.

    Intentionally requires a caller-supplied root *challenge*, which must be
    matched by independently trusted root reservation + process identity.
    The challenge alone cannot authenticate the market issuer.
    """
    if os.geteuid() == 0:
        raise IssuerBodyRejected("ISSUER_REFUSES_ROOT")
    if (not isinstance(challenge_sha256, str)
            or not HEX64.fullmatch(challenge_sha256)
            or not isinstance(symbol, str) or not SYMBOL.fullmatch(symbol)):
        raise IssuerBodyRejected("ISSUER_REQUEST_SCHEMA_INVALID")
    asof = _asof(market_data_as_of)
    now = datetime.now(timezone.utc)
    if (asof > now or (now - asof).total_seconds() > 300
            or asof.second or asof.microsecond):
        raise IssuerBodyRejected("ISSUER_MARKET_TIME_INVALID")
    capture = _CapturedSession(credentialless_session)
    frames = {}
    for tf, spec in HTF_SPECS.items():
        request = {
            "method": "GET", "path": "/api/v3/klines",
            "params": {
                "symbol": symbol, "interval": tf,
                "limit": str(int(spec["limit"]) + 2),
                "endTime": str(int(asof.timestamp() * 1000)),
            },
        }
        raw = fetch_public_json(request, session=capture)
        observed = capture.captured[-1]
        body = b"".join(observed.chunks)
        if len(body) > MAX_DECODED_BODY_PER_FRAME:
            raise IssuerBodyRejected("ISSUER_HTTP_BODY_OVERSIZE")
        frame = {
            "model": MODEL,
            "run_challenge_sha256": challenge_sha256,
            "symbol": symbol,
            "market_data_as_of": market_data_as_of,
            "interval": tf,
            "request": request,
            "request_packet_sha256": hashlib.sha256(
                _canonical(request)).hexdigest(),
            "http_status": observed.status_code,
            "response_content_type": str(observed.headers.get(
                "Content-Type", "")).split(";", 1)[0].lower(),
            "decoded_http_body_sha256": observed.body_sha256.hexdigest(),
            "decoded_http_body_bytes": observed.body_bytes,
            "decoded_http_body_b64": base64.b64encode(body).decode("ascii"),
        }
        if _decode_frame(
            frame, nonce=challenge_sha256, symbol=symbol,
            asof=market_data_as_of, interval=tf,
        ) != raw:
            raise IssuerBodyRejected("ISSUER_PARSED_HTTP_BODY_DRIFT")
        frames[tf] = frame
    decode_issuer_body_frames_untrusted(
        frames=frames, challenge_sha256=challenge_sha256,
        symbol=symbol, market_data_as_of=market_data_as_of,
    )
    return frames
