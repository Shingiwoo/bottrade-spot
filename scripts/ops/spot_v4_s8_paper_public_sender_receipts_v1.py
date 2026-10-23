#!/usr/bin/env python3
"""Observed PAPER S8 actual Binance public REST responses; not quota admission.

This launcher retains the *frozen production* market-only broker and UDS
security unmodified. It decorates only that broker's original credentialless
requests.Session instance at the final HTTP GET call, logging bounded metadata.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from typing import Any

from scripts.ops import spot_v4_s8_public_market_unix_broker_v1 as frozen
from scripts.ops.spot_v4_s8_g1b_governed_session_v1 import guarded_public_session

MODEL = "SPOT_V4_G1B_S8_PAPER_ACTUAL_SENDER_RESPONSE_V1"
BROKER_FROZEN_SHA = "74f741e7a19f2c6c9029e78431593be9c97f4234550d968ac3f4ded5cfbd8230"
CONTRACT_FROZEN_SHA = "e22f57a1d757f62b68f6b70c9c958e17ca16f1e68432971fa132693ef2a43724"
ALLOWED = {
    "/api/v3/klines": "KLINES",
    "/api/v3/ticker/24hr": "TICKER_24H",
    "/api/v3/ticker": "TICKER",
    "/api/v3/exchangeInfo": "EXCHANGE_INFO",
    "/api/v3/aggTrades": "AGG_TRADES",
}
NUM = re.compile(r"^[0-9]{1,9}$")
WEIGHT = re.compile(r"^x-mbx-used-weight-([1-9][0-9]{0,2}[smhd])$", re.I)


def _num(value: Any) -> int | None:
    s = str(value or "").strip()
    return int(s) if NUM.fullmatch(s) else None


def compact_event(url: str, status: Any, headers: Any) -> dict | None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != "data-api.binance.vision" or parsed.port:
        return None
    kind = ALLOWED.get(parsed.path)
    if kind is None:
        return None
    used: dict[str, int] = {}
    if callable(getattr(headers, "items", None)):
        for key, value in headers.items():
            match = WEIGHT.fullmatch(str(key))
            if match and len(used) < 8:
                n = _num(value)
                if n is not None:
                    used[match.group(1).lower()] = n
    code = status if type(status) is int and 100 <= status <= 599 else None
    retry = None
    if code in (403, 418, 429) and callable(getattr(headers, "get", None)):
        retry = _num(headers.get("Retry-After"))
    return {
        "model": MODEL,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "owner": "S8_PAPER_MARKET_BROKER",
        "endpoint_class": kind,
        "http_status": code,
        "used_weight_intervals": used,
        "retry_after_seconds": retry,
        "shared_ip_quota_governor": False,
        "execution_effect": "NONE",
        "decision_authority": "NONE",
    }


def observe(url: str, response: Any) -> None:
    if os.environ.get("SPOT_V4_G1B_PAPER_SENDER_TELEMETRY", "1") != "1":
        return
    try:
        event = compact_event(url, response.status_code, response.headers)
        if event is None:
            return
        line = MODEL + " " + json.dumps(event, sort_keys=True, separators=(",", ":"))
        if len(line) <= 1024:
            print(line, file=sys.stderr, flush=True)
    except Exception:
        # No monitor is authorized to affect actual public Spot data delivery.
        pass


def instrument_session(session: Any) -> Any:
    # Keep the frozen PAPER broker intact; enforce at its final HTTP GET.
    session = guarded_public_session(session, fixed_owner_uid=978)
    get = session.get

    def observed_get(url: str, *args: Any, **kwargs: Any) -> Any:
        # Underlying original request invoked *exactly once* and unmodified.
        response = get(url, *args, **kwargs)
        observe(url, response)
        return response

    session.get = observed_get
    return session


def verify_frozen_sources() -> None:
    broker_path = Path(frozen.__file__).resolve()
    contract = sys.modules.get("screener_v33.spot_v4.s8_market_only_egress_contract_v1")
    if contract is None or not getattr(contract, "__file__", None):
        raise RuntimeError("PAPER_FROZEN_CONTRACT_UNAVAILABLE")
    contract_path = Path(contract.__file__).resolve()
    if hashlib.sha256(broker_path.read_bytes()).hexdigest() != BROKER_FROZEN_SHA:
        raise RuntimeError("PAPER_FROZEN_BROKER_SHA_MISMATCH")
    if hashlib.sha256(contract_path.read_bytes()).hexdigest() != CONTRACT_FROZEN_SHA:
        raise RuntimeError("PAPER_FROZEN_EGRESS_SHA_MISMATCH")


def main() -> int:
    verify_frozen_sources()
    # Keep the existing production fixed SO_PEERCRED, credentialless setup
    # and original CLI; decorate only creation of its requests.Session.
    original_factory = frozen.credentialless_session
    def observed_factory():
        return instrument_session(original_factory())
    frozen.credentialless_session = observed_factory
    return frozen.main()


if __name__ == "__main__":
    raise SystemExit(main())
