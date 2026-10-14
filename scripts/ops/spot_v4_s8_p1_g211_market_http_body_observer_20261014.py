"""G2.11 source-only one-shot public Binance body provenance observer.

No root service, no listener, no signing, no protected owner state, no orders.
This does NOT authenticate a separate immutable market issuer or root broker.
It captures the bytes yielded by Requests.iter_content (decoded HTTP body),
not literal TLS records or transfer-encoded bytes. The public-market-only
egress contract retains authority for allowed URL, params, TLS and redirects.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
import re
from typing import Any, Mapping

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MARKET_DATA_ORIGIN, fetch_public_json,
)
from screener_v33.spot_v4.native_htf_structure_v1 import (
    HTF_SPECS, build_native_htf_structure,
)
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from scripts.ops.spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014 import (
    _asof, select_closed_from_canonical_binance_response,
    verify_g28_g210_one_hour_boundary_test_only,
)

MODEL = "SPOT_V4_P1_G211_MARKET_HTTP_BODY_RESEARCH_OBSERVATION_V1"
SYMBOL_RE = re.compile(r"[A-Z0-9]{3,20}\Z")


class MarketBodyObservationRejected(ValueError):
    """No market body provenance can be asserted from this request."""


class _CapturedResponse:
    def __init__(self, original):
        self.original = original
        self.body_sha256 = hashlib.sha256()
        self.body_bytes = 0
        self.chunks = []

    @property
    def status_code(self):
        return self.original.status_code

    @property
    def headers(self):
        return self.original.headers

    def iter_content(self, chunk_size=65536):
        for chunk in self.original.iter_content(chunk_size=chunk_size):
            if not isinstance(chunk, bytes):
                raise MarketBodyObservationRejected("RESPONSE_BODY_NOT_BYTES")
            self.body_bytes += len(chunk)
            self.body_sha256.update(chunk)
            self.chunks.append(chunk)
            yield chunk

    def close(self):
        self.original.close()


class _CapturedSession:
    """Conforms to existing market-only session checks; delegates GET."""

    def __init__(self, session):
        self.session = session
        self.captured = []
        for attr in ("trust_env", "auth", "proxies", "headers", "cookies", "cert"):
            setattr(self, attr, getattr(session, attr, None))

    def get(self, url, **kwargs):
        # The canonical egress contract already fixes the only allowed host;
        # keep explicit reject to prevent this observer becoming generic HTTP.
        if not url.startswith(MARKET_DATA_ORIGIN + "/api/v3/klines"):
            raise MarketBodyObservationRejected("MARKET_OBSERVER_URL_SCOPE")
        if (kwargs.get("allow_redirects") is not False
                or kwargs.get("verify") is not True
                or kwargs.get("stream") is not True):
            raise MarketBodyObservationRejected("MARKET_OBSERVER_TLS_SCOPE")
        received = _CapturedResponse(self.session.get(url, **kwargs))
        self.captured.append(received)
        return received


def observe_market_body_research_once(
    *, symbol: str, market_data_as_of: str, session: Any,
) -> dict[str, Any]:
    """No write. Follow the exact 1h/4h/1d canonical GET limit+2 path.

    Public HTTPS-body hash is useful forensic evidence, but NEVER a trusted
    signature of market issuer identity. Root must have independent fixed
    UDS/process provenance and private receipt key before acceptance.
    """
    if os.geteuid() == 0:
        raise MarketBodyObservationRejected("RESEARCH_OBSERVER_REFUSES_ROOT")
    if not isinstance(symbol, str) or not SYMBOL_RE.fullmatch(symbol):
        raise MarketBodyObservationRejected("RESEARCH_SYMBOL_INVALID")
    asof = _asof(market_data_as_of)
    now = datetime.now(timezone.utc)
    if (asof > now or (now - asof).total_seconds() > 300
            or asof.second or asof.microsecond):
        raise MarketBodyObservationRejected("RESEARCH_ASOF_NOT_CURRENT")
    asof_ms = int(asof.timestamp() * 1000)
    client = _CapturedSession(session)
    raw = {}
    request_evidence = {}
    for tf, spec in HTF_SPECS.items():
        packet = {
            "method": "GET", "path": "/api/v3/klines",
            "params": {
                "symbol": symbol, "interval": tf,
                "limit": str(int(spec["limit"]) + 2),
                "endTime": str(asof_ms),
            },
        }
        packet_bytes = json.dumps(
            packet, separators=(",", ":"), sort_keys=True, ensure_ascii=True,
        ).encode("ascii")
        data = fetch_public_json(packet, session=client)
        if (not isinstance(data, list)
                or len(client.captured) != len(raw) + 1):
            raise MarketBodyObservationRejected("RESEARCH_RESPONSE_INVALID")
        response = client.captured[-1]
        original_body = b"".join(response.chunks)
        try:
            parsed = json.loads(original_body)
        except (ValueError, UnicodeError) as exc:
            raise MarketBodyObservationRejected("RESEARCH_CAPTURE_INVALID") from exc
        if parsed != data:
            raise MarketBodyObservationRejected("RESEARCH_HTTP_BODY_PARSED_DRIFT")
        request_evidence[tf] = {
            "method": "GET", "origin": MARKET_DATA_ORIGIN,
            "path": packet["path"], "params": packet["params"],
            "canonical_packet_sha256": hashlib.sha256(packet_bytes).hexdigest(),
            "decoded_http_body_sha256": response.body_sha256.hexdigest(),
            "decoded_http_body_bytes": response.body_bytes,
            "http_status": response.status_code,
            "response_content_type": str(
                response.headers.get("Content-Type", "")
            ).split(";", 1)[0].lower(),
        }
        raw[tf] = data

    checked = select_closed_from_canonical_binance_response(
        symbol=symbol, market_data_as_of=market_data_as_of,
        raw_responses=raw,
    )
    from screener_v33.client import klines_to_frame
    import pandas as pd

    class _ObservedClient:
        def get_klines(self, this_symbol, tf, limit, as_of=None):
            if (this_symbol != symbol or tf not in HTF_SPECS
                    or limit != HTF_SPECS[tf]["limit"]
                    or pd.Timestamp(as_of).to_pydatetime() != asof):
                raise MarketBodyObservationRejected("RESEARCH_NATIVE_REQUEST_DRIFT")
            return klines_to_frame(raw[tf], pd.Timestamp(asof), limit)

    native = build_native_htf_structure(
        client=_ObservedClient(), symbol=symbol,
        as_of=market_data_as_of,
    )
    if (native.get("status") != "PASS"
            or native.get("complete") is not True
            or native.get("causal_boundary_verified") is not True):
        raise MarketBodyObservationRejected("RESEARCH_NATIVE_HTF_INCOMPLETE")

    # The existing native cutoff must match the inclusive Binance close, not
    # the exclusive closed-1h Stage time. Check exact +1ms relationship.
    latest = checked["closed_integrity"]["timeframes"]["1h"]
    stage_boundary = datetime.fromtimestamp(
        latest["latest_closed_boundary_ms"] / 1000, timezone.utc
    ).isoformat()
    verify_g28_g210_one_hour_boundary_test_only(
        checked_raw=checked["closed_integrity"],
        g28_native_1h_closed_at=native["closed_bar_cutoffs"]["1h"],
        g210_current_closed_1h_at=stage_boundary,
    )
    for tf in HTF_SPECS:
        if checked["raw_response_descriptors"][tf]["raw_response_count"] != (
                HTF_SPECS[tf]["limit"] + 2):
            raise MarketBodyObservationRejected("RESEARCH_CANONICAL_RAW_COUNT_MISMATCH")

    result = {
        "model": MODEL,
        "status": "LIVE_PUBLIC_BODY_TO_NATIVE_HTF_RESEARCH_ONLY",
        "symbol": symbol,
        "market_data_as_of": market_data_as_of,
        "body_request_evidence": request_evidence,
        "parsed_raw_response_descriptors": checked["raw_response_descriptors"],
        "closed_page_integrity": checked["closed_integrity"]["status"],
        "native_htf_sha256": _digest(native),
        "native_closed_bar_cutoffs": native["closed_bar_cutoffs"],
        "native_htf_complete": True,
        "market_issuer_authenticated": False,
        "protected_owner_provenance_authenticated": False,
        "protected_prior_ledger_authenticated": False,
        "root_solo_writer_proven": False,
        "root_commit_signed": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    # Single transport-to-native content commitment, NOT issuer authentication.
    canonical = json.dumps(
        result, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    ).encode("ascii")
    result["observation_commitment_sha256"] = hashlib.sha256(canonical).hexdigest()
    return result


def main(argv: list[str] | None = None) -> int:
    """Explicit opt-in ONE-TIME NONROOT public-data probe for reviewers.

    No daemon, no cron, no credentials, no persistence, no integration with
    BS runtime. All three GET requests are bounded by existing egress limits.
    """
    import argparse
    from scripts.ops.spot_v4_s8_public_market_unix_broker_v1 import (
        credentialless_session,
    )

    parser = argparse.ArgumentParser(description="Nonproduction market body audit")
    parser.add_argument("--live-public-research-only", action="store_true")
    parser.add_argument("--symbol", default="BTCUSDT")
    args = parser.parse_args(argv)
    if not args.live_public_research_only or os.geteuid() == 0:
        raise MarketBodyObservationRejected("RESEARCH_NOT_EXPLICITLY_OPTED_IN")
    when = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    with credentialless_session() as session:
        out = observe_market_body_research_once(
            symbol=args.symbol,
            market_data_as_of=when.isoformat().replace("+00:00", "Z"),
            session=session,
        )
    print(json.dumps(out, sort_keys=True, separators=(",", ":"), allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
