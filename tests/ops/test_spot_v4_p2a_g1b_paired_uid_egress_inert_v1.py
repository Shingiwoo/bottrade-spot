"""End-to-end inactive owner UID, state and Unix egress feasibility gates."""
from __future__ import annotations
import os
from pathlib import Path
import inspect
import pytest

from scripts.ops.spot_v4_p2a_g1b_paired_uid_egress_inert_v1 import (
    APP, CHILD_SOURCE, MODEL, OWNERS, UNKNOWN_UID, expected_child_checks,
    FakeSession, FakeResponse, inert_two_owner_simulation, original_gate,
)


def valid_owner(uid=61501):
    return {
        "uid": uid,
        "source_read": True,
        "ready_read": True,
        "other_state_read": False,
        "original_source_read": False,
        "original_signal_state_read": False,
        "own_state_write": True,
        "fake_http_success": True,
        "spoof_rejected": True,
        "unknown_uid_socket_denied": False,
    }


def test_two_exact_nonroot_synthetic_owner_uids():
    assert set(OWNERS.values()) == {"ORIGINAL_UNIFIED_BS", "SIGNAL_DEV_PAPER"}
    assert all(x > 0 for x in OWNERS)
    assert UNKNOWN_UID not in OWNERS


def test_approved_owner_permission_and_socket_checks():
    assert expected_child_checks(61501, valid_owner())
    assert expected_child_checks(61502, valid_owner(61502))


@pytest.mark.parametrize("item,value", [
    ("source_read", False),
    ("ready_read", False),
    ("other_state_read", True),
    ("original_source_read", True),
    ("original_signal_state_read", True),
    ("own_state_write", False),
    ("fake_http_success", False),
    ("spoof_rejected", False),
    ("unknown_uid_socket_denied", True),
])
def test_owner_output_fail_closed_on_any_boundary(item, value):
    r = valid_owner()
    r[item] = value
    assert not expected_child_checks(61501, r)


def test_unknown_uid_must_fail_real_socket_and_not_write_state():
    r = valid_owner(UNKNOWN_UID)
    r.update(
        own_state_write=None,
        fake_http_success=False,
        spoof_rejected=False,
        unknown_uid_socket_denied=True,
    )
    assert expected_child_checks(UNKNOWN_UID, r)
    r["unknown_uid_socket_denied"] = False
    assert not expected_child_checks(UNKNOWN_UID, r)


def test_existing_frozen_source_used_only_as_deny_probe():
    assert APP.name == "app"
    assert "BinancePublicClient" not in CHILD_SOURCE
    assert "socket.AF_UNIX" in CHILD_SOURCE
    assert "original_source_read" in CHILD_SOURCE
    assert "original_signal_state_read" in CHILD_SOURCE


def test_fake_http_transport_can_only_respond_in_memory():
    fake = FakeSession()
    assert fake.calls == 0
    response = fake.get()
    assert response.status_code == 200
    assert b"BTCUSDT" in b"".join(response.iter_content(2048))
    assert fake.calls == 1
    assert "requests" not in inspect.getsource(FakeSession)


@pytest.mark.skipif(os.geteuid() != 0, reason="synthetic setpriv UID switch requires root")
def test_full_paired_service_uid_and_kernel_peer_inert_smoke():
    a = inert_two_owner_simulation()
    assert a["status"] == "PASS_INERT_PAIRED_UID_KERNEL_HANDOFF_HOLD_ORIGINAL_CUTOVER"
    assert a["fake_http_calls"] == 2
    assert a["production_socket_and_systemd_unchanged"]
    assert not a["original_service_user_change_authorized"]
    assert not a["broker_deployment_authorized"]
    assert not a["authentic_ip_quota_bootstrap_and_direct_egress_proven"]
    assert not a["original_dynamic_child_paths_and_permissions_complete"]
    assert not a["four_coin_pilot_authorized"]
    assert a["new_binance_requests"] == 0
    assert a["decision_authority"] == "NONE"
    assert not any(a[k] for k in (
        "ready_mutation", "paper_mutation", "be_mutation", "live_order_change",
    ))
