"""Four focused source-only checks. No Binance access, no runtime mutation."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONF = ROOT / "ops/systemd/g1b-maintenance/98-g1b-web-localonly-cutover-rehearsal-20261024.conf"


def test_fixed_web_rest_socket_mode_and_kernel_outbound_denial():
    text = CONF.read_text()
    assert "SPOT_V4_G1B_WEB_REST_TRANSPORT=governed_uds_unified" in text
    assert "IPAddressDeny=any" in text
    assert "IPAddressAllow=localhost" in text
    assert "PrivateNetwork=yes" not in text


def test_web_main_process_not_replaced_and_temporary_only():
    text = CONF.read_text()
    assert "TEMPORARY MAINTENANCE TEST ONLY" in text
    for value in ("ExecStart=", "WorkingDirectory=", "User="):
        assert value not in text


def test_existing_web_client_uds_is_exclusive_and_pid_verified():
    client = (ROOT / "spot_v4_web/g1b_spot_rest_sender_telemetry_v1.py").read_text()
    uds = (ROOT / "spot_v4_web/g1b_governed_rest_uds_client_v1.py").read_text()
    assert 'uds_mode == "governed_uds_unified"' in client
    assert 'UNIFIED_SOCKET = "/run/bottrade-spot-public-market/governor-all/market.sock"' in uds
    assert "_unified_gateway_pid_verified" in uds


def test_both_broker_services_uds_only_and_no_internet():
    path = ROOT / "ops/systemd/g1b-maintenance/98-g1b-broker-uds-only-cutover-rehearsal-20261024.conf"
    text = path.read_text()
    for value in (
        "SPOT_V4_G1B_PUBLIC_SENDER_MODE=governed_uds",
        "PrivateNetwork=yes",
        "RestrictAddressFamilies=AF_UNIX",
        "IPAddressDeny=any",
        "CapabilityBoundingSet=",
        "AmbientCapabilities=",
    ):
        assert value in text
    assert "ExecStart=" not in text
