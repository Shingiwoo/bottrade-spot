"""Deterministic offline S8 market-only UDS concurrency tests.

No external Binance HTTP: synthetic sessions, kernel AF_UNIX sockets, and
bounded concurrency only. The candidate broker MUST fail closed on overload.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import socket
import threading

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py"
PACKET = (json.dumps({
    "method": "GET", "path": "/api/v3/ticker",
    "params": {"symbol": "BTCUSDT"},
}) + "\n").encode()


def load():
    spec = importlib.util.spec_from_file_location("s8_bounded_public_only_broker", SOURCE)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def submit(path: Path, timeout: float = 5.0) -> dict | None:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(timeout)
        client.connect(str(path))
        client.sendall(PACKET)
        chunks = bytearray()
        while b"\n" not in chunks:
            part = client.recv(4096)
            if not part:
                return None
            chunks.extend(part)
        return json.loads(chunks)


class Response:
    status_code = 200
    headers = {"Content-Type": "application/json"}

    def iter_content(self, chunk_size):
        yield b'{"symbol":"BTCUSDT"}'

    def close(self):
        pass


def test_real_unix_parallel_and_private_credentialless_sessions(tmp_path, monkeypatch):
    mod = load()
    barrier = threading.Barrier(4)
    lock = threading.Lock()
    entered = [0]
    sessions = []

    class SyntheticSession:
        trust_env = False
        auth = None
        proxies = {}
        headers = {"Accept": "application/json"}
        cookies = {}
        cert = None

        def __init__(self):
            self.closed = False
            with lock:
                sessions.append(self)

        def get(self, url, **kwargs):
            assert url == "https://data-api.binance.vision/api/v3/ticker"
            assert kwargs["allow_redirects"] is False
            assert kwargs["verify"] is True
            with lock:
                entered[0] += 1
            barrier.wait(timeout=3.0)
            return Response()

        def close(self):
            self.closed = True

    monkeypatch.setattr(mod, "credentialless_session", SyntheticSession)
    path = tmp_path / "bounded-market.sock"
    with mod.PublicMarketServer(str(path), os.geteuid(), max_inflight=4) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                replies = list(pool.map(lambda _: submit(path), range(4)))
            assert len(replies) == 4
            assert all(reply == {"ok": True, "data": {"symbol": "BTCUSDT"}} for reply in replies)
            assert entered[0] == 4  # serial UnixStreamServer cannot pass this barrier
            assert len(sessions) == 4  # no cross-thread requests.Session
            assert all(session.closed for session in sessions)
        finally:
            server.shutdown()
            thread.join(timeout=3)


def test_saturated_server_rejects_without_upstream_or_waiting(tmp_path):
    mod = load()
    entered = threading.Event()
    release = threading.Event()
    calls = [0]

    class SlowSession:
        trust_env = False
        auth = None
        proxies = {}
        headers = {"Accept": "application/json"}
        cookies = {}
        cert = None

        def get(self, *args, **kwargs):
            calls[0] += 1
            entered.set()
            assert release.wait(timeout=3), "test did not release blocked fake call"
            return Response()

    path = tmp_path / "saturated.sock"
    with mod.PublicMarketServer(str(path), os.geteuid(), SlowSession(), max_inflight=1) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(submit, path)
                assert entered.wait(timeout=2)
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as extra:
                    extra.settimeout(1)
                    extra.connect(str(path))
                    try:
                        extra.sendall(PACKET)
                        extra.recv(4096)  # immediately EOF or ConnectionResetError
                    except ConnectionResetError:
                        pass
                assert calls == [1], "overload must not reach public HTTP transport"
                release.set()
                assert first.result(timeout=3) == {"ok": True, "data": {"symbol": "BTCUSDT"}}
        finally:
            release.set()
            server.shutdown()
            thread.join(timeout=3)


@pytest.mark.parametrize("invalid", [0, -1, 17, "16", True])
def test_invalid_or_oversized_concurrency_bound_rejected(tmp_path, invalid):
    mod = load()
    path = tmp_path / "reject.sock"
    with pytest.raises(mod.MarketOnlyRejected):
        mod.PublicMarketServer(str(path), os.geteuid(), max_inflight=invalid)
    assert not path.exists()
