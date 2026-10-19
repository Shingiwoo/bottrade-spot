"""No-write/no-network owner opt-in preflight tests against synthetic source trees."""
from __future__ import annotations

import json
from pathlib import Path

from scripts.ops.spot_v4_p2a_g1b_one_owner_observer_preflight_v1 import (
    APP_CLIENT, APP_OBSERVER, TARGET_OWNER, TARGET_SERVICE, evaluate_preflight,
    sha256_content, _safe_file,
)


SHA = "a" * 40
APP = "/simulated/old-app"
CLIENT = b"trusted client source"
OBSERVER = b"trusted observer source"


def service(**kwargs):
    d = {
        "Id": TARGET_SERVICE, "ActiveState": "inactive",
        "User": "root", "WorkingDirectory": APP,
        "ExecStart": "argv[]=python /simulated/old-app/scripts/spot_v4_strategy_matrix_shadow_v1.py"
    }
    d.update(kwargs)
    return d


def check(**kwargs):
    args = {
        "git_sha": SHA,
        "git_client": CLIENT,
        "live_client": CLIENT,
        "git_observer": OBSERVER,
        "live_observer": OBSERVER,
        "service_properties": service(),
        "timer_active": True,
        "app_root": APP,
        "flag_state": "OFF",
    }
    args.update(kwargs)
    return evaluate_preflight(**args)


def safe(result):
    assert result["can_activate_optin_now"] is False
    assert result["production_enforcement_installed"] is False
    assert result["new_binance_requests"] == 0
    assert result["new_public_ip"] is False
    assert result["four_coin_pilot_authorized"] is False
    assert result["decision_authority"] == "NONE"
    assert not any(result[x] for x in (
        "ready_mutation", "paper_mutation", "be_mutation", "live_order_change"
    ))


def test_even_exact_app_git_never_authorizes_canary():
    r = check()
    assert r["preflight_status"] == "SOURCE_PARITY_ONLY_NEEDS_SEPARATE_APPROVAL"
    assert not r["blockers"]
    assert r["owner"] == TARGET_OWNER
    safe(r)


def test_git_client_source_skew_forces_hold():
    r = check(live_client=b"historic active production")
    assert "APP_CLIENT_NOT_EXACT_GIT" in r["blockers"]
    assert r["client_app_sha256"] != r["client_git_sha256"]
    safe(r)


def test_absent_uninstalled_observer_forces_hold():
    r = check(live_observer=None)
    assert "APP_OBSERVER_NOT_EXACT_GIT" in r["blockers"]
    assert r["observer_app_sha256"] is None
    safe(r)


def test_unknown_environment_file_never_claims_optin_is_off():
    r = check(flag_state="UNKNOWN")
    assert "OWNER_ENVFILE_OPTIN_NOT_EXHAUSTIVELY_VERIFIED" in r["blockers"]
    safe(r)


def test_existing_optin_enabled_unreconciled_blocks():
    r = check(flag_state="ON")
    assert "EXISTING_OPTIN_ALREADY_ON_UNRECONCILED" in r["blockers"]
    safe(r)


def test_wrong_service_and_timer_block():
    r = check(service_properties=service(Id="spot-v4-some-other-producer.service"),
              timer_active=False)
    assert "WRONG_OWNER_SERVICE" in r["blockers"]
    assert "NATURAL_OWNER_TIMER_NOT_ACTIVE" in r["blockers"]
    safe(r)


def test_wrong_user_or_entrypoint_fails_closed():
    r = check(service_properties=service(User="nobody", ExecStart="python -c '{}'",
                                         WorkingDirectory="/other"))
    assert "OWNER_SERVICE_USER_UNEXPECTED" in r["blockers"]
    assert "OWNER_EXECUTABLE_NOT_VERIFIED" in r["blockers"]
    assert "OWNER_SERVICE_ROOT_UNEXPECTED" in r["blockers"]
    safe(r)


def test_missing_git_source_and_invalid_sha_are_hold():
    r = check(git_sha="malformed",git_observer=None,git_client=None)
    assert "GIT_SHA_INVALID" in r["blockers"]
    assert "GIT_OBSERVER_UNAVAILABLE" in r["blockers"]
    assert "GIT_CLIENT_UNAVAILABLE" in r["blockers"]
    safe(r)


def test_symlink_app_source_is_not_trusted(tmp_path):
    root=tmp_path/"app"
    root.mkdir()
    file=root/APP_CLIENT
    file.parent.mkdir(parents=True)
    outside=tmp_path/"outside"
    outside.write_bytes(CLIENT)
    file.symlink_to(outside)
    assert _safe_file(root,APP_CLIENT) is None


def test_regular_app_bytes_can_be_hashed_with_no_side_effects(tmp_path):
    root=tmp_path/"app"
    root.mkdir()
    file=root/APP_CLIENT
    file.parent.mkdir(parents=True)
    file.write_bytes(CLIENT)
    assert _safe_file(root,APP_CLIENT)==CLIENT
    assert sha256_content(CLIENT)==sha256_content(_safe_file(root,APP_CLIENT))


def test_receipt_never_contains_env_value_credentials_or_symbol():
    r=check(flag_state="UNKNOWN",live_client=b"test client BTCUSDT TOKEN_SECRET")
    raw=json.dumps(r,sort_keys=True)
    assert "BTCUSDT" not in raw and "TOKEN_SECRET" not in raw
    assert "SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY=1" not in raw
    safe(r)


def test_readonly_module_contains_no_binance_client_or_systemd_mutation():
    import inspect
    import scripts.ops.spot_v4_p2a_g1b_one_owner_observer_preflight_v1 as mod
    src=inspect.getsource(mod)
    for forbidden in (
        "urllib.request","requests.get","socket.socket",
        "systemctl restart","systemctl stop","systemctl start",
        "daemon-reload","git checkout","git reset --hard",
        "BinancePublicClient(", "create_order("
    ):
        assert forbidden not in src
    assert TARGET_SERVICE in src
