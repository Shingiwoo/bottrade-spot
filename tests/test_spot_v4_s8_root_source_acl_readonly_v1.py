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
