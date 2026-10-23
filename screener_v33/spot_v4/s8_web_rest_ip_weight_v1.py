"""Strict Web public Binance REST weight calculations.

Separate from the live S8 BS/PAPER UDS allowlist; no signed endpoints, URL
fetching, network API, or Web/root identity delegation occurs in this module.
See current Binance Spot market REST reference.
"""
from __future__ import annotations

import json
import re
from urllib.parse import parse_qsl, urlsplit

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected

HOSTS = frozenset({"api.binance.com", "data-api.binance.vision"})
SYMBOL = re.compile(r"[A-Z0-9]{2,20}")
INTERVALS = frozenset({"1s", "1m", "3m", "5m", "15m", "30m", "1h",
                      "2h", "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M"})


def web_rest_weight(url: str) -> tuple[str, int]:
    """Return (path, conservative official endpoint IP weight), or reject."""
    if not isinstance(url, str) or len(url) > 3000:
        raise MarketOnlyRejected("Web URL missing or oversized")
    p = urlsplit(url)
    if (p.scheme != "https" or p.netloc not in HOSTS or p.username
            or p.password or p.port or p.fragment):
        raise MarketOnlyRejected("Web public Spot host rejected")
    pairs = parse_qsl(p.query, keep_blank_values=True, strict_parsing=True)
    params = dict(pairs)
    if len(params) != len(pairs):
        raise MarketOnlyRejected("duplicate Web REST params")

    if p.path == "/api/v3/exchangeInfo":
        if params:
            raise MarketOnlyRejected("Web exchangeInfo query not admitted")
        return p.path, 20
    if p.path == "/api/v3/klines":
        if set(params) != {"symbol", "interval", "limit"}:
            raise MarketOnlyRejected("unsupported Web KLINES params")
        if not SYMBOL.fullmatch(params["symbol"]) or params["interval"] not in INTERVALS:
            raise MarketOnlyRejected("invalid Web candle symbol or interval")
        if not re.fullmatch(r"[1-9][0-9]{0,3}", params["limit"]) or not 1 <= int(params["limit"]) <= 1000:
            raise MarketOnlyRejected("Web candle limit out of bounds")
        return p.path, 2
    if p.path == "/api/v3/ticker/price":
        if not params:
            return p.path, 4
        if (set(params) in ({"symbol"}, {"symbol", "symbolStatus"})
                and SYMBOL.fullmatch(params["symbol"])
                and params.get("symbolStatus", "TRADING") == "TRADING"):
            return p.path, 2
        if set(params) == {"symbols"}:
            try:
                values = json.loads(params["symbols"])
            except (ValueError, TypeError) as exc:
                raise MarketOnlyRejected("bad Web symbol batch") from exc
            if (isinstance(values, list) and 1 <= len(values) <= 100
                    and all(isinstance(x, str) and SYMBOL.fullmatch(x) for x in values)
                    and len(set(values)) == len(values)):
                return p.path, 4
        raise MarketOnlyRejected("unapproved Web price ticker params")
    raise MarketOnlyRejected("Web public REST route not admitted")
