#!/usr/bin/env python3
"""Single-purpose no-credentials CoinGecko Global egress for S8 UID979.

This service is a transport, never a USDT.D history/decision producer.
It serves precisely one fixed request over a local Unix socket and returns
strictly bounded numeric source data. Original Unified Market Context remains
sole owner of causal history writes.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import re
import socket
import socketserver
import struct
import threading
import time
import urllib.error
import urllib.request

MODEL = "SPOT_V4_S8_USDTD_COINGECKO_UDS_TRANSPORT_V1"
SOCKET = "/run/bottrade-spot-usdtd/market.sock"
URL = "https://api.coingecko.com/api/v3/global"
COMMAND = b"USD_TETHER_DOMINANCE_V1\n"
ALLOWED_UID = 979
TTL_SEC = 240
MAX_SOURCE_AGE_SEC = 600
HTTP_TIMEOUT_SEC = 8


def extract_numeric_data(source: dict, now: float | None = None) -> dict:
    if not isinstance(source, dict) or not isinstance(source.get("data"), dict):
        raise ValueError("SOURCE_SCHEMA_INVALID")
    data = source["data"]
    if not isinstance(data.get("total_market_cap"), dict) or not isinstance(data.get("market_cap_percentage"), dict):
        raise ValueError("SOURCE_SCHEMA_INVALID")
    total = data["total_market_cap"].get("usd")
    pct = data["market_cap_percentage"].get("usdt")
    epoch = data.get("updated_at")
    import math
    if type(total) not in (int, float) or type(pct) not in (int, float) or type(epoch) not in (int, float):
        raise ValueError("SOURCE_NUMERIC_FIELDS_INVALID")
    total, pct, epoch = float(total), float(pct), int(epoch)
    now = time.time() if now is None else now
    if not math.isfinite(total) or total <= 0 or not math.isfinite(pct) or not 0 < pct < 100:
        raise ValueError("SOURCE_VALUE_RANGE_INVALID")
    if not (0 <= now - epoch <= MAX_SOURCE_AGE_SEC):
        raise ValueError("SOURCE_TIMESTAMP_STALE_OR_FUTURE")
    return {
        "data": {
            "total_market_cap": {"usd": total},
            "market_cap_percentage": {"usdt": pct},
            "updated_at": epoch,
        },
    }


class NeverRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch_coingecko_global() -> dict:
    # No proxy, cookies, auth, API key, redirects, URL parameters, or generic relay.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NeverRedirect())
    req = urllib.request.Request(URL, headers={
        "User-Agent": "bottrade-spot-s8-usdtd/1",
        "Accept": "application/json",
    }, method="GET")
    with opener.open(req, timeout=HTTP_TIMEOUT_SEC) as response:
        if response.status != 200:
            raise ValueError("UPSTREAM_NON_200")
        size = response.headers.get("Content-Length")
        if size and int(size) > 262144:
            raise ValueError("UPSTREAM_RESPONSE_TOO_LARGE")
        raw = response.read(262145)
        if len(raw) > 262144:
            raise ValueError("UPSTREAM_RESPONSE_TOO_LARGE")
    return extract_numeric_data(json.loads(raw))


class Cache:
    def __init__(self, fetcher=fetch_coingecko_global):
        self.fetcher = fetcher
        self.lock = threading.Lock()
        self.last: dict | None = None
        self.fetched_monotonic = 0.0
        self.cooldown_until = 0.0

    def get(self) -> dict:
        with self.lock:
            mono = time.monotonic()
            if self.last and mono - self.fetched_monotonic <= TTL_SEC:
                return {"ok": True, "data": self.last, "source": "COINGECKO_GLOBAL",
                        "cache_hit": True}
            if mono < self.cooldown_until:
                return {"ok": False, "error": "UPSTREAM_BACKOFF"}
            try:
                result = self.fetcher()
            except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
                self.cooldown_until = mono + 60
                return {"ok": False, "error": "UPSTREAM_UNAVAILABLE"}
            self.last = result
            self.fetched_monotonic = time.monotonic()
            return {"ok": True, "data": result, "source": "COINGECKO_GLOBAL",
                    "cache_hit": False}


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            creds = self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            _pid, uid, _gid = struct.unpack("3i", creds)
            if uid != ALLOWED_UID:
                return
            self.request.settimeout(10)
            cmd = self.rfile.readline(64)
            if cmd != COMMAND:
                payload = {"ok": False, "error": "INVALID_FIXED_COMMAND"}
            else:
                payload = self.server.cache.get()
            data = (json.dumps(payload, separators=(",", ":")) + "\n").encode()
            if len(data) <= 4096:
                self.wfile.write(data)
        except (OSError, ValueError):
            return


class Server(socketserver.UnixStreamServer):
    allow_reuse_address = False
    def __init__(self, path: str, cache: Cache):
        self.cache = cache
        super().__init__(path, Handler)


def main():
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--socket", default=SOCKET)
    args = parser.parse_args()
    if args.socket != SOCKET:
        raise SystemExit("NONCANONICAL_SOCKET_DENIED")
    if os.geteuid() == 0 or os.geteuid() == ALLOWED_UID:
        raise SystemExit("BROKER_UID_SEPARATION_REQUIRED")
    os.makedirs(os.path.dirname(SOCKET), exist_ok=True)
    if os.path.lexists(SOCKET):
        os.unlink(SOCKET)
    with Server(SOCKET, Cache()) as server:
        os.chmod(SOCKET, 0o660)
        print(MODEL + " STARTED", flush=True)
        try:
            server.serve_forever(poll_interval=0.2)
        finally:
            server.server_close()
            if os.path.lexists(SOCKET):
                os.unlink(SOCKET)


if __name__ == "__main__":
    main()
