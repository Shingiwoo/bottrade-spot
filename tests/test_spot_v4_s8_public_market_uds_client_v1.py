"""Candidate-only public-market Unix client: offline controls, no exchange calls."""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import threading

import pytest
from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4 import s8_public_market_uds_client_v1 as uds


def serve_once(tmp_path, handler):
    path = tmp_path / "broker.sock"
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(str(path))
    listener.listen(1)
    got = []
    def serve():
        try:
            listener.settimeout(3)
            c, _ = listener.accept()
            with c:
                raw = c.recv(8192)
                got.append(raw)
                handler(c, raw)
        finally:
            listener.close()
    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return path, got, thread


def s8_env(path, *, broker_uid=None):
    return {
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": "/opt/bottrade-spot/releases/exact/app",
        uds.SOCKET_ENV: str(path),
        uds.BROKER_UID_ENV: str(os.geteuid() if broker_uid is None else broker_uid),
    }


def test_public_market_uds_roundtrip_no_direct_get(monkeypatch, tmp_path):
    def handler(c, raw):
        c.sendall(json.dumps({"ok": True, "data": {"symbol": "BTCUSDT"}}).encode() + b"\n")
    path, got, thread = serve_once(tmp_path, handler)
    monkeypatch.setattr(uds, "trusted_socket_path", lambda _: path)
    result = uds.get_public_market_json(
        "/api/v3/ticker/24hr", {"symbol": "BTCUSDT"},
        environment=s8_env(path))
    thread.join(timeout=2)
    assert result == {"symbol": "BTCUSDT"}
    assert json.loads(got[0]) == {
        "method": "GET", "path": "/api/v3/ticker/24hr",
        "params": {"symbol": "BTCUSDT"}}


@pytest.mark.parametrize("endpoint", ["/api/v3/order", "/api/v3/account", "/fapi/v1/order"])
def test_order_endpoints_denied_without_ipc(monkeypatch, endpoint):
    monkeypatch.setattr(uds, "trusted_socket_path",
                        lambda _: (_ for _ in ()).throw(AssertionError("must not connect")))
    with pytest.raises(uds.MarketOnlyRejected):
        uds.get_public_market_json(endpoint, {},
                                   environment=s8_env("/run/bottrade-spot-public-market/public.sock"))


def test_mismatched_peer_uid_rejected_before_payload(monkeypatch, tmp_path):
    def handler(c, raw): pass
    path, got, thread = serve_once(tmp_path, handler)
    monkeypatch.setattr(uds, "trusted_socket_path", lambda _: path)
    with pytest.raises(uds.MarketOnlyRejected, match="broker UID mismatch"):
        uds.get_public_market_json("/api/v3/ticker", {"symbol": "BTCUSDT"},
                                   environment=s8_env(path, broker_uid=99999))
    thread.join(timeout=2)
    assert got == [b""]


@pytest.mark.parametrize("vars", [
    {},
    {"SPOT_V4_S8_TRUSTED_CODE_ROOT": "NO"},
    {"SPOT_V4_S8_TRUSTED_CODE_ROOT": "NO", uds.BROKER_UID_ENV: "0"},
    {"SPOT_V4_S8_TRUSTED_CODE_ROOT": "NO", uds.BROKER_UID_ENV: "foo"},
])
def test_missing_optin_or_socket_or_broker_fails_closed(vars):
    with pytest.raises(uds.MarketOnlyRejected):
        uds.get_public_market_json("/api/v3/ticker", {}, environment=vars)


@pytest.mark.parametrize("reply", [
    b'{"ok":false,"reason":"MARKET_ONLY_DENIED"}\n',
    b'{"ok":true,"data":[],"other":"X"}\n',
    b"not-json\n",
    b'{"ok":true,"data":{}}',
    b'{"ok":true,"data":[]}\n{"ok":true,"data":[]}\n',
])
def test_broker_invalid_response_denied(monkeypatch, tmp_path, reply):
    def handler(c, raw): c.sendall(reply)
    path, _, thread = serve_once(tmp_path, handler)
    monkeypatch.setattr(uds, "trusted_socket_path", lambda _: path)
    with pytest.raises(uds.MarketOnlyRejected):
        uds.get_public_market_json("/api/v3/ticker", {}, environment=s8_env(path))
    thread.join(timeout=2)


def test_binance_client_candidate_fail_closed_without_direct_http(monkeypatch):
    client = BinancePublicClient.__new__(BinancePublicClient)
    client.base_url = "https://api.binance.com"
    client._wait_for_request_slot = lambda: None
    client._session_for_thread = lambda: (_ for _ in ()).throw(
        AssertionError("must not dispatch network GET"))
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/opt/fake")
    monkeypatch.delenv(uds.SOCKET_ENV, raising=False)
    monkeypatch.delenv(uds.BROKER_UID_ENV, raising=False)
    with pytest.raises(uds.MarketOnlyRejected):
        client._get_json("/api/v3/klines", {"symbol": "BTCUSDT"})


def test_legacy_code_path_unchanged_without_optin(monkeypatch):
    client = BinancePublicClient.__new__(BinancePublicClient)
    client.base_url = "https://public.example.invalid"
    client._wait_for_request_slot = lambda: None
    class Response:
        status_code=200
        def raise_for_status(self): pass
        def json(self): return {"legacy": True}
    calls=[]
    client._session_for_thread=lambda: type("Fake", (), {"get":lambda self,*a,**k: (calls.append((a,k)) or Response())})()
    monkeypatch.delenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", raising=False)
    assert client._get_json("/api/v3/ticker", {}) == {"legacy": True}
    assert calls[0][0][0] == "https://public.example.invalid/api/v3/ticker"


def test_candidate_constructor_has_no_direct_http_session(monkeypatch):
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/opt/release/app")
    client = BinancePublicClient()
    assert client.session is None
    with pytest.raises(RuntimeError, match="S8_DIRECT_HTTP_SESSION_FORBIDDEN"):
        client._session_for_thread()

@pytest.mark.parametrize("params,expected", [
    ({}, {"showPermissionSets": "false"}),
    ({"symbol": "BTCUSDT"}, {"symbol": "BTCUSDT", "showPermissionSets": "false"}),
    ({"showPermissionSets": "true"}, {"showPermissionSets": "true"}),
])
def test_s8_exchange_info_uds_opt_out_from_oversized_permission_sets(
        monkeypatch, tmp_path, params, expected):
    """All-symbol market fields remain, while unused huge permissionSets default is omitted."""
    def handler(c, raw):
        c.sendall(json.dumps({
            "ok": True,
            "data": {"symbols": [{
                "symbol": "BTCUSDT", "status": "TRADING",
                "baseAsset": "BTC", "quoteAsset": "USDT",
                "isSpotTradingAllowed": True,
                "orderTypes": ["MARKET", "LIMIT"], "filters": [],
            }]},
        }).encode() + b"\n")
    path, got, thread = serve_once(tmp_path, handler)
    monkeypatch.setattr(uds, "trusted_socket_path", lambda _: path)
    received = uds.get_public_market_json(
        "/api/v3/exchangeInfo", params, environment=s8_env(path))
    thread.join(timeout=2)
    assert received["symbols"][0]["symbol"] == "BTCUSDT"
    assert json.loads(got[0]) == {
        "method": "GET", "path": "/api/v3/exchangeInfo",
        "params": expected,
    }


def test_s8_exchange_info_public_client_retains_canonical_tradability(monkeypatch, tmp_path):
    """Regression: pre-existing BinancePublicClient consumes complete S8 market eligibility fields."""
    def handler(c, raw):
        c.sendall(json.dumps({
            "ok": True, "data": {"symbols": [{
                "symbol": "BTCUSDT", "status": "TRADING",
                "quoteAsset": "USDT", "baseAsset": "BTC",
                "isSpotTradingAllowed": True,
                "orderTypes": ["LIMIT", "MARKET"],
                "filters": [],
                "permissionSets": [],
            }]},
        }).encode() + b"\n")
    path, got, thread = serve_once(tmp_path, handler)
    monkeypatch.setattr(uds, "trusted_socket_path", lambda _: path)
    for key, value in s8_env(path).items():
        monkeypatch.setenv(key, value)
    client = BinancePublicClient()
    assert client.session is None
    info = client.get_spot_exchange_info()
    thread.join(timeout=2)
    assert client._spot_symbol_is_active(info["BTCUSDT"], "USDT")
    assert json.loads(got[0])["params"] == {"showPermissionSets": "false"}
