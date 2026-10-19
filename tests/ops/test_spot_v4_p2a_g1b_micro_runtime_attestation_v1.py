"""Offline G1B Micro Sonar provenance/lock adversarial gates; never permit rollout."""
from __future__ import annotations

import inspect

import pytest
from scripts.ops.spot_v4_p2a_g1b_micro_runtime_attestation_v1 import (
    MODEL, RUNNER_REL, LOCK_REL, SOURCE_REQUIREMENTS_REL, compare_lock,
    evaluate, parse_lock, static_expected_sha,
)


PIN = "994abf0419d26959135771616f858107d65877b7"


def provenance(*, matched=True, clean=True, tracked=True):
    return {
        "expected_owner_commit": PIN,
        "actual_commit": PIN if matched else "0" * 40,
        "expected_commit_matches_worktree": matched,
        "worktree_clean_including_untracked": clean,
        "commit_stable_during_audit": matched,
        "tracked_file_digests": {
            p: {"exact_match": tracked, "local_sha256": "a" * 64}
            for p in (RUNNER_REL, LOCK_REL, SOURCE_REQUIREMENTS_REL)
        },
    }


def perms(*, root_owned=True, writable=False, acl=False):
    return {
        "root_owns_all_examined_paths": root_owned,
        "any_group_or_other_writable": writable,
        "acl_policy_exhaustively_verified": acl,
    }


def report(**kwargs):
    args = {
        "owner_sha": PIN,
        "git": provenance(),
        "lock": compare_lock({"requests": "2.34.2"}, {"requests": "2.34.2"}),
        "mutability": perms(root_owned=True, writable=False, acl=True),
        "python": "3.14.4",
    }
    args.update(kwargs)
    return evaluate(**args)


def assert_never_live(out):
    assert out["model"] == MODEL
    assert out["status"].startswith("HOLD")
    assert out["micro_runtime_executed"] is False
    assert out["production_venv_modified"] is False
    assert out["live_app_or_systemd_modified"] is False
    assert out["can_enable_observer"] is False
    assert out["live_canary_authorized"] is False
    assert out["shared_ip_new_budget_weight"] == 0
    assert out["new_ip_added"] is False
    assert out["binance_requests_added"] == 0
    assert out["four_coin_pilot_authorized"] is False
    assert out["decision_authority"] == "NONE"
    assert not any(out[name] for name in (
        "ready_mutation", "paper_mutation", "be_mutation", "live_order_change"
    ))


def test_even_fully_matching_synthetic_source_and_lock_is_not_deployment_authorization():
    r=report()
    assert r["source_commit_and_tracked_blob_snapshot_verified"] is True
    assert "SHARED_IP_WEIGHT_PER_OWNER_NOT_PROVEN" in r["blockers"]
    assert_never_live(r)


def test_owner_pin_requires_one_literal_direct_top_level_assignment():
    raw=f'MICRO_SONAR_EXPECTED_SHA="{PIN}"\n'.encode()
    assert static_expected_sha(raw)==PIN
    for variant in (
        b"MICRO_SONAR_EXPECTED_SHA=calculate_sha()\n",
        b'MICRO_SONAR_EXPECTED_SHA="notasha"\n',
        b'MICRO_SONAR_EXPECTED_SHA="' + PIN.encode() + b'"\nMICRO_SONAR_EXPECTED_SHA="' + PIN.encode() + b'"\n',
        b"def func():\n    MICRO_SONAR_EXPECTED_SHA='ignored'\n",
    ):
        with pytest.raises(ValueError):
            static_expected_sha(variant)


def test_lock_parser_strict_and_normalized():
    result=parse_lock(b"Requests==2.34.2\npython_dateutil==2.9.0.post0\n\n# comment\n")
    assert result=={"requests":"2.34.2","python-dateutil":"2.9.0.post0"}
    for invalid in (
        b"", b"requests>=2\n", b"requests==2\nrequests==2\n",
        b"requests==2 # trailing\n", b"requests==2\nrequests>=4\n",
        b"private @ https://internal.invalid/secret\n",
    ):
        with pytest.raises(ValueError):
            parse_lock(invalid)


def test_mismatch_not_silently_coerced_to_newer_version():
    r=compare_lock(
        {"numpy":"2.5.1","pytest":"9.1.1","requests":"2.34.2"},
        {"numpy":"2.5.2","requests":"2.34.2","pip":"26.0"},
    )
    assert r["version_mismatches"]==[
        {"package":"numpy","expected":"2.5.1","actual":"2.5.2"}
    ]
    assert r["missing_from_existing_runtime"]==["pytest"]
    assert r["unlisted_existing_runtime_packages"]==["pip"]
    assert r["full_lock_match"] is False
    assert r["matching_lock_distribution_count"]==1
    x=report(lock=r)
    assert "SHARED_VENV_NOT_EQUAL_MICRO_LOCKFILE" in x["blockers"]
    assert_never_live(x)


def test_git_head_mismatch_holds():
    r=report(git=provenance(matched=False))
    assert "MICRO_HEAD_NOT_EXACT_OR_UNSTABLE" in r["blockers"]
    assert r["source_commit_and_tracked_blob_snapshot_verified"] is False
    assert_never_live(r)


def test_untracked_or_dirty_worktree_holds():
    r=report(git=provenance(clean=False))
    assert "MICRO_WORKTREE_HAS_LOCAL_OR_UNTRACKED_CHANGES" in r["blockers"]
    assert r["source_commit_and_tracked_blob_snapshot_verified"] is False
    assert_never_live(r)


def test_runner_blob_mismatch_holds_even_head_matches():
    r=report(git=provenance(tracked=False))
    assert "MICRO_TRACKED_BLOBS_MISMATCH" in r["blockers"]
    assert r["source_commit_and_tracked_blob_snapshot_verified"] is False
    assert_never_live(r)


def test_owner_pin_mismatch_holds():
    r=report(owner_sha="f"*40)
    assert "SIGNAL_DEV_OWNER_PIN_UNVERIFIED" in r["blockers"]
    assert_never_live(r)


def test_nonroot_owner_of_executable_cannot_be_declared_privilege_safe():
    r=report(mutability=perms(root_owned=False))
    assert "ROOT_SERVICE_CONSUMES_NONROOT_OWNED_EXTERNAL_SOURCE" in r["blockers"]
    assert_never_live(r)


def test_group_writable_external_source_fails_privileged_isolation_gate():
    r=report(mutability=perms(writable=True))
    assert "EXTERNAL_SOURCE_GROUP_OR_OTHER_WRITABLE" in r["blockers"]
    assert_never_live(r)


def test_missing_acl_provenance_keeps_hold():
    r=report(mutability=perms(acl=False))
    assert "EXTERNAL_FILESYSTEM_ACL_AND_RACE_NOT_ATTESTED" in r["blockers"]
    assert_never_live(r)


def test_no_network_service_or_original_runner_execution_in_source():
    import scripts.ops.spot_v4_p2a_g1b_micro_runtime_attestation_v1 as module
    src=inspect.getsource(module)
    assert MODEL in src
    for forbidden in (
        "urllib.request", "requests.get(", "socket.socket(",
        "pip install", "systemctl start", "systemctl stop",
        "systemctl restart", "create_order(", "build_live_snapshot(",
    ):
        assert forbidden not in src


def test_no_arbitrary_receipt_paths():
    import scripts.ops.spot_v4_p2a_g1b_micro_runtime_attestation_v1 as mod
    for name in ("../escape.json","foo.json","p2a_g1b_micro_attestation_20261019T0945Z.json.evil"):
        with pytest.raises(ValueError,match="RECEIPT_NAME_INVALID"):
            mod.persist({},name)
