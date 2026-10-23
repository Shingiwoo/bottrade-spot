"""Source-only tests of persistent Web nft guard lifecycle and rollback boundaries."""
from pathlib import Path

ROOT=Path(__file__).parents[1]
BASE=ROOT/"ops/systemd/g1b-maintenance"
GUARD=BASE/"spot-v4-s8-g1b-web-rest-egress-guard.service"
DEP=BASE/"96-g1b-web-guard-lifetime-dependency-20261024.conf"
WEB=BASE/"97-g1b-web-ws-safe-unified-rest-source-20261024.conf"
NFT=ROOT/"ops/nftables/spot_v4_s8_g1b_websocket_safe_rest_egress_v1.nft"


def test_guard_executable_and_scoped_stop_protected():
    unit=GUARD.read_text()
    assert "ExecStart=/usr/sbin/nft -f /opt/bottrade-spot/releases/RELEASE_SHA/ops/nftables/" in unit
    assert "ExecStop=/usr/sbin/nft delete table inet spot_v4_g1b_web_ws_safe_rest_v1" in unit
    assert "RemainAfterExit=yes" in unit
    assert "Before=fresh-rotation-web.service" in unit
    assert "Restart=no" in unit


def test_guard_has_only_netlink_cap_and_no_ip_network():
    unit=GUARD.read_text()
    for token in ("CapabilityBoundingSet=CAP_NET_ADMIN",
                  "AmbientCapabilities=CAP_NET_ADMIN",
                  "RestrictAddressFamilies=AF_NETLINK AF_UNIX",
                  "NoNewPrivileges=yes",
                  "ProtectSystem=strict","ProtectControlGroups=yes"):
        assert token in unit
    assert "PrivateNetwork=yes" not in unit
    assert "[Install]" not in unit


def test_lifecycle_prevents_web_running_without_guard_unit():
    dep=DEP.read_text()
    assert "BindsTo=spot-v4-s8-g1b-web-rest-egress-guard.service" in dep
    assert "After=spot-v4-s8-g1b-web-rest-egress-guard.service" in dep
    assert "ExecStart=" not in dep
    assert "SPOT_V4_G1B_WEB_REST_TRANSPORT=governed_uds_unified" in WEB.read_text()


def test_guard_dynamic_service_set_and_port_policy_agree():
    service=WEB.read_text()
    assert "NFTSet=cgroup:inet:spot_v4_g1b_web_ws_safe_rest_v1:web_rest_service" in service
    content=NFT.read_text()
    assert "table inet spot_v4_g1b_web_ws_safe_rest_v1" in content
    assert "set web_rest_service" in content
    assert content.count("tcp dport != 9443")==2
    assert "127.0.0.0/8" in content and "::1" in content


def test_no_bypass_privilege_or_policy_activation_from_static_units():
    source=WEB.read_text()
    for token in ("CapabilityBoundingSet=~CAP_NET_ADMIN CAP_NET_RAW CAP_BPF CAP_SYS_ADMIN",
                  "ProtectControlGroups=yes","NoNewPrivileges=yes"):
        assert token in source
    full=source+DEP.read_text()+GUARD.read_text()
    assert "all_senders_admission_enforced=true" not in full
    assert "ExecStart=/usr/bin/python" not in full
