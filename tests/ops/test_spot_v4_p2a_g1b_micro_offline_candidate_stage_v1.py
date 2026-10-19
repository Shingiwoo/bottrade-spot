"""Fail-closed P2-A G1B pinned Micro Sonar offline snapshot security tests."""
from __future__ import annotations
import io
from pathlib import Path
import tarfile

import pytest
from scripts.ops.spot_v4_p2a_g1b_micro_offline_candidate_stage_v1 import (
    EXPECTED_TREE, LOCK, MODEL, RUNNER, digest,
    inspect_archive, safe_name, trusted_destination, stage,
)


def fake_archive(path="scripts/try.py", symlink=False):
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        info=tarfile.TarInfo(path)
        if symlink:
            info.type=tarfile.SYMTYPE
            info.linkname="/etc/passwd"
            t.addfile(info)
        else:
            value=b"print('test')"
            info.size=len(value)
            t.addfile(info,io.BytesIO(value))
    return buf.getvalue()


def test_safe_archive_paths_reject_traversal_and_dot_prefix():
    assert safe_name("scripts/safe.py")
    assert safe_name("screener_v33/__init__.py")
    assert safe_name("requirements.lock.txt")
    assert safe_name("scripts")
    for item in ("/etc/passwd", "../secret", "scripts/../secret", "scripts\\evil",
                 "other_module/unsafe.py", "./scripts/hello.py", ""):
        assert not safe_name(item),item


def test_archive_rejects_links_and_unsafe_paths():
    for payload in (
        fake_archive("../escape.txt"),
        fake_archive("scripts/escape.py",symlink=True),
        fake_archive("/etc/passwd"),
        fake_archive("scripts/../../etc/passwd"),
        fake_archive(),
    ):
        with pytest.raises(ValueError):
            inspect_archive(payload)


def test_untrusted_destination_disallowed(tmp_path):
    trusted=tmp_path/"trusted"
    trusted.mkdir()
    for name in ("app", "../outside", "p2a_g1b_micro_candidate_notatime"):
        with pytest.raises(ValueError):
            trusted_destination(trusted/name,root=trusted)


def test_destination_group_writable_denied(tmp_path):
    root=tmp_path/"root";root.mkdir(mode=0o777)
    root.chmod(0o770)
    name=root/"p2a_g1b_micro_candidate_20261019T101000Z"
    with pytest.raises(ValueError,match="ROOT_STAGE_PRIVILEGE_UNTRUSTED"):
        trusted_destination(name,root=root)


def test_nonmatching_tree_or_dirty_git_never_creates_staging(tmp_path):
    dest=tmp_path/"should-never-exist"
    for tree,clean in ((EXPECTED_TREE,False),("0"*40,True)):
        with pytest.raises(ValueError,match="SOURCE_GIT_TREE_OR_CLEANLINESS_UNVERIFIED"):
            stage(destination=dest,archive=b"",wheel_root=tmp_path,
                  git_tree=tree,git_clean=clean)
        assert not dest.exists()


def test_stage_never_deployment_permission():
    import inspect
    import scripts.ops.spot_v4_p2a_g1b_micro_offline_candidate_stage_v1 as mod
    source=inspect.getsource(mod.stage)
    for literal in ('"production_cutover_authorized": False',
                    '"one_owner_observer_authorized": False',
                    '"four_coin_pilot_authorized": False',
                    '"new_binance_requests": 0',
                    '"source_mutable_by_unprivileged_git_worktree_owner": False',
                    '"offline_wheel_origin_signed_or_verified": False'):
        assert literal in source
    assert MODEL in inspect.getsource(mod)


def test_no_network_pip_git_fetch_or_production_edits():
    import inspect
    import scripts.ops.spot_v4_p2a_g1b_micro_offline_candidate_stage_v1 as mod
    source=inspect.getsource(mod)
    for forbidden in ("systemctl start","systemctl stop","systemctl restart",
                      "git fetch","git pull","pip install","create_order(",
                      "requests.get(", "urllib.request", "socket.socket("):
        assert forbidden not in source


def test_git_command_subcommands_restricted():
    import scripts.ops.spot_v4_p2a_g1b_micro_offline_candidate_stage_v1 as mod
    with pytest.raises(ValueError):
        mod.git_read(["reset","--hard"])
    with pytest.raises(ValueError):
        mod.git_read(["checkout","main"])


def test_sha256_deterministic():
    assert digest(b"a")=="ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb"


def test_archive_rejects_duplicate_file_entry():
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w") as t:
        for _ in range(2):
            item=tarfile.TarInfo("scripts/a.py")
            item.size=1
            t.addfile(item,io.BytesIO(b"x"))
    with pytest.raises(ValueError,match="ARCHIVE_FILE_TOO_LARGE_OR_DUPLICATE"):
        inspect_archive(buf.getvalue())
