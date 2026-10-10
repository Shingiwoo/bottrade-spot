"""S8R-4H preflight: Linux ACL mask, source trust and no-deploy tests."""
from __future__ import annotations

from io import StringIO
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

FILE = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_root_source_acl_readonly_v1.py"
spec = importlib.util.spec_from_file_location("s8_acl", FILE)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


def _fixture(tmp: Path):
    (tmp / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp / "screener_v33" / "spot_v4").mkdir(parents=True, exist_ok=True)
    for rel in audit.ENTRYPOINTS.values():
        p = tmp / rel
        p.write_text("print('fixture only')\n")
    (tmp / "screener_v33" / "client.py").write_text("NO_ORDER = True\n")


def _getfacl_result(raw: str):
    return SimpleNamespace(returncode=0, stdout=raw, stderr="")


def test_acl_effective_mask_readonly_not_misclassified():
    raw = (
        "user::rwx\n"
        "user:sentinelx:rwx\t#effective:r-x\n"
        "group::r-x\n"
        "mask::r-x\n"
        "other::r-x\n"
    )
    with patch.object(audit.subprocess, "run", return_value=_getfacl_result(raw)):
        info, ok = audit._getfacl(Path("/tmp/sample"))
    assert ok
    assert info["acl_status"] == "READ"
    assert info["named_acl_users"] == ["sentinelx"]
    assert info["named_effective_writers"] == []


def test_acl_effective_named_write_and_default_named_acl_block():
    raw = (
        "user::rwx\n"
        "user:sentinelx:rwx\n"
        "user:svpsa-agent:rwx\t#effective:rwx\n"
        "default:user:sentinelx:rwx\n"
    )
    with patch.object(audit.subprocess, "run", return_value=_getfacl_result(raw)):
        result, ok = audit._getfacl(Path("/tmp/sample"))
    assert ok
    assert result["has_nonroot_acl_write"]
    assert result["has_default_named_acl"]
    assert result["named_effective_writers"] == ["sentinelx", "svpsa-agent"]


def test_acl_command_unavailable_is_fail_closed():
    with patch.object(audit.subprocess, "run", side_effect=FileNotFoundError()):
        result, ok = audit._getfacl(Path("/tmp/sample"))
    assert not ok
    assert result["acl_status"] == "UNAVAILABLE"


def test_current_paths_report_no_deploy_if_writable():
    with tempfile.TemporaryDirectory(prefix="s8r4h_") as d:
        root = Path(d)
        _fixture(root)
        with patch.object(audit, "_unit", return_value={
            "LoadState": "loaded", "User": "root", "ProtectSystem": "no",
        }), patch.object(audit.os, "geteuid", return_value=994):
            report = audit.inspect(root)
    assert report["verdict"] == "BLOCKED_NO_DEPLOY_ACL_AND_SOURCE_TRUST"
    assert "SYSTEMD_STRICT_FILESYSTEM_ISOLATION_NOT_VERIFIED" in report["blockers"]
    assert "CODE_AND_PARENT_ACL_TRUST_NOT_SATISFIED" in report["blockers"]
    assert report["deploy_approved"] is False


def test_root_operator_is_not_valid_nonroot_write_auditor():
    with tempfile.TemporaryDirectory(prefix="s8r4h_") as d:
        root = Path(d)
        _fixture(root)
        with patch.object(audit, "_unit", return_value={
            "LoadState": "loaded", "User": "root", "ProtectSystem": "strict",
        }), patch.object(audit.os, "geteuid", return_value=0):
            report = audit.inspect(root)
    assert "NONROOT_AUDITOR_REQUIRED" in report["blockers"]


def test_unknown_systemd_identity_is_not_safe():
    with tempfile.TemporaryDirectory(prefix="s8r4h_") as d:
        root = Path(d)
        _fixture(root)
        with patch.object(audit, "_unit", return_value={}):
            report = audit.inspect(root)
    assert "SERVICE_IDENTITY_UNVERIFIED" in report["blockers"]


def test_path_inspection_cannot_modify_files():
    with tempfile.TemporaryDirectory(prefix="s8r4h_") as d:
        root = Path(d)
        _fixture(root)
        before = {
            str(p.relative_to(root)): (p.stat().st_mtime_ns, p.read_bytes())
            for p in root.rglob("*.py")
        }
        with patch.object(audit, "_unit", return_value={}):
            report = audit.inspect(root)
        after = {
            str(p.relative_to(root)): (p.stat().st_mtime_ns, p.read_bytes())
            for p in root.rglob("*.py")
        }
    assert before == after
    assert not report["calls_exchange"]
    assert not report["modifies_runtime"]
    assert not report["modifies_acl"]


def test_cli_returns_four_and_never_deploy():
    with tempfile.TemporaryDirectory(prefix="s8r4h_") as d:
        root = Path(d)
        _fixture(root)
        with patch.object(sys, "argv", ["acl-audit", "--app-root", str(root)]), \
             contextlib.redirect_stdout(StringIO()) as out:
            rc = audit.main()
        report = json.loads(out.getvalue())
    assert rc == 4
    assert report["deploy_approved"] is False
    assert report["release_stage"] == "DESIGN_ONLY_NOT_INSTALLED"


def test_nested_import_directory_write_replace_detected():
    with tempfile.TemporaryDirectory(prefix="s8_acl_nested_") as d:
        root = Path(d)
        _fixture(root)
        nested = root / "scripts" / "private" / "deep"
        nested.mkdir(parents=True)
        (nested / "entry.py").write_text("SAFE_TEST_ONLY = 1\n")
        with patch.object(audit, "_unit", return_value={
            "LoadState": "loaded", "User": "root", "ProtectSystem": "strict"
        }):
            report = audit.inspect(root)
    assert "TRANSITIVE_IMPORT_TREE_ACL_OR_REPLACE_TRUST_NOT_SATISFIED" in report["blockers"]
    scan = report["transitive_import_tree"]
    assert scan["counts"]["inspected_directories"] >= 5
    assert scan["counts"]["inspected_import_targets"] >= 4
    assert "scripts/private/deep" in scan["unsafe_examples_relative"]
    assert scan["source_import_tree_trusted"] is False
    assert "INTERPRETER_SITE_PACKAGES_AND_TRANSITIVE_IMPORTS_NOT_ATTESTED" in report["blockers"]


def test_symlink_nested_python_directory_is_not_followed_or_treated_safe():
    with tempfile.TemporaryDirectory(prefix="s8_acl_link_") as d:
        root = Path(d)
        _fixture(root)
        external = root / "outside_import"
        external.mkdir()
        (external / "injected.py").write_text("TEST_ONLY = True\n")
        (root / "scripts" / "hijack").symlink_to(external, target_is_directory=True)
        result = audit._import_tree_trust(root, os.geteuid())
        assert result["source_import_tree_trusted"] is False
        assert "scripts/hijack" in result["unsafe_examples_relative"]
        assert "scripts/hijack/injected.py" not in result["unsafe_examples_relative"]


def test_named_acl_nonroot_write_on_nested_root_owned_file_fail_closed():
    with tempfile.TemporaryDirectory(prefix="s8_acl_named_") as d:
        root = Path(d)
        _fixture(root)
        child = root / "screener_v33" / "spot_v4" / "danger.py"
        child.write_text("TEST = True\n")
        def mocked(p, uid):
            return {
                "status": "READ", "owner_uid": 0, "is_symlink": False,
                "resolved_path_matches": True, "effective_auditor_write": False,
                "parent_replaceable": False, "group_or_other_write": False,
                "acl": {"acl_status": "READ", "has_nonroot_acl_write": p == child,
                        "has_default_named_acl": False},
            }
        with patch.object(audit, "_metadata", side_effect=mocked):
            result = audit._import_tree_trust(root, 994)
        assert result["counts"]["unsafe_or_unverified_import_paths"] == 1
        assert result["unsafe_examples_relative"] == ["screener_v33/spot_v4/danger.py"]
        assert result["source_import_tree_trusted"] is False


def test_parent_replaceable_even_for_readonly_root_owned_nested_module():
    with tempfile.TemporaryDirectory(prefix="s8_acl_replace_") as d:
        root = Path(d)
        _fixture(root)
        child = root / "screener_v33" / "spot_v4" / "module.py"
        child.write_text("TEST = True\n")
        def mocked(p, uid):
            return {
                "status": "READ", "owner_uid": 0, "is_symlink": False,
                "resolved_path_matches": True, "effective_auditor_write": False,
                "parent_replaceable": p == child, "group_or_other_write": False,
                "acl": {"acl_status": "READ", "has_nonroot_acl_write": False,
                        "has_default_named_acl": False},
            }
        with patch.object(audit, "_metadata", side_effect=mocked):
            result = audit._import_tree_trust(root, 994)
        assert not result["source_import_tree_trusted"]
        assert result["unsafe_examples_relative"] == ["screener_v33/spot_v4/module.py"]


def test_python_bytecode_and_native_extension_and_pth_are_scanned():
    with tempfile.TemporaryDirectory(prefix="s8_acl_native_") as d:
        root = Path(d)
        _fixture(root)
        for name in ("legacy.pyc", "hook.pth", "unsafe.so", "run.sh"):
            (root / "scripts" / name).write_bytes(b"test-only")
        result = audit._import_tree_trust(root, os.geteuid())
        for name in ("legacy.pyc", "hook.pth", "unsafe.so", "run.sh"):
            assert "scripts/" + name in result["unsafe_examples_relative"]
        assert result["counts"]["inspected_import_targets"] >= 7
        assert result["interpreter_and_site_packages_attested"] is False


def test_declared_app_symlink_cannot_disappear_under_resolve():
    with tempfile.TemporaryDirectory(prefix="s8_acl_rootlink_") as d:
        outer = Path(d)
        root = outer / "actual_app"
        root.mkdir()
        _fixture(root)
        alias = outer / "mutable_app_alias"
        alias.symlink_to(root, target_is_directory=True)
        with patch.object(audit, "_unit", return_value={
            "LoadState": "loaded", "User": "root", "ProtectSystem": "strict"
        }):
            report = audit.inspect(alias)
        assert report["declared_app_path_symlink_detected"] is True
        assert "DECLARED_RUNTIME_APP_PATH_CONTAINS_SYMLINK" in report["blockers"]
        assert not report["deploy_approved"]


def test_clean_import_tree_mock_can_be_source_trusted_but_never_deploy_ready():
    with tempfile.TemporaryDirectory(prefix="s8_acl_clean_") as d:
        root = Path(d)
        _fixture(root)
        def root_owned_readonly(path, uid):
            return {
                "status": "READ", "owner_uid": 0, "is_symlink": False,
                "resolved_path_matches": True, "effective_auditor_write": False,
                "parent_replaceable": False, "group_or_other_write": False,
                "acl": {"acl_status": "READ", "has_nonroot_acl_write": False,
                        "has_default_named_acl": False},
            }
        with patch.object(audit, "_metadata", side_effect=root_owned_readonly):
            scanned = audit._import_tree_trust(root, 994)
        assert scanned["source_import_tree_trusted"] is True
        assert scanned["counts"].get("unsafe_or_unverified_import_paths", 0) == 0
        # Source ACL proof is only one component: it cannot attest that
        # Python interpreter, site-packages or upstream imports are trusted.
        assert scanned["interpreter_and_site_packages_attested"] is False
