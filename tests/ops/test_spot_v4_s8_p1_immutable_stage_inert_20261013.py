"""P1 isolated inert release safety: no staging, no privileged operations."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

BASE = "816c680c107187021309bcfb4d17e75c9c2c9ba5"
OLD = "0e90dfb0889684d185f97d5e8097c054d04e7258"
REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py"


def load():
    spec = importlib.util.spec_from_file_location("s8_p1_inert", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO_ROOT), *args], text=True).strip()


def test_release_stage_source_pins_original_immutable_and_current_p0_main():
    m = load()
    assert m.BASE_MAIN == BASE
    assert m.OLD_SHA == OLD
    assert m.BS_POINTER_SHA == "1dfe2c311d9a24af351d9370028224529be1340f"
    assert m.PAPER_SHA == "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
    assert m.BROKER_SHA == "3b433d6758c152d1a01166e0ae2fd08971e51303"


def test_exact_candidate_allowlist_cannot_smuggle_extra_files():
    m = load()
    changed = set(git("diff", "--name-only", BASE, "HEAD").splitlines())
    assert changed == m.ALLOWED_CHANGED
    assert len(changed) == 45
    assert "scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py" not in changed
    assert "scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py" not in changed


def test_exact_candidate_git_tree_2925_and_prior_release_2888():
    assert len(git("ls-tree", "-r", "--name-only", "HEAD").splitlines()) == 2925
    assert len(git("ls-tree", "-r", "--name-only", OLD).splitlines()) == 2888


@pytest.mark.parametrize("path", [
    "screener_v33/client.py",
    "scripts/spot_v4_bs_fresh_rotation_refresh_v1.py",
    "scripts/spot_v4_bs_pure_discovery_refresh_v1.py",
    "scripts/spot_v4_s8_native_subprocess_v1.py",
    "scripts/spot_v4_unified_market_context_v1.py",
    "scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py",
    "screener_v33/spot_v4/s8_public_market_uds_client_v1.py",
    "scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py",
    "scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py",
    "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
])
def test_p1_cannot_change_security_or_consumed_operator_git_blob(path):
    assert git("rev-parse", f"{OLD}:{path}") == git("rev-parse", f"HEAD:{path}")


def test_nonroot_preflight_denied_before_any_subprocess():
    m = load()
    with patch.object(m.os, "geteuid", return_value=994):
        with patch.object(m, "call", side_effect=AssertionError("NO_CALL")):
            with pytest.raises(RuntimeError, match="root_required"):
                m.preflight()


def test_draft_head_rejected_without_any_release_file_mutation():
    m = load()
    m.SOURCE_SHA = "f" * 40
    with patch.object(m.os, "geteuid", return_value=0):
        with patch.object(m, "call", side_effect=[
            SimpleNamespace(stdout="f" * 40 + "\n"),    # HEAD initial
            SimpleNamespace(stdout="commit\n"),        # cat-file
            SimpleNamespace(stdout="f" * 40 + "\n"),    # HEAD recheck
            SimpleNamespace(stdout="0" * 40 + "\n"),    # origin/main
        ]):
            with patch.object(m, "stage_release", side_effect=AssertionError("NEVER_STAGE")):
                with pytest.raises(RuntimeError, match="not_approved_merged_main_commit"):
                    m.preflight()


def test_dirty_git_checkout_rejected_before_release_paths():
    m = load()
    m.SOURCE_SHA = "f" * 40
    with patch.object(m.os, "geteuid", return_value=0):
        with patch.object(m, "call", side_effect=[
            SimpleNamespace(stdout="f" * 40 + "\n"),
            SimpleNamespace(stdout="commit\n"),
            SimpleNamespace(stdout="f" * 40 + "\n"),
            SimpleNamespace(stdout="f" * 40 + "\n"),
            SimpleNamespace(stdout=" M source.py\n"),
        ]):
            with pytest.raises(RuntimeError, match="dirty_checkout"):
                m.preflight()


@pytest.mark.parametrize("remote,remote_main,expected", [
    ("https://github.com/attacker/fake.git", "f" * 40, "untrusted_git_origin"),
    ("https://github.com/Shingiwoo/bottrade-spot.git", "0" * 40, "remote_main_not_exact_source"),
])
def test_forged_local_origin_main_does_not_authorize_root_stage(remote, remote_main, expected):
    m = load()
    m.SOURCE_SHA = "f" * 40
    values = [
        "f" * 40 + "\n",  # initial HEAD
        "commit\n",       # Git object
        "f" * 40 + "\n",  # repeated HEAD
        "f" * 40 + "\n",  # forged local origin/main
        "",                # clean checkout
        remote + "\n",    # canonical origin URL check
        remote_main + "\trefs/heads/main\n",  # actual GitHub main
    ]
    with patch.object(m.os, "geteuid", return_value=0):
        with patch.object(m, "call", side_effect=[
            SimpleNamespace(stdout=value) for value in values
        ]):
            with patch.object(m, "stage_release", side_effect=AssertionError("STAGE_MUST_NOT_RUN")):
                with pytest.raises(RuntimeError, match=expected):
                    m.preflight()


def test_invalid_commit_cli_never_creates_release(tmp_path, capsys):
    m = load()
    with patch("sys.argv", ["inert", "--source-sha", "main", "--repo-root", str(tmp_path)]):
        assert m.main() == 4
    assert "BLOCKED_INVALID_SOURCE_OR_REPO" in capsys.readouterr().out


def test_nonroot_cli_fails_without_stage(tmp_path, capsys):
    m = load()
    with patch("sys.argv", [
        "inert", "--source-sha", "e" * 40, "--repo-root", str(tmp_path),
    ]), patch.object(m.os, "geteuid", return_value=994):
        with patch.object(m, "stage_release", wraps=m.stage_release):
            assert m.main() == 4
    assert "BLOCKED_root_required" in capsys.readouterr().out


def test_operator_stages_inert_without_service_start_or_legacy_replay():
    source = SCRIPT.read_text()
    forbidden = (
        "systemctl\", \"start", "systemctl\", \"stop",
        "systemctl\", \"restart", "systemctl\", \"enable",
        "systemd-run", "--stage-receipts-only", "--run\"",
        "spot_v4_s8_phase78_bs_only_once_20261013.py\", \"--run",
    )
    for item in forbidden:
        assert item not in source
    assert "candidate_started" in source
    assert "paper_cutover" in source
    assert "be_live_change" in source
