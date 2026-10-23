"""Four narrow broker-boundary tests; no Binance request or service change."""
from pathlib import Path
import ast

import pytest
from scripts.ops import spot_v4_s8_micro_market_hold_broker_v1 as broker


def test_only_kernel_uid980_eligible():
    assert broker.peer_admitted(980)
    for uid in (0, 977, 978, 979, 981, True, "980", None):
        assert not broker.peer_admitted(uid)


def test_different_socket_root_never_passes():
    assert not broker.safe_runtime_root(Path("/tmp/micro/market.sock"))


def test_wrong_broker_uid_cannot_bind(monkeypatch):
    monkeypatch.setattr(broker.os, "geteuid", lambda: 978)
    monkeypatch.setattr(broker.os, "getegid", lambda: 974)
    with pytest.raises(RuntimeError, match="IDENTITY"):
        broker.run()


def test_unit_denies_real_network_and_extra_timers():
    unit=(Path(__file__).resolve().parents[1] /
          "ops/systemd/sonar-s8-delegation/spot-s8-public-market-micro-hold.service").read_text()
    code=(Path(__file__).resolve().parents[1] /
          "scripts/ops/spot_v4_s8_micro_market_hold_broker_v1.py").read_text()
    assert broker.HOLD == {"ok": False, "reason": "GLOBAL_IP_GOVERNOR_HOLD"}
    assert "User=spotv4market" in unit and "Group=spotv4micro" in unit
    assert "PrivateNetwork=yes" in unit
    assert "RestrictAddressFamilies=AF_UNIX" in unit
    assert "IPAddressDeny=any" in unit
    assert "CapabilityBoundingSet=" in unit
    assert "RuntimeDirectoryMode=0710" in unit
    assert "ReadWritePaths=" not in unit and "[Timer]" not in unit
    assert "OnSuccess=" not in unit and "ExecStartPost=" not in unit
    tree=ast.parse(code)
    imported={
        alias.name for node in ast.walk(tree)
        if isinstance(node,ast.Import) for alias in node.names
    } | {
        node.module for node in ast.walk(tree)
        if isinstance(node,ast.ImportFrom)
    }
    assert not imported.intersection({"requests","urllib","urllib.request","httpx","websocket","websockets"})
