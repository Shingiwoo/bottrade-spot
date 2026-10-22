"""The S8 runtime observer does not mutate trading authority or service config."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import pytest

FILE = Path(__file__).resolve().parents[1] / "scripts/spot_v4_cr_s8_dependency_audit_v1.py"
spec = importlib.util.spec_from_file_location("cr_s8_audit_test", FILE)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def sample(status="SKIP_UPSTREAM_NOT_PASS",
           micro="SKIP_S8_MICRO_PARENT_NOT_ROOT",
           major="SKIP_MICRO_NOT_PASS"):
    return mod.JOURNAL_KEY + json.dumps({
        "status": status, "micro_status": micro,
        "major_mover_precursor_status": major,
    })


def summarize(payload, user="spotv4paper"):
    return mod.summarize_journal(payload, effective_user=user,
                                 unit_state="active",
                                 as_of_utc="2026-10-22T07:30:00Z")


def test_nonroot_micro_root_parent_guard_is_explicit_hold():
    result = summarize("\n".join([sample()] * 133))
    assert result["status"] == "HOLD_S8_MICRO_PRIVILEGE_CONTRACT_MISMATCH"
    assert result["sample_count"] == 133
    assert result["micro_status_counts"]["SKIP_S8_MICRO_PARENT_NOT_ROOT"] == 133
    assert result["execution_allowed"] is False
    assert result["configuration_change_allowed"] is False
    assert result["fix_requires_root_identity_change"] is False


@pytest.mark.parametrize("payload", [
    "",
    "No entries\n-- No entries --",
    "CAPITAL_ROTATION_SHADOW_SIDECAR=invalid-json",
    'CAPITAL_ROTATION_SHADOW_SIDECAR={"status":"UNLISTED"}',
    'CAPITAL_ROTATION_SHADOW_SIDECAR=[]',
])
def test_missing_or_corrupt_runtime_evidence_fails_closed(payload):
    result = summarize(payload)
    assert result["status"] == "HOLD_INSUFFICIENT_RUNTIME_EVIDENCE"
    assert result["execution_allowed"] is False


def test_root_user_does_not_get_mismatch_diagnosis():
    result = summarize(sample(), user="root")
    assert result["status"] == "HOLD_UPSTREAM_NOT_PASS"
    assert result["execution_allowed"] is False


def test_pass_observation_does_not_grant_execution():
    result = summarize(sample(status="PASS", micro="PASS", major="PASS"))
    assert result["status"] == "SIDECAR_PASS_OBSERVED"
    assert result["execution_allowed"] is False
    assert result["service_restart_allowed"] is False


def test_upstream_skip_with_different_reason_is_not_misclassified():
    result = summarize(sample(micro="SKIP_SOURCE_MISSING"))
    assert result["status"] == "HOLD_UPSTREAM_NOT_PASS"


def test_mixed_statuses_hold():
    result = summarize(sample() + "\n" + sample(status="PASS"))
    assert result["status"] == "HOLD_MIXED_SIDECAR_STATUSES"


def test_systemctl_identity_read_without_credentials():
    state = mod.parse_systemctl(
        "User=spotv4paper\nActiveState=inactive\n"
        "WorkingDirectory=/opt/bottrade-spot/releases/sha/app\n"
        "Environment=SECRET_DO_NOT_COPY\n"
    )
    assert state == {
        "User": "spotv4paper", "ActiveState": "inactive",
        "WorkingDirectory": "/opt/bottrade-spot/releases/sha/app",
    }


def test_source_has_no_sudo_mutation_network_or_self_healing():
    src = FILE.read_text()
    for forbidden in ("--execute", "systemctl restart", "systemctl stop",
                      "chown(", "chmod(", "sudo ", "requests.get(",
                      "shutil.rmtree(", "os.replace(", ".write_text("):
        assert forbidden not in src
