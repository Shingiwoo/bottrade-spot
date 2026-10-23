"""4 no-network source/regression tests for strict original market brokers."""
from pathlib import Path
ROOT=Path(__file__).parents[1]
BASE=ROOT/"ops/systemd/g1b-cutover"


def test_both_brokers_exclusively_unix_and_network_ip_denied():
    for name in ("bs","paper"):
        unit=(BASE/f"99-g1b-{name}-governed-unix-only-20261024.conf").read_text()
        assert "SPOT_V4_G1B_PUBLIC_SENDER_MODE=governed_uds" in unit
        assert "PrivateNetwork=yes" in unit
        assert "RestrictAddressFamilies=AF_UNIX" in unit
        assert "IPAddressDeny=any" in unit
        assert "CapabilityBoundingSet=" in unit
        assert "NoNewPrivileges=yes" in unit


def test_original_frozen_market_service_exec_unchanged():
    for name in ("bs","paper"):
        unit=(BASE/f"99-g1b-{name}-governed-unix-only-20261024.conf").read_text()
        assert "ExecStart=" not in unit
        assert "WorkingDirectory=" not in unit
        assert "PYTHONPATH=" not in unit


def test_no_market_timers_autostart_from_dropin():
    for name in ("bs","paper"):
        unit=(BASE/f"99-g1b-{name}-governed-unix-only-20261024.conf").read_text()
        assert "WantedBy=" not in unit
        assert "OnCalendar=" not in unit
        assert "ExecStartPost=" not in unit


def test_client_protects_unix_mode_against_direct_network_fallback():
    sender=(ROOT/"scripts/ops/spot_v4_s8_g1b_governed_session_v1.py").read_text()
    assert "governed_uds" in sender
    assert "PUBLIC_SENDER_MODE" in sender
    assert "governed_uds" in sender
