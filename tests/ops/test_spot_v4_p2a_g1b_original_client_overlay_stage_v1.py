"""Pure/inert G1B legacy original client overlay tests, not a live deployment."""
from __future__ import annotations

import inspect
from pathlib import Path
import tempfile

import pytest

from scripts.ops.spot_v4_p2a_g1b_original_client_overlay_stage_v1 import (
    HUNK, INJECTION, MODEL, digest, minimal_injection, build_overlay,
    _safe_stage_target,
)


def fixture_source() -> bytes:
    # A byte-level fixture, independent of any production path or live service.
    return (
        b"from __future__ import annotations\n"
        b"class Dummy:\n"
        b"    def _get_json(self, path, response):\n"
        + HUNK
        + b"            raise RuntimeError('LIMIT')\n"
        + b"        return response.json()\n"
    )


def test_minimal_insertion_roundtrip_byte_exact_and_compile():
    source = fixture_source()
    patched = minimal_injection(source)
    assert patched.count(INJECTION) == 1
    assert patched.replace(INJECTION, b"", 1) == source
    compile(patched, "original-source", "exec")
    assert b"SPOT_V4_S8_TRUSTED_CODE_ROOT" not in patched


def test_duplicate_hunk_denied():
    with pytest.raises(ValueError, match="AMBIGUOUS_ORIGINAL_CLIENT_HUNK"):
        minimal_injection(fixture_source()+HUNK)


def test_absent_hunk_denied():
    with pytest.raises(ValueError, match="AMBIGUOUS_ORIGINAL_CLIENT_HUNK"):
        minimal_injection(b"class Empty: pass\n")


def test_s8_source_must_not_be_mass_copied():
    with pytest.raises(ValueError, match="S8_SOURCE_PRESENT_UNEXPECTED"):
        minimal_injection(fixture_source()+b"# SPOT_V4_S8_TRUSTED_CODE_ROOT\n")


def test_original_preexisting_observer_denied():
    with pytest.raises(ValueError, match="OBSERVER_ALREADY_PRESENT"):
        minimal_injection(fixture_source()+b"# SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY\n")


def test_wrong_original_sha_cannot_stage_even_valid_hunk():
    with pytest.raises(ValueError, match="ORIGINAL_ACTIVE_CLIENT_HASH_DRIFT"):
        build_overlay(fixture_source(), b"anything")


def test_stage_must_not_target_app_or_untrusted_tmp_dir(tmp_path):
    for root in (tmp_path/"p2a_g1b_orig_overlay_wrong",Path("/home/coin_screener_v4_0_0_rc1_1/app/screener_v33")):
        with pytest.raises(ValueError, match="STAGE_OUTSIDE_PROTECTED_RECEIPT_NAMESPACE"):
            _safe_stage_target(root)


def test_manifest_model_cannot_be_an_exchange_producer():
    import scripts.ops.spot_v4_p2a_g1b_original_client_overlay_stage_v1 as mod
    text = inspect.getsource(mod)
    assert MODEL in text
    for forbidden in (
        "socket.socket(", "requests.get(", "urllib.request.urlopen(",
        "systemctl restart", "systemctl start", "systemctl stop",
        "service restart", "git reset --hard", "create_order("
    ):
        assert forbidden not in text


def test_deterministic_no_new_http_call_or_s8_branch():
    p=minimal_injection(fixture_source())
    assert p.count(b"response.json()") == 1
    assert p.count(b"response.status_code") >= 2
    assert p.count(b"SPOT_V4_S8_TRUSTED_CODE_ROOT") == 0
    assert p.count(b"SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY") == 1
    assert p.count(b"observe_final_response") >= 1


def test_owner_never_silently_authorized_by_stager():
    import scripts.ops.spot_v4_p2a_g1b_original_client_overlay_stage_v1 as m
    txt=inspect.getsource(m.stage)
    for guard in ("four_coin_pilot_authorized", "one_owner_canary_activated", "production_enforcement_installed"):
        assert guard in txt
    assert '"decision_authority": "NONE"' in txt
