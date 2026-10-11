"""Offline tests for a credentialless Unix market gateway. NEVER call Binance."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py"


def mod():
    spec = importlib.util.spec_from_file_location("s8_public_only_broker", SOURCE)
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class FakeResponse:
    status_code = 200
    headers = {"Content-Type": "application/json"}
    def iter_content(self, chunk_size): yield b'{"price":"1"}'
    def close(self): pass


class FakeSession:
    trust_env = False
    auth = None
    proxies = {}
    headers = {"Accept": "application/json"}
    cookies = {}
    cert = None

    def __init__(self): self.calls = []
    def get(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return FakeResponse()


def test_market_public_packet_served_only_via_get():
    m = mod()
    session = FakeSession()
    data = m.handle_untrusted_payload(json.dumps({
        "method": "GET", "path": "/api/v3/ticker",
        "params": {"symbol": "BTCUSDT"},
    }).encode(), session)
    assert data == {"ok": True, "data": {"price": "1"}}
    assert len(session.calls) == 1
    assert session.calls[0][0][0] == "https://data-api.binance.vision/api/v3/ticker"


@pytest.mark.parametrize("packet", [
    {"method": "POST", "path": "/api/v3/order", "params": {"signature": "FAKE"}},
    {"method": "DELETE", "path": "/api/v3/order", "params": {}},
    {"method": "GET", "path": "/api/v3/account", "params": {}},
    {"method": "GET", "path": "/api/v3/klines", "params": {"symbol": "BTCUSDT"},
     "headers": {"X-MBX-APIKEY": "FAKE"}},
])
def test_no_order_or_auth_request_reaches_transport(packet):
    m = mod();session = FakeSession()
    out = m.handle_untrusted_payload(json.dumps(packet).encode(), session)
    assert out == {"ok": False, "reason": "MARKET_ONLY_DENIED"}
    assert session.calls == []


def test_malformed_and_oversized_frame_never_forwards():
    m = mod();session=FakeSession()
    for payload in (b"\xff", b"bad", b"{" + b"x"*8193):
        assert m.handle_untrusted_payload(payload, session)["ok"] is False
    assert not session.calls


def test_isolated_requests_session_has_no_auth_env_or_key(monkeypatch):
    m = mod()
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:1")
    monkeypatch.setenv("BINANCE_API_KEY", "FAKE_ONLY")
    s = m.credentialless_session()
    try:
        assert s.trust_env is False
        assert s.auth is None
        assert not s.cookies and not s.proxies
        assert set(s.headers) == {"Accept"}
        assert "X-MBX-APIKEY" not in s.headers
        assert s.cert is None and s.verify is True
    finally: s.close()


def test_root_execution_blocked_before_creating_socket(monkeypatch, tmp_path):
    m = mod()
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    with pytest.raises(m.MarketOnlyRejected):
        m.run(tmp_path/"public.sock", allowed_peer_uid=994)
    assert not (tmp_path/"public.sock").exists()


def test_root_peer_rejected_before_server(monkeypatch, tmp_path):
    m=mod()
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    with pytest.raises(m.MarketOnlyRejected):
        m.run(tmp_path/"public.sock", allowed_peer_uid=0)
    assert not (tmp_path/"public.sock").exists()


def test_symlinked_or_world_readable_socket_directory_fail_closed(monkeypatch, tmp_path):
    m=mod()
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    directory=tmp_path/"public"
    directory.mkdir(mode=0o700)
    directory.chmod(0o707)
    with pytest.raises(m.MarketOnlyRejected):
        m.run(directory/"public.sock",allowed_peer_uid=995)
    assert not (directory/"public.sock").exists()



def test_real_unix_server_get_and_order_denial_with_fake_transport(tmp_path):
    """Real local kernel UDS, no external HTTP or signed Binance calls."""
    import os
    import socket
    import threading
    m = mod()
    fake = FakeSession()
    sock = tmp_path / "public.sock"
    with m.PublicMarketServer(str(sock), os.geteuid(), fake) as server:
        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            def submit(obj):
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                    client.settimeout(2)
                    client.connect(str(sock))
                    client.sendall(json.dumps(obj).encode() + b"\n")
                    raw = client.recv(1024)
                    return json.loads(raw)
            yes = submit({"method": "GET", "path": "/api/v3/ticker",
                          "params": {"symbol": "BTCUSDT"}})
            no = submit({"method": "POST", "path": "/api/v3/order",
                         "params": {"signature": "FAKE_KEY_ONLY"}})
            assert yes == {"ok": True, "data": {"price": "1"}}
            assert no == {"ok": False, "reason": "MARKET_ONLY_DENIED"}
            assert len(fake.calls) == 1
        finally:
            server.shutdown()
            thread.join(timeout=2)


def test_unix_server_rejects_unauthorized_peer_before_handling(tmp_path):
    import os
    import socket
    import threading
    m=mod()
    fake=FakeSession()
    sock=tmp_path/"public.sock"
    with m.PublicMarketServer(str(sock), os.geteuid()+1, fake) as server:
        thread=threading.Thread(target=server.serve_forever,
                                kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(2);client.connect(str(sock))
                try:
                    client.sendall(b'{"method":"GET","path":"/api/v3/ticker","params":{}}\n')
                    assert client.recv(1024)==b""
                except ConnectionResetError:
                    pass  # Kernel rejected the unauthorized peer.
            assert fake.calls == []
        finally:
            server.shutdown()
            thread.join(timeout=2)
