"""S8R4G: no-write and fail-closed privileged source provenance tests."""
from __future__ import annotations

import contextlib
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_runtime_code_trust_boundary_readonly_v1.py"
spec = importlib.util.spec_from_file_location("s8r4g_trust_check", PATH)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


def _root_fixture(tmp: Path, *, writable: bool) -> None:
    (tmp / "scripts").mkdir(parents=True)
    (tmp / "screener_v33").mkdir(parents=True)
    for rel in audit.UNITS.values():
        p = tmp / rel
        p.write_text("print('read only fixture')\n")
        p.chmod(0o666 if writable else 0o444)
    (tmp / "screener_v33" / "child.py").write_text("x = True\n")


def test_root_service_nonroot_writable_entrypoint_blocks():
    with tempfile.TemporaryDirectory(prefix="s8r4g_") as d:
        p = Path(d)
        _root_fixture(p, writable=True)
        with patch.object(audit, "_service_user", return_value="root"), \
             patch.object(audit.os, "geteuid", return_value=994):
            r = audit.inspect(p)
    assert r["verdict"] == "BLOCKED_RUNTIME_CODE_TRUST_BOUNDARY_NO_DEPLOY"
    assert "ROOT_ENTRYPOINT_WRITABLE_BY_NONROOT_AUDITOR" in r["blockers"]
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert all(z["trust_boundary"] == "ROOT_EXECUTES_NONROOT_WRITABLE_SOURCE" for z in r["root_services"].values())


def test_readonly_entrypoint_does_not_clear_deployment():
    with tempfile.TemporaryDirectory(prefix="s8r4g_") as d:
        p = Path(d)
        _root_fixture(p, writable=False)
        with patch.object(audit, "_service_user", return_value="root"), \
             patch.object(audit.os, "geteuid", return_value=994):
            r = audit.inspect(p)
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert r["order_capability"] == "NOT_ATTESTED"
    assert "ROOT_ENTRYPOINT_WRITABLE_BY_NONROOT_AUDITOR" not in r["blockers"]


def test_root_auditor_access_never_considered_independent_permission_proof():
    with tempfile.TemporaryDirectory(prefix="s8r4g_") as d:
        p = Path(d)
        _root_fixture(p, writable=True)
        with patch.object(audit, "_service_user", return_value="root"), \
             patch.object(audit.os, "geteuid", return_value=0):
            r = audit.inspect(p)
    assert "NONROOT_AUDITOR_REQUIRED_FOR_WRITE_ACCESS_PROVENANCE" in r["blockers"]
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"


def test_nonroot_service_identity_unknown_fails_closed():
    with tempfile.TemporaryDirectory(prefix="s8r4g_") as d:
        p = Path(d)
        _root_fixture(p, writable=True)
        with patch.object(audit, "_service_user", return_value=None), \
             patch.object(audit.os, "geteuid", return_value=994):
            r = audit.inspect(p)
    assert "UNIT_SERVICE_IDENTITY_NOT_VERIFIED" in r["blockers"]


def test_missing_source_scope_fails_closed():
    with tempfile.TemporaryDirectory(prefix="s8r4g_") as d:
        p = Path(d)
        with patch.object(audit, "_service_user", return_value="root"), \
             patch.object(audit.os, "geteuid", return_value=994):
            r = audit.inspect(p)
    assert "SOURCE_SCOPE_INCOMPLETE" in r["blockers"]


def test_audit_does_not_write_fixture_files():
    with tempfile.TemporaryDirectory(prefix="s8r4g_") as d:
        p = Path(d)
        _root_fixture(p, writable=True)
        before = {
            str(f.relative_to(p)): (f.stat().st_mtime_ns, f.read_bytes())
            for f in p.rglob("*.py")
        }
        with patch.object(audit, "_service_user", return_value="root"), \
             patch.object(audit.os, "geteuid", return_value=994):
            r = audit.inspect(p)
        after = {
            str(f.relative_to(p)): (f.stat().st_mtime_ns, f.read_bytes())
            for f in p.rglob("*.py")
        }
    assert before == after
    assert r["mutates_runtime"] is False
    assert r["calls_exchange"] is False
    assert r["modifies_permissions"] is False


def test_main_exit_four_even_when_all_files_safe():
    with tempfile.TemporaryDirectory(prefix="s8r4g_") as d:
        p = Path(d)
        _root_fixture(p, writable=False)
        with patch.object(audit, "_service_user", return_value="root"), \
             patch.object(audit.os, "geteuid", return_value=994), \
             patch.object(sys, "argv", ["trust-audit", "--app-root", str(p)]), \
             contextlib.redirect_stdout(StringIO()) as output:
            rc = audit.main()
    assert rc == 4
    j = json.loads(output.getvalue())
    assert j["deployment_acceptance"] == "NOT_AUTHORIZED"


def test_source_contains_no_mutation_runners():
    t = PATH.read_text()
    for marker in ("os.chmod(", "os.chown(", "subprocess.Popen(", "systemctl restart",
                   "systemctl stop", "requests.post(", "os.system("):
        assert marker not in t


def test_root_service_readonly_file_still_replaceable_via_writable_parent():
    with tempfile.TemporaryDirectory(prefix="s8r4g_parent_") as d:
        p=Path(d)
        _root_fixture(p,writable=False)
        with patch.object(audit,"_service_user",return_value="root"), \
             patch.object(audit.os,"geteuid",return_value=os.geteuid()):
            result=audit.inspect(p)
    assert result["deployment_acceptance"]=="NOT_AUTHORIZED"
    assert "ROOT_ENTRYPOINT_WRITABLE_BY_NONROOT_AUDITOR" not in result["blockers"]
    assert "ROOT_ENTRYPOINT_REPLACEABLE_THROUGH_NONROOT_WRITABLE_PARENT" in result["blockers"]
    assert all(unit["entrypoint_metadata"]["parent_replaceable_by_auditor"] is True
               for unit in result["root_services"].values())


def test_readonly_parent_disallows_replacement_without_clearing_live_gate():
    with tempfile.TemporaryDirectory(prefix="s8r4g_parent_") as d:
        p=Path(d)
        _root_fixture(p,writable=False)
        scripts=p/"scripts"
        scripts.chmod(0o555)
        try:
            with patch.object(audit,"_service_user",return_value="root"), \
                 patch.object(audit.os,"geteuid",return_value=os.geteuid()):
                result=audit.inspect(p)
        finally:
            scripts.chmod(0o755)
    assert "ROOT_ENTRYPOINT_REPLACEABLE_THROUGH_NONROOT_WRITABLE_PARENT" not in result["blockers"]
    assert result["deployment_acceptance"]=="NOT_AUTHORIZED"
    assert result["order_capability"]=="NOT_ATTESTED"
