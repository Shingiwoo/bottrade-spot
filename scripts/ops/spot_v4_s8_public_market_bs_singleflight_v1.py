#!/usr/bin/env python3
"""Bounded, unauthenticated BS public-market UDS compatibility broker.

The existing deployed S8 BS broker uses a GET-only, SO_PEERCRED-checked socket.
This replacement removes concurrent duplicate exchangeInfo fetches rather
than increasing Binance traffic. It is separate from future shared-IP broker
work; it does not grant BE, account, Telegram or exchange-order authority.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import socket
import socketserver
import stat
import struct
import threading
import time
from typing import Any, Callable

import requests

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MAX_PACKET_BYTES, MAX_RESPONSE_BYTES, MarketOnlyRejected,
    fetch_public_json, parse_untrusted_packet, public_request_path,
)

from screener_v33.spot_v4.s8_public_market_sender_receipts_v1 import observe_sender_response
from scripts.ops.spot_v4_s8_g1b_governed_session_v1 import guarded_public_session
from scripts.ops.spot_v4_s8_g1b_real_quota_evidence_v1 import emit_passive_evidence

MAX_ACTIVE = 16
CACHE_TTL_SECONDS = 45.0
KLINE_CACHE_TTL_SECONDS = 3600.0
KLINE_CACHE_MAX_ENTRIES = 2048
KLINE_INTERVAL_MS = {
    "15m": 15 * 60_000,
    "1h": 60 * 60_000,
    "4h": 4 * 60 * 60_000,
    "1d": 24 * 60 * 60_000,
}
# The candle bucket is the freshness authority. Keep 15m short-lived, while
# long-TF closed-candle tails may survive the 12-minute Pure refresh horizon.
KLINE_CACHE_TTL_BY_INTERVAL_SECONDS = {
    "15m": 600.0,
    "1h": 3600.0,
    "4h": 3600.0,
    "1d": 3600.0,
}
# Raw requests include two extra rows so the canonical client can discard the
# still-open candle. Preserve full Pure depth for long TFs; keep 15m bounded to
# the downstream Fresh requirement because a new 15m bucket arrives quickly.
KLINE_CACHE_STORE_LIMIT = {
    "15m": 122,
    "1h": 262,
    "4h": 262,
    "1d": 262,
}


def public_session() -> requests.Session:
    s = requests.Session()
    s.trust_env = False
    s.auth = None
    s.headers.clear()
    s.headers.update({"Accept": "application/json"})
    s.cookies.clear()
    s.proxies.clear()
    s.cert = None
    s.verify = True
    # Fixed BS peer UID979 from source, never from request packet.
    return guarded_public_session(s, fixed_owner_uid=979)


class ExchangeInfoSingleflight:
    """One authorized upstream GET per identical full exchangeInfo request."""

    def __init__(
        self,
        ttl: float = CACHE_TTL_SECONDS,
        *,
        kline_ttl: float = KLINE_CACHE_TTL_SECONDS,
    ):
        if not 0 < ttl <= 60:
            raise ValueError("unsafe cache lifetime")
        if not 0 < kline_ttl <= 3600:
            raise ValueError("unsafe kline cache lifetime")
        self.ttl = ttl
        self.kline_ttl = kline_ttl
        self._lock = threading.Lock()
        self._cached: dict[str, tuple[float, Any]] = {}
        self._pending: dict[str, threading.Event] = {}
        self._kline_cached: dict[
            tuple[str, str, int], tuple[float, int, list[Any]]
        ] = {}
        self._kline_pending: dict[tuple[str, str, int], threading.Event] = {}

    def fetch(self, key: str, provider: Callable[[], Any]) -> Any:
        while True:
            with self._lock:
                entry = self._cached.get(key)
                now = time.monotonic()
                if entry is not None and now < entry[0]:
                    return entry[1]
                event = self._pending.get(key)
                if event is None:
                    event = threading.Event()
                    self._pending[key] = event
                    leader = True
                else:
                    leader = False
            if leader:
                try:
                    result = provider()
                    with self._lock:
                        self._cached[key] = (time.monotonic() + self.ttl, result)
                    return result
                finally:
                    with self._lock:
                        self._pending.pop(key, None)
                        event.set()
            if not event.wait(11):
                raise MarketOnlyRejected("exchangeInfo upstream in progress too long")

    @staticmethod
    def _kline_request_key(
        params: dict[str, str],
    ) -> tuple[tuple[str, str, int], int, int] | None:
        if set(params) != {"symbol", "interval", "limit", "endTime"}:
            return None
        interval = str(params.get("interval") or "")
        interval_ms = KLINE_INTERVAL_MS.get(interval)
        store_limit = KLINE_CACHE_STORE_LIMIT.get(interval)
        if interval_ms is None or store_limit is None:
            return None
        try:
            requested_limit = int(params["limit"])
            end_time_ms = int(params["endTime"])
        except (TypeError, ValueError):
            return None
        if not 1 <= requested_limit <= 1000 or end_time_ms <= 0:
            return None
        symbol = str(params.get("symbol") or "")
        if not symbol:
            return None
        candle_bucket = end_time_ms // interval_ms
        return (symbol, interval, candle_bucket), requested_limit, store_limit

    def _drop_superseded_kline_bucket_locked(
        self,
        key: tuple[str, str, int],
    ) -> None:
        symbol, interval, bucket = key
        stale_keys = [
            cached_key
            for cached_key in self._kline_cached
            if cached_key[0] == symbol
            and cached_key[1] == interval
            and cached_key[2] != bucket
        ]
        for cached_key in stale_keys:
            self._kline_cached.pop(cached_key, None)

    def _prune_kline_cache_locked(self, now: float) -> None:
        if len(self._kline_cached) < KLINE_CACHE_MAX_ENTRIES:
            return
        expired = [
            key for key, (expires, _limit, _data) in self._kline_cached.items()
            if now >= expires
        ]
        for key in expired:
            self._kline_cached.pop(key, None)
        if len(self._kline_cached) < KLINE_CACHE_MAX_ENTRIES:
            return
        oldest = min(
            self._kline_cached,
            key=lambda key: self._kline_cached[key][0],
        )
        self._kline_cached.pop(oldest, None)

    def fetch_klines(
        self,
        params: dict[str, str],
        provider: Callable[[], Any],
    ) -> Any:
        parsed = self._kline_request_key(params)
        if parsed is None:
            return provider()
        key, requested_limit, store_limit = parsed
        while True:
            with self._lock:
                now = time.monotonic()
                entry = self._kline_cached.get(key)
                if entry is not None:
                    expires, cached_limit, cached_data = entry
                    if now < expires and requested_limit <= cached_limit:
                        return cached_data[-requested_limit:]
                    if now >= expires:
                        self._kline_cached.pop(key, None)
                event = self._kline_pending.get(key)
                if event is None:
                    event = threading.Event()
                    self._kline_pending[key] = event
                    leader = True
                else:
                    leader = False
            if leader:
                try:
                    result = provider()
                    if isinstance(result, list):
                        cached_limit = min(
                            requested_limit,
                            store_limit,
                            len(result),
                        )
                        if cached_limit > 0:
                            cached_data = list(result[-cached_limit:])
                            with self._lock:
                                now = time.monotonic()
                                self._drop_superseded_kline_bucket_locked(key)
                                self._prune_kline_cache_locked(now)
                                interval_ttl = KLINE_CACHE_TTL_BY_INTERVAL_SECONDS[
                                    key[1]
                                ]
                                effective_ttl = min(self.kline_ttl, interval_ttl)
                                self._kline_cached[key] = (
                                    now + effective_ttl,
                                    cached_limit,
                                    cached_data,
                                )
                    return result
                finally:
                    with self._lock:
                        self._kline_pending.pop(key, None)
                        event.set()
            if not event.wait(11):
                raise MarketOnlyRejected("kline upstream in progress too long")


def handle_packet(payload: bytes, fetcher: ExchangeInfoSingleflight,
                  session_factory: Callable[[], Any] = public_session) -> dict[str, Any]:
    try:
        request = parse_untrusted_packet(payload)
        path, params = public_request_path(request)
        def upstream() -> Any:
            session = session_factory()
            try:
                # Retain the ORIGINAL data and market-only HTTP outcome.
                # For exchangeInfo only, bind the actual response header to
                # its own decoded rateLimits body. No extra Binance fetch.
                same_response = {}
                def received(status, headers):
                    observe_sender_response(path, status, headers)
                    if path == "/api/v3/exchangeInfo":
                        same_response["status"] = status
                        same_response["headers"] = headers
                result = fetch_public_json(
                    request, session=session, on_response=received,
                )
                if path == "/api/v3/exchangeInfo":
                    complete = getattr(session, "_g1b_complete_exchangeinfo", None)
                    if complete is not None:
                        complete(result)
                if path == "/api/v3/exchangeInfo" and same_response:
                    emit_passive_evidence(
                        result, same_response["headers"], same_response["status"],
                    )
                return result
            finally:
                if hasattr(session, "close"):
                    session.close()
        if path == "/api/v3/exchangeInfo":
            # The same explicit request and parameters share one public snapshot.
            key = json.dumps([path, params], sort_keys=True, separators=(",", ":"))
            return {"ok": True, "data": fetcher.fetch(key, upstream)}
        if path == "/api/v3/klines":
            return {"ok": True, "data": fetcher.fetch_klines(params, upstream)}
        return {"ok": True, "data": upstream()}
    except MarketOnlyRejected:
        return {"ok": False, "reason": "MARKET_ONLY_DENIED"}
    except (requests.RequestException, OSError, ValueError, TypeError):
        return {"ok": False, "reason": "PUBLIC_DATA_UNAVAILABLE"}


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        server: PublicMarketServer = self.server
        try:
            peer = self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            _pid, uid, _gid = struct.unpack("3i", peer)
            if uid != server.allowed_peer_uid:
                return
            self.request.settimeout(12)
            payload = self.rfile.readline(MAX_PACKET_BYTES + 1)
            if len(payload) > MAX_PACKET_BYTES or not payload.endswith(b"\n"):
                answer = {"ok": False, "reason": "MARKET_ONLY_DENIED"}
            else:
                answer = handle_packet(payload[:-1], server.exchange_info)
            data = json.dumps(answer, separators=(",", ":"), ensure_ascii=True).encode() + b"\n"
            if len(data) <= MAX_RESPONSE_BYTES + 2048:
                self.wfile.write(data)
        except (OSError, TimeoutError):
            return


class PublicMarketServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    allow_reuse_address = False
    daemon_threads = True
    block_on_close = True
    request_queue_size = 32

    def __init__(self, path: str, uid: int):
        if type(uid) is not int or uid <= 0:
            raise MarketOnlyRejected("nonroot peer required")
        self.allowed_peer_uid = uid
        self.exchange_info = ExchangeInfoSingleflight()
        self._slots = threading.BoundedSemaphore(MAX_ACTIVE)
        super().__init__(path, Handler)

    def process_request(self, request: Any, addr: Any) -> None:
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, addr)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request: Any, addr: Any) -> None:
        try:
            super().process_request_thread(request, addr)
        finally:
            self._slots.release()


def run(path: Path, allowed_peer_uid: int) -> None:
    if os.geteuid() == 0 or allowed_peer_uid <= 0:
        raise MarketOnlyRejected("root execution or root peer denied")
    if not path.is_absolute() or ".." in path.parts:
        raise MarketOnlyRejected("invalid socket location")
    if not path.is_relative_to(Path("/run/bottrade-spot-public-market/bs")):
        raise MarketOnlyRejected("unexpected socket directory")
    parent = path.parent
    st = parent.lstat()
    if (not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid()
            or st.st_mode & 0o007 or path.exists() or path.is_symlink()):
        raise MarketOnlyRejected("unsafe socket boundary")
    with PublicMarketServer(str(path), allowed_peer_uid) as server:
        try:
            os.chmod(path, 0o660)
            server.serve_forever(poll_interval=0.2)
        finally:
            path.unlink(missing_ok=True)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--socket", required=True)
    p.add_argument("--allowed-peer-uid", required=True, type=int)
    args = p.parse_args()
    try:
        run(Path(args.socket), args.allowed_peer_uid)
    except (MarketOnlyRejected, OSError):
        print("PUBLIC_MARKET_BROKER_BLOCKED")
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
