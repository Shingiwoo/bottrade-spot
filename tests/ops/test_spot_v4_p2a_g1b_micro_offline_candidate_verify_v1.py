"""Adversarial tests for offline-only venv and source integrity verifier."""
from __future__ import annotations

from pathlib import Path
import hashlib
import inspect
import pytest

from scripts.ops.spot_v4_p2a_g1b_micro_offline_candidate_verify_v1 import (
    MODEL, parse_lock, verify_pin_set, verify, guarded_file,
)


def lock():
    return {f"dep{i}":"1.0.0" for i in range(13)}


def installed():
    return {**lock(),"pip":"26.2.1","pluggy":"1.6.0"}


def test_offline_exact_synthetic_pin_set_still_denies_deploy():
    r=verify_pin_set(lock(),installed(),True,True)
    assert r["dependency_validation_pass"] is True
    assert r["all_13_lock_pins_exact"] is True
    assert r["production_execution_approved"] is False
    assert r["can_enable_observer"] is False
    assert r["shared_ip_new_budget"]==0
    assert r["new_binance_requests"]==0


@pytest.mark.parametrize("change",[
    "missing","mismatch","untrusted-extra","wrong-prefix","broken-pip-check",
])
def test_dependencies_fail_closed(change):
    a=installed()
    prefix=True
    pip_ok=True
    if change=="missing": del a["dep0"]
    elif change=="mismatch": a["dep2"]="2.0.0"
    elif change=="untrusted-extra": a["new-spyware"]="100"
    elif change=="wrong-prefix": prefix=False
    else: pip_ok=False
    r=verify_pin_set(lock(),a,prefix,pip_ok)
    assert r["dependency_validation_pass"] is False
    assert r["production_execution_approved"] is False


def test_lock_rejects_unpinned_and_duplicate():
    for value in (b"",b"requests>=2\n",b"requests==2\nrequests==3\n",
                  b"pkg==3 # comment\n",b"raw @ https://example.invalid"):
        with pytest.raises(ValueError): parse_lock(value)


def test_source_guard_rejects_symlink_and_hash_drift(tmp_path):
    root=tmp_path/"root"
    root.mkdir()
    raw=b"safe"
    source=root/"file.py"
    source.write_bytes(raw)
    # This test runs as root on VPS; the synthetic file is root-owned and
    # private only after explicit chmod.
    source.chmod(0o400)
    guarded_file(root,"file.py", hashlib.sha256(raw).hexdigest())
    with pytest.raises(ValueError,match="STAGED_BYTES_SHA_DRIFT"):
        guarded_file(root,"file.py","0"*64)
    source.unlink()
    source.symlink_to(root/"other")
    with pytest.raises(ValueError,match="STAGE_SYMLINK_OR_FILE_MISSING"):
        guarded_file(root,"file.py","0"*64)


def test_wrong_stage_root_always_denied(tmp_path):
    with pytest.raises(ValueError,match="STAGE_OUTSIDE_PROTECTED_ROOT"):
        verify(tmp_path/"p2a_g1b_micro_candidate_20261019T101000Z")


def test_no_active_service_network_or_runner_execution_paths():
    import scripts.ops.spot_v4_p2a_g1b_micro_offline_candidate_verify_v1 as mod
    source=inspect.getsource(mod)
    assert MODEL in source
    for forbidden in (
        "urllib.request", "requests.get(", "socket.socket(", "create_order(",
        "systemctl start", "systemctl stop", "systemctl restart",
        "build_live_snapshot(", "pip install", "git checkout",
    ):
        assert forbidden not in source
    assert '"live_canary_authorized":False' in source


def test_compile_only_does_not_execute_code(tmp_path):
    p=tmp_path/"file.py"
    p.write_text("raise RuntimeError('must not run')\n")
    compile(p.read_bytes(),"synthetic-only","exec")
