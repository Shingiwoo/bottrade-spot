"""No-network restricted external-data transport tests."""
import json
import time
import pytest
from unittest.mock import patch

from scripts.ops.spot_v4_s8_usdtd_coingecko_transport_v1 import (
    extract_numeric_data, Cache, COMMAND, MODEL, URL, ALLOWED_UID,
)
from screener_v33.spot_v4 import usdt_d_provider_v1 as provider


def raw_data(*, total=1000000, pct=6.5, age=30):
    return {"data": {
        "total_market_cap": {"usd": total},
        "market_cap_percentage": {"usdt": pct},
        "updated_at": int(time.time()) - age,
    }}


def test_source_extract_strips_unknown_keeps_numbers():
    x = raw_data()
    x["api_key"] = "PRIVATE_SECRET"
    x["data"]["market_cap_percentage"]["btc"] = 80
    actual = extract_numeric_data(x)
    assert actual["data"]["market_cap_percentage"] == {"usdt": 6.5}
    assert actual["data"]["total_market_cap"] == {"usd": 1000000.0}
    assert "PRIVATE_SECRET" not in json.dumps(actual)


@pytest.mark.parametrize("value", [-2, 0, 105, float("nan"), True, "6.5"])
def test_invalid_percent_rejected(value):
    with pytest.raises(ValueError):
        extract_numeric_data(raw_data(pct=value))


@pytest.mark.parametrize("age", [-15, 601, 36000])
def test_stale_or_future_source_denied(age):
    with pytest.raises(ValueError):
        extract_numeric_data(raw_data(age=age))


def test_cache_only_one_upstream_call_for_repeat_requests():
    calls = []
    def fetch():
        calls.append(1)
        return extract_numeric_data(raw_data())
    c = Cache(fetch)
    first, second = c.get(), c.get()
    assert first["ok"] and not first["cache_hit"]
    assert second["ok"] and second["cache_hit"]
    assert len(calls) == 1


def test_failed_upstream_no_stale_replay_and_cooldown():
    calls = []
    def fail():
        calls.append(1)
        raise ValueError("invalid upstream")
    c = Cache(fail)
    assert c.get() == {"ok": False, "error": "UPSTREAM_UNAVAILABLE"}
    assert c.get() == {"ok": False, "error": "UPSTREAM_BACKOFF"}
    assert calls == [1]


def test_s8_no_broker_no_direct_http(monkeypatch):
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/opt/release/test")
    monkeypatch.delenv("SPOT_V4_S8_USDTD_UNIX_SOCKET", raising=False)
    with patch.object(provider.urllib.request, "urlopen") as http:
        result = provider.fetch_usdt_d_snapshot()
    assert result["ok"] is False
    assert result["primary_source_error"] == "S8_EXTERNAL_PRIMARY_DISABLED"
    assert result["fallback_error"] == "S8_USDTD_BROKER_NOT_CONFIGURED"
    http.assert_not_called()


def test_s8_denies_coinpaprika_and_binance_account(monkeypatch):
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/opt/release/test")
    monkeypatch.setenv("SPOT_V4_S8_USDTD_UNIX_SOCKET", "/run/bottrade-spot-usdtd/market.sock")
    for url in (provider.COINPAPRIKA_GLOBAL_URL, "https://api.binance.com/api/v3/account"):
        value, error = provider._fetch_json(url)
        assert value is None and error == "S8_EXTERNAL_PRIMARY_DISABLED"


def test_mock_unix_client_fetch_retains_original_owned_history_contract(monkeypatch):
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/opt/release/test")
    monkeypatch.setenv("SPOT_V4_S8_USDTD_UNIX_SOCKET", "/run/bottrade-spot-usdtd/market.sock")
    import socket
    class Readable:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def readline(self, maximum):
            assert maximum == 4097
            return (json.dumps({"ok": True, "data": raw_data()}) + chr(10)).encode()
    class Client:
        def __init__(self, *args): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def settimeout(self, value): assert value == 10
        def connect(self, path): assert path == "/run/bottrade-spot-usdtd/market.sock"
        def sendall(self, data): assert data == COMMAND
        def makefile(self, *args): return Readable()
    with patch.object(socket, "socket", Client), patch.object(provider.urllib.request, "urlopen") as http:
        result = provider.fetch_usdt_d_snapshot()
    assert result["ok"] is True
    assert result["provider"] == "COINGECKO"
    assert result["usdt_d_pct"] == 6.5
    assert result["source_mode"] == "FALLBACK"
    http.assert_not_called()


def test_original_non_s8_contract_unchanged(monkeypatch):
    monkeypatch.delenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", raising=False)
    seen = []
    monkeypatch.setattr(provider, "_coinpaprika_snapshot", lambda: ({"usdt_d_pct": 6.3}, None))
    monkeypatch.setattr(provider, "_coingecko_snapshot", lambda: (seen.append(1), None))
    result = provider.fetch_usdt_d_snapshot()
    assert result["source_mode"] == "PRIMARY" and result["usdt_d_pct"] == 6.3
    assert not seen


def test_fixed_command_allowlisted():
    assert COMMAND == b"USD_TETHER_DOMINANCE_V1\n"
    assert ALLOWED_UID == 979
    assert URL == "https://api.coingecko.com/api/v3/global"
    assert "COINGECKO" in MODEL
