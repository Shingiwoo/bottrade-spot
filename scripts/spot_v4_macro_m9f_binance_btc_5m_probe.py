#!/usr/bin/env python3
"""Opt-in live Binance public BTC 5-minute read-only M9F probe.

No files or services are modified. Network is OFF unless --live is supplied.
This is a BTC source research canary, NOT an M3 checkpoint publisher.
"""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from screener_v33.spot_v4.macro_m9f_binance_btc_5m_v1 import (
    build_m9f_btc_binance_5m_evidence,
)

ENDPOINTS = {
    "spot_5m": (
        "https://api.binance.com/api/v3/klines",
        {"symbol":"BTCUSDT","interval":"5m","limit":14},
    ),
    "futures_oi_5m": (
        "https://fapi.binance.com/futures/data/openInterestHist",
        {"symbol":"BTCUSDT","period":"5m","limit":2},
    ),
    "futures_funding": (
        "https://fapi.binance.com/fapi/v1/premiumIndex",
        {"symbol":"BTCUSDT"},
    ),
    "futures_taker_5m": (
        "https://fapi.binance.com/futures/data/takerlongshortRatio",
        {"symbol":"BTCUSDT","period":"5m","limit":2},
    ),
    "futures_kline_5m": (
        "https://fapi.binance.com/fapi/v1/klines",
        {"symbol":"BTCUSDT","interval":"5m","limit":3},
    ),
    "futures_oi_live": (
        "https://fapi.binance.com/fapi/v1/openInterest",
        {"symbol":"BTCUSDT"},
    ),
}


def fetch_public(request_url: str, params: dict[str, str | int]) -> tuple[object,datetime]:
    req=Request(request_url+"?"+urlencode(params),headers={
        "Accept":"application/json",
        "User-Agent":"bottrade-spot-macro-m9f-research-canary/1.0",
    })
    try:
        with urlopen(req,timeout=7) as resp:
            if resp.geturl().split("?")[0] != request_url:
                raise ValueError("BINANCE_ENDPOINT_REDIRECT_INVALID")
            payload=resp.read(400_000)
            stamp=datetime.now(UTC)
            if len(payload) >= 400_000:
                raise ValueError("BINANCE_RESPONSE_TOO_LARGE")
            return json.loads(payload), stamp
    except (HTTPError,URLError,TimeoutError,OSError) as exc:
        raise RuntimeError(type(exc).__name__+":BINANCE_SOURCE_UNAVAILABLE") from exc


def main() -> int:
    p=argparse.ArgumentParser(description="Public BTC 5-minute M9F source audit")
    p.add_argument("--live",action="store_true",help="Allow six read-only public Binance GET requests")
    args=p.parse_args()
    if not args.live:
        print(json.dumps({
            "status":"NETWORK_DISABLED",
            "network_call_count":0,"m3_published":False,
            "decision_authority":"NONE",
            "help":"Specify --live for one bounded public-data audit; no trades or file writes",
        }))
        return 0

    values={}
    when={}
    problems=[]
    for name,(url,params) in ENDPOINTS.items():
        try:
            values[name],when[name]=fetch_public(url,params)
        except (RuntimeError,ValueError,TypeError,json.JSONDecodeError) as exc:
            problems.append(name+":"+str(exc)[:150])
    required={"spot_5m","futures_funding"}
    if (required - set(values)) or not ({"futures_oi_5m","futures_oi_live"} & set(values)) or not ({"futures_taker_5m","futures_kline_5m"} & set(values)):
        print(json.dumps({
            "status":"WAIT_SOURCE","reasons":sorted(problems),
            "network_call_count":len(ENDPOINTS),
            "m3_published":False,"decision_authority":"NONE",
        },sort_keys=True))
        return 0

    evidence=build_m9f_btc_binance_5m_evidence(
        as_of=datetime.now(UTC),
        spot_klines=values["spot_5m"],
        futures_oi_rows=values.get("futures_oi_5m"),
        premium_index=values["futures_funding"],
        futures_taker_rows=values.get("futures_taker_5m"),
        futures_klines=values.get("futures_kline_5m"),
        futures_oi_live=values.get("futures_oi_live"),
        retrieved_at_by_source=when,
    )
    if problems:
        evidence["reasons"].extend("FETCH_WARNING:"+p for p in problems)
    # No API credentials, raw market prices, historical PII or file mutations.
    print(json.dumps({
        "schema":evidence["schema"],"status":evidence["status"],
        "reasons":evidence["reasons"],"source_count":evidence["source_count"],
        "source_manifest":evidence["source_manifest"],
        "network_call_count":len(ENDPOINTS),
        "m3_published":False,"decision_authority":"NONE",
    },sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())