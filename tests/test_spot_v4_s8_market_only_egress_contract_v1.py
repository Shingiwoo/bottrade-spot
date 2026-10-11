"""All tests use fake sessions and synthetic credentials; NO external HTTP calls."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MARKET_DATA_ORIGIN, MarketOnlyRejected, PUBLIC_PATH_PARAMS,
    fetch_public_json, parse_untrusted_packet, public_request_path,
)


class FakeResponse:
    def __init__(self, status=200, headers=None, chunks=None):
        self.status_code = status
        self.headers = headers or {"Content-Type": "application/json"}
        self.chunks = [b'{"symbol":"BTCUSDT","lastPrice":"1"}'] if chunks is None else chunks
        self.closed = False

    def iter_content(self, chunk_size):
        assert chunk_size <= 65536
        yield from self.chunks

    def close(self):
        self.closed = True


class FakeSession:
    trust_env = False
    auth = None
    proxies = {}
    headers = {"Accept": "application/json"}
    cookies = {}
    cert = None

    def __init__(self, response=None):
        self.response = response or FakeResponse()
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


def packet(path="/api/v3/ticker", method="GET", params=None):
    return {"method": method, "path": path, "params": params or {}}


@pytest.mark.parametrize("path", tuple(PUBLIC_PATH_PARAMS))
def test_exact_public_paths_allow_get(path):
    assert public_request_path(packet(path))[0] == path


@pytest.mark.parametrize("path", (
    "/api/v3/order", "/api/v3/order/test", "/api/v3/openOrders",
    "/api/v3/account", "/sapi/v1/margin/order", "/fapi/v1/order",
    "/api/v3/ticker/24hr/../order", "//api/v3/ticker",
    "/api/v3/ticker%2f../order", "https://api.binance.com/api/v3/order",
    "https://data-api.binance.vision/api/v3/klines",
    "/api/v3/ticker?symbol=BTCUSDT", "/api/v3/ticker#fragment",
))
def test_trade_endpoint_or_absolute_url_never_accepted(path):
    with pytest.raises(MarketOnlyRejected):
        public_request_path(packet(path))


@pytest.mark.parametrize("method", ("POST", "DELETE", "PUT", "PATCH", "CONNECT", "HEAD", "get", "GET "))
def test_all_nonexact_get_verbs_denied(method):
    with pytest.raises(MarketOnlyRejected):
        public_request_path(packet(method=method))


@pytest.mark.parametrize("field,value", (
    ("url", "https://api.binance.com"),
    ("host", "localhost"),
    ("headers", {"X-MBX-APIKEY": "FAKE_ONLY"}),
    ("auth", {"secret": "FAKE_ONLY"}),
    ("body", "FAKE_ONLY"),
    ("proxy", "http://localhost"),
    ("allow_redirects", True),
))
def test_extra_authority_fields_fail_closed(field, value):
    bad = packet()
    bad[field] = value
    with pytest.raises(MarketOnlyRejected):
        public_request_path(bad)


@pytest.mark.parametrize("name", (
    "signature", "recvWindow", "apiKey", "api_secret", "token",
    "X-MBX-APIKEY", "timestamp", "redirect", "url",
))
def test_disallowed_parameter_names_fail(name):
    with pytest.raises(MarketOnlyRejected):
        public_request_path(packet(params={name: "FAKE_TEST_ONLY"}))


@pytest.mark.parametrize("params", (
    {"symbol": None}, {"symbol": True}, {"symbol": {}},
    {"symbol": ["BTCUSDT"]}, {"symbol": "https://example.com"},
    {"symbol": ""}, {"symbol": "BTCUSDT\nX-MBX-APIKEY:FAKE"},
    {"symbol": "a" * 4097},
))
def test_invalid_parameter_value_fails(params):
    with pytest.raises(MarketOnlyRejected):
        public_request_path(packet(params=params))


def test_public_market_get_no_credentials_forwarded():
    client = FakeSession()
    response = fetch_public_json(packet("/api/v3/klines", params={"symbol": "BTCUSDT", "interval": "1m", "limit": 2}), session=client)
    assert response["symbol"] == "BTCUSDT"
    assert len(client.calls) == 1
    url, kwargs = client.calls[0]
    assert url == MARKET_DATA_ORIGIN + "/api/v3/klines"
    assert kwargs["allow_redirects"] is False
    assert kwargs["verify"] is True
    assert kwargs["headers"] == {"Accept": "application/json"}
    assert kwargs["params"] == {"symbol": "BTCUSDT", "interval": "1m", "limit": "2"}
    assert client.response.closed is True


@pytest.mark.parametrize("override", (
    {"trust_env": True},
    {"auth": ("FAKE_ONLY", "FAKE_ONLY")},
    {"proxies": {"https": "https://example.invalid"}},
    {"headers": {"X-MBX-APIKEY": "FAKE_ONLY"}},
    {"cookies": {"session": "FAKE_ONLY"}},
    {"cert": "/tmp/fake-client-cert"},
))
def test_transport_cannot_inherit_auth_proxy_cookie_or_certificate(override):
    client = FakeSession()
    for k, v in override.items():
        setattr(client, k, v)
    with pytest.raises(MarketOnlyRejected):
        fetch_public_json(packet(), session=client)
    assert not client.calls


@pytest.mark.parametrize("status", (201, 301, 302, 307, 401, 404, 429, 500))
def test_redirect_and_non200_never_forwarded(status):
    fake = FakeSession(FakeResponse(status=status))
    with pytest.raises(MarketOnlyRejected):
        fetch_public_json(packet(), session=fake)
    assert fake.response.closed is True


def test_oversized_response_rejected_and_closed():
    fake = FakeSession(FakeResponse(chunks=[b"x" * (16 * 1024 * 1024 + 1)]))
    with pytest.raises(MarketOnlyRejected):
        fetch_public_json(packet(), session=fake)
    assert fake.response.closed is True


@pytest.mark.parametrize("raw", (
    b"", b"[]", b'{"method":"POST","path":"/api/v3/order","params":{}}',
    b'{"method":"GET","path":"/api/v3/order","params":{}}',
    b"{" + b"x" * 8193,
))
def test_raw_untrusted_ipc_frames_fail(raw):
    with pytest.raises(MarketOnlyRejected):
        parse_untrusted_packet(raw)


def test_valid_ipc_frame_parses_no_execution():
    obj = packet("/api/v3/ticker", params={"symbol": "BTCUSDT", "windowSize": "1m"})
    assert parse_untrusted_packet(json.dumps(obj).encode()) == obj


def test_malformed_json_response_cannot_escape():
    fake = FakeSession(FakeResponse(chunks=[b"oops!"]))
    with pytest.raises(MarketOnlyRejected):
        fetch_public_json(packet(), session=fake)
    assert fake.response.closed is True
