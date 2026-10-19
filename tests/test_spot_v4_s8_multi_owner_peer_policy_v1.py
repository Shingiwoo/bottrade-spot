"""S8 existing Unix broker kernel-bound two-original-owner policy, OFFLINE only.

No Binance requests, new broker process or production service changes.
Source policy is not an authorization for root-run original jobs to cut over.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import threading

import pytest
import requests

from scripts.ops.spot_v4_s8_public_market_unix_broker_v1 import (
    PublicMarketServer, validated_two_owner_peer_map, run,
)
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_market_only_shared_ip_ledger_v1 import OWNERS

MAP = {9101: "ORIGINAL_UNIFIED_BS", 9102: "SIGNAL_DEV_PAPER"}


class FakeResponse:
    status_code = 200
    headers = {"Content-Type": "application/json"}
    def iter_content(self, chunk_size):
        yield b'{"symbol":"BTCUSDT"}'
    def close(self):
        pass


class FakeSession:
    trust_env = False
    auth = None
    proxies = {}
    headers = {"Accept": "application/json"}
    cookies = {}
    cert = None
    def __init__(self):
        self.calls = []
    def get(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return FakeResponse()


def test_two_owner_map_full_and_read_only():
    policy = validated_two_owner_peer_map(MAP)
    assert set(policy.values()) == OWNERS
    assert policy[9101] == "ORIGINAL_UNIFIED_BS"
    with pytest.raises(TypeError):
        policy[9101] = "SIGNAL_DEV_PAPER"
    MAP_COPY = dict(MAP)
    MAP_COPY[9101] = "OTHER"
    assert policy[9101] == "ORIGINAL_UNIFIED_BS"


@pytest.mark.parametrize("invalid", [
    {},
    {9101: "ORIGINAL_UNIFIED_BS"},
    {9101: "ORIGINAL_UNIFIED_BS", 9102: "ORIGINAL_UNIFIED_BS"},
    {0: "ORIGINAL_UNIFIED_BS", 9102: "SIGNAL_DEV_PAPER"},
    {-1: "ORIGINAL_UNIFIED_BS", 9102: "SIGNAL_DEV_PAPER"},
    {True: "ORIGINAL_UNIFIED_BS", 9102: "SIGNAL_DEV_PAPER"},
    {9101: "ORIGINAL_UNIFIED_BS", 9102: "UNRECOGNIZED"},
    {"9101": "ORIGINAL_UNIFIED_BS", 9102: "SIGNAL_DEV_PAPER"},
    {9101: "ORIGINAL_UNIFIED_BS", 9102: "SIGNAL_DEV_PAPER", 9103: "EXTRA"},
])
def test_root_duplicate_missing_unknown_bool_or_string_uid_refused(invalid):
    with pytest.raises(MarketOnlyRejected):
        validated_two_owner_peer_map(invalid)


def test_single_uid_legacy_peer_policy_preserved(tmp_path):
    path = tmp_path / "legacy.sock"
    with PublicMarketServer(str(path), 9201, FakeSession()) as server:
        assert server.owner_for_peer_uid(9201) == "S8_SINGLE_PEER_LEGACY"
        assert server.owner_for_peer_uid(9202) is None
        assert server.owner_for_peer_uid(True) is None


def test_conflicting_policy_rejected_before_socket(tmp_path):
    path = tmp_path / "bad.sock"
    with pytest.raises(MarketOnlyRejected, match="conflict"):
        PublicMarketServer(str(path), 9201, FakeSession(), trusted_owner_uids=MAP)
    assert not path.exists()


def test_multi_owner_policy_never_accepts_real_transport(tmp_path):
    path = tmp_path / "real.sock"
    with pytest.raises(MarketOnlyRejected, match="offline fake"):
        PublicMarketServer(str(path), None, trusted_owner_uids=MAP)
    with requests.Session() as real:
        with pytest.raises(MarketOnlyRejected, match="offline fake"):
            PublicMarketServer(str(path), None, real, trusted_owner_uids=MAP)
    assert not path.exists()


def test_multi_owner_kernel_policy_pure_owner_resolution(tmp_path):
    path = tmp_path / "fake.sock"
    with PublicMarketServer(str(path), None, FakeSession(),
                            trusted_owner_uids=MAP) as server:
        assert server.owner_for_peer_uid(9101) == "ORIGINAL_UNIFIED_BS"
        assert server.owner_for_peer_uid(9102) == "SIGNAL_DEV_PAPER"
        assert server.owner_for_peer_uid(0) is None
        assert server.owner_for_peer_uid(9103) is None
        assert server.owner_for_peer_uid("9101") is None


def test_live_broker_cli_cannot_enable_two_owner_policy(tmp_path):
    with pytest.raises(MarketOnlyRejected):
        run(tmp_path / "does-not-exist.sock", 9101)
    assert not (tmp_path / "does-not-exist.sock").exists()


@pytest.mark.skipif(os.geteuid() == 0, reason="Kernel peer identity test requires nonroot uid")
def test_real_kernel_peer_uds_accepts_one_identity_and_rejects_json_owner_spoof(tmp_path):
    """One real nonroot socket; opposite owner UID is unavailable by design."""
    uid = os.geteuid()
    fake = FakeSession()
    policy = {uid: "ORIGINAL_UNIFIED_BS", uid + 1: "SIGNAL_DEV_PAPER"}
    path = tmp_path / "two-owner.sock"
    with PublicMarketServer(str(path), None, fake, trusted_owner_uids=policy) as server:
        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            def send(obj):
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
                    conn.settimeout(3)
                    conn.connect(str(path))
                    conn.sendall(json.dumps(obj).encode() + b"\n")
                    return json.loads(conn.recv(4096))
            packet = {"method": "GET", "path": "/api/v3/ticker",
                      "params": {"symbol": "BTCUSDT"}}
            assert send(packet) == {"ok": True, "data": {"symbol": "BTCUSDT"}}
            assert len(fake.calls) == 1
            assert send({**packet, "owner": "SIGNAL_DEV_PAPER"}) == {
                "ok": False, "reason": "MARKET_ONLY_DENIED"
            }
            assert len(fake.calls) == 1  # owner spoof never reaches fake HTTP
        finally:
            server.shutdown()
            thread.join(timeout=3)
