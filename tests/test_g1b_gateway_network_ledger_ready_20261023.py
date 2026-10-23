"""Four narrow offline security / systemd acceptance checks."""
from pathlib import Path
import re

ROOT=Path(__file__).parents[1]
BASE=ROOT/"ops/systemd/sonar-s8-delegation/spot-v4-s8-global-market-egress-hold.service"
DROP=ROOT/"ops/systemd/sonar-s8-delegation/98-g1b-unified-gateway-network-ledger-ready-20261023.conf"


def test_egress_only_one_listed_ledger_write_path():
    text=DROP.read_text()
    paths=re.findall(r"^ReadWritePaths=(.+)$",text,re.M)
    assert paths==["/var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1"]
    assert "PrivateNetwork=no" in text
    assert "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6" in text
    assert re.search(r"^IPAddressDeny=$",text,re.M)


def test_gateway_keeps_source_identity_hardening_no_timer():
    base=BASE.read_text()
    assert "User=spotv4market" in base
    assert "Group=spotv4market" in base
    for token in ("NoNewPrivileges=yes","CapabilityBoundingSet=",
                  "ProtectSystem=strict","Restart=no"):
        assert token in base
    assert "ExecStart=" not in DROP.read_text()
    assert "[Timer]" not in DROP.read_text()


def test_does_not_claim_complete_ip_policy_or_live_admission():
    src=(ROOT/"scripts/ops/spot_v4_s8_g1b_unified_market_egress_gateway_v1.py").read_text()
    assert "LockedIPGovernor(ROOT,ATTESTATION,owner_uid=OWNER_UID)" in src
    assert "return dict(HOLD)" in src
    assert "SPOT_V4_G1B_PUBLIC_SENDER_MODE=governed_uds" not in DROP.read_text()
    assert "all_senders_admission_enforced=true" not in DROP.read_text()


def test_web_existing_market_stream_is_not_reconfigured():
    assert "fresh-rotation-web" not in DROP.read_text()
    assert "spot-s8-public-market-bs" not in DROP.read_text()
    assert "spot-s8-public-market-paper" not in DROP.read_text()
