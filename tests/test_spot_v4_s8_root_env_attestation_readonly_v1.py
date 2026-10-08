"""S8R-4B isolated tests; no privileged actions or secret publication."""
from __future__ import annotations

import contextlib
from io import StringIO
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_root_env_attestation_readonly_v1.py"
spec = importlib.util.spec_from_file_location("s8r4b_root_attest", SCRIPT)
attest = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = attest
spec.loader.exec_module(attest)


def _fields(path: Path, extra: str = "") -> dict[str, str]:
    return {
        "LoadState": "loaded", "User": "root",
        "WorkingDirectory": attest.APP,
        "ExecStart": "{ path=/usr/bin/python3 }",
        "Environment": extra, "EnvironmentFiles": str(path),
        "UnsetEnvironment": "", "PassEnvironment": "",
    }


def _env() -> str:
    return "".join(f"{k}={v}\n" for k,v in attest.SIGNAL.items())


def test_nonroot_is_blocked_with_no_files_read():
    with patch.object(attest.os, "geteuid", return_value=994), \
         patch.object(attest, "_exec_show", side_effect=AssertionError("never read env")):
        result = attest.inspect()
    assert result["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert result["verdict"] == "BLOCKED_ROOT_READ_ONLY_ATTESTATION_REQUIRED"


def test_matching_per_service_environment_not_deploy_authority():
    with tempfile.TemporaryDirectory(prefix="s8r4b_test_") as d:
        p = Path(d) / "root-config.env"
        p.write_text(_env() + "PRIVATE_API_KEY=DO_NOT_PRINT_PRIVATE_TOKEN\n")
        with patch.object(attest, "_exec_show", return_value=(_fields(p), True)):
            row = attest.attest_unit("test.service", attest.SIGNAL)
    assert row["unit_result"].startswith("DECLARED_ENV_MATCH")
    assert row["environment_files_complete"] is True
    assert all(x == "MATCH" for x in row["key_checks"].values())
    assert "DO_NOT_PRINT_PRIVATE_TOKEN" not in json.dumps(row)


def test_unreadable_env_prevents_positive_result():
    with patch.object(attest, "_exec_show", return_value=(_fields(Path("/root/no-such-spot-env-file-S8R4B.env")), True)):
        row = attest.attest_unit("test.service", attest.SIGNAL)
    assert row["unit_result"] == "BLOCKED_UNVERIFIED"
    assert row["environment_files_complete"] is False


def test_unsafe_live_setting_fails_closed():
    with tempfile.TemporaryDirectory(prefix="s8r4b_test_") as d:
        path=Path(d)/"env"
        path.write_text(_env().replace("LIVE_TRADING=false","LIVE_TRADING=true"))
        with patch.object(attest,"_exec_show",return_value=(_fields(path),True)):
            row=attest.attest_unit("service",attest.SIGNAL)
    assert row["key_checks"]["LIVE_TRADING"]=="UNVERIFIED_OR_MISMATCH"
    assert row["unit_result"]=="BLOCKED_UNVERIFIED"


def test_per_unit_environment_not_combined():
    with tempfile.TemporaryDirectory(prefix="s8r4b_test_") as d:
        root=Path(d)
        primary=root/"bs.env";secondary=root/"signal.env"
        primary.write_text("PAPER_TRADING=true\nLIVE_TRADING=false\nBLOCK_LIVE_ORDER=true\nPYTHONPATH="+attest.APP+"\n")
        secondary.write_text(_env().replace("BLOCK_LIVE_ORDER=true\n",""))
        def mock(unit):
            return (_fields(primary if "unified" in unit else secondary),True)
        with patch.object(attest,"_exec_show",side_effect=mock):
            bs=attest.attest_unit("spot-v4-unified-bs-v1.service",attest.SAFE)
            signal=attest.attest_unit("spot-v4-canonical-signal-dev-paper-v1.service",attest.SIGNAL)
    assert bs["unit_result"].startswith("DECLARED_ENV_MATCH")
    assert signal["unit_result"]=="BLOCKED_UNVERIFIED"
    assert signal["key_checks"]["BLOCK_LIVE_ORDER"]=="UNVERIFIED_OR_MISMATCH"


def test_unset_and_passenv_fail_closed():
    with tempfile.TemporaryDirectory(prefix="s8r4b_test_") as d:
        p=Path(d)/"env";p.write_text(_env())
        fields=_fields(p);fields["UnsetEnvironment"]="LIVE_TRADING"
        with patch.object(attest,"_exec_show",return_value=(fields,True)):
            row=attest.attest_unit("test",attest.SIGNAL)
        assert row["key_checks"]["LIVE_TRADING"]=="UNVERIFIED_OR_MISMATCH"
        fields["UnsetEnvironment"]="";fields["PassEnvironment"]="LIVE_TRADING"
        with patch.object(attest,"_exec_show",return_value=(fields,True)):
            row=attest.attest_unit("test",attest.SIGNAL)
        assert row["unit_result"]=="BLOCKED_UNVERIFIED"


def test_malformed_environment_file_syntax_fails_closed():
    f={"LoadState":"loaded","User":"root","WorkingDirectory":attest.APP,
       "ExecStart":"python", "EnvironmentFiles":"^BAD-PATH$", "Environment":""}
    with patch.object(attest,"_exec_show",return_value=(f,True)):
        result=attest.attest_unit("test",attest.SIGNAL)
    assert result["unit_result"]=="BLOCKED_UNVERIFIED"


def test_main_never_exit_zero_even_when_attested():
    result={"verdict":"DECLARED_ENV_MATCH_NOT_RUNTIME_ACCEPTANCE",
            "deployment_acceptance":"NOT_AUTHORIZED",
            "units":[]}
    with patch.object(attest,"inspect",return_value=result), \
         contextlib.redirect_stdout(StringIO()) as output:
        code=attest.main()
    assert code == 4
    assert json.loads(output.getvalue())["deployment_acceptance"]=="NOT_AUTHORIZED"
