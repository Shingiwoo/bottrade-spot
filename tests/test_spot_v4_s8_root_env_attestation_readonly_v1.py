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


# S8R-4D: real systemctl show emits multiple EnvironmentFiles= lines.
# Never collapse these lines into a dict's final occurrence.
def test_systemctl_show_repeated_environmentfiles_are_preserved():
    from types import SimpleNamespace
    output = (
        "LoadState=loaded\n"
        "User=root\n"
        "EnvironmentFiles=/tmp/first.env (ignore_errors=yes)\n"
        "EnvironmentFiles=/tmp/second.env (ignore_errors=yes)\n"
        "Environment=PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/app\n"
        "Environment=SPOT_V4_FAST_STRENGTH_FIRST_MODE=PAPER_ENFORCE\n"
        "WorkingDirectory=" + attest.APP + "\n"
        "ExecStart={ path=/usr/bin/python3 }\n"
    )
    with patch.object(attest.subprocess, "run", return_value=SimpleNamespace(
        returncode=0, stdout=output, stderr=""
    )):
        fields, good = attest._exec_show("dummy.service")
    assert good is True
    paths, syntax_ok = attest._parse_files(fields["EnvironmentFiles"])
    assert syntax_ok is True
    assert [p.name for p in paths] == ["first.env", "second.env"]
    assert "SPOT_V4_FAST_STRENGTH_FIRST_MODE=PAPER_ENFORCE" in fields["Environment"]


def test_repeated_envfiles_preserve_earlier_settings_and_no_secret_leak():
    from types import SimpleNamespace
    with tempfile.TemporaryDirectory(prefix="s8r4d_env_") as d:
        a = Path(d)/"app.env"
        b = Path(d)/"root.env"
        a.write_text(_env() + "PRIVATE_API_KEY=NEVER_EXPOSE_THIS_SECRET\n")
        b.write_text("# last file intentionally lacks these keys\n")
        output = (
            "LoadState=loaded\n"
            "User=root\n"
            f"WorkingDirectory={attest.APP}\n"
            "ExecStart={ path=/usr/bin/python3 }\n"
            f"EnvironmentFiles={a} (ignore_errors=yes)\n"
            f"EnvironmentFiles={b} (ignore_errors=yes)\n"
        )
        with patch.object(attest.subprocess, "run", return_value=SimpleNamespace(
            returncode=0, stdout=output, stderr=""
        )):
            unit = attest.attest_unit("test.service", attest.SIGNAL)
    assert unit["environment_files_complete"] is True
    assert unit["declared_environment_file_count"] == 2
    assert all(value == "MATCH" for value in unit["key_checks"].values())
    assert all(value == "DECLARED" for value in unit["key_presence"].values())
    assert "NEVER_EXPOSE_THIS_SECRET" not in json.dumps(unit)
    assert unit["unit_result"].startswith("DECLARED_ENV_MATCH")


def test_repeated_envfiles_later_unsafe_override_blocks():
    from types import SimpleNamespace
    with tempfile.TemporaryDirectory(prefix="s8r4d_env_") as d:
        a = Path(d)/"app.env"
        b = Path(d)/"override.env"
        a.write_text(_env())
        b.write_text("LIVE_TRADING=true\n")
        output = (
            "LoadState=loaded\nUser=root\n"
            f"WorkingDirectory={attest.APP}\n"
            "ExecStart={ path=/usr/bin/python3 }\n"
            f"EnvironmentFiles={a} (ignore_errors=yes)\n"
            f"EnvironmentFiles={b} (ignore_errors=yes)\n"
        )
        with patch.object(attest.subprocess, "run", return_value=SimpleNamespace(
            returncode=0, stdout=output, stderr=""
        )):
            unit = attest.attest_unit("test.service", attest.SIGNAL)
    assert unit["key_checks"]["LIVE_TRADING"] == "UNVERIFIED_OR_MISMATCH"
    assert unit["key_presence"]["LIVE_TRADING"] == "DECLARED"
    assert unit["unit_result"] == "BLOCKED_UNVERIFIED"


def test_missing_key_is_reported_without_value():
    with tempfile.TemporaryDirectory(prefix="s8r4d_env_") as d:
        p = Path(d)/"partial.env"
        p.write_text("PYTHONPATH=" + attest.APP + "\n")
        with patch.object(attest, "_exec_show", return_value=(_fields(p), True)):
            unit = attest.attest_unit("test.service", attest.SIGNAL)
    assert unit["key_presence"]["LIVE_TRADING"] == "NOT_DECLARED"
    assert unit["key_checks"]["LIVE_TRADING"] == "UNVERIFIED_OR_MISMATCH"
    assert unit["unit_result"] == "BLOCKED_UNVERIFIED"


def test_s8r4e_service_contract_scoped_to_consumed_environment():
    assert attest.EXPECT["spot-v4-unified-bs-v1.service"] == {
        "PYTHONPATH": attest.APP
    }
    signal = attest.EXPECT["spot-v4-canonical-signal-dev-paper-v1.service"]
    assert len(signal) == 5
    assert signal["SPOT_V4_FAST_STRENGTH_FIRST_MODE"] == "PAPER_ENFORCE"
    assert not set(attest.LEGACY_WRAPPER_ONLY_FLAGS) & set(signal)
    assert not set(attest.LEGACY_WRAPPER_ONLY_FLAGS) & set(attest.EXPECT["spot-v4-unified-bs-v1.service"])
    # Existing stricter legacy test fixtures still provide fail-closed checks.
    assert all(k in attest.SAFE for k in attest.LEGACY_WRAPPER_ONLY_FLAGS)


def test_s8r4e_operator_root_receipt_reinterpreted_without_fake_live_safety():
    from unittest.mock import patch
    with tempfile.TemporaryDirectory(prefix="s8r4e_receipt_") as d:
        directory = Path(d)
        bs_env = directory / "bs.env"
        bs_env.write_text("PYTHONPATH=" + attest.APP + "\n")
        signal_env = directory / "signal.env"
        signal_env.write_text("".join(
            f"{k}={v}\n" for k,v in attest.EXPECT[
                "spot-v4-canonical-signal-dev-paper-v1.service"
            ].items()))
        def mocked_exec_show(unit):
            path = bs_env if "unified-bs" in unit else signal_env
            return _fields(path), True
        with patch.object(attest, "_exec_show", side_effect=mocked_exec_show), \
             patch.object(attest.os, "geteuid", return_value=0):
            report = attest.inspect()
    assert report["verdict"] == "DECLARED_ENTRYPOINT_ENV_MATCH_NOT_RUNTIME_OR_ORDER_ACCEPTANCE"
    assert report["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert report["exchange_live_order_capability"] == "NOT_ATTESTED"
    assert report["downstream_subprocess_order_capability"] == "NOT_ATTESTED"
    assert report["legacy_wrapper_flags_not_entrypoint_requirements"] == [
        "PAPER_TRADING", "LIVE_TRADING", "BLOCK_LIVE_ORDER"
    ]
    assert all(u["exchange_live_order_capability"] == "NOT_ATTESTED" for u in report["units"])


def test_s8r4e_missing_actual_fast_flag_remains_blocked():
    with tempfile.TemporaryDirectory(prefix="s8r4e_partial_") as d:
        env = Path(d) / "signal.env"
        expected = attest.EXPECT["spot-v4-canonical-signal-dev-paper-v1.service"]
        env.write_text("".join(f"{k}={v}\n" for k,v in expected.items()
                               if k != "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING"))
        with patch.object(attest, "_exec_show", return_value=(_fields(env), True)):
            unit = attest.attest_unit("spot-v4-canonical-signal-dev-paper-v1.service", expected)
    assert unit["unit_result"] == "BLOCKED_UNVERIFIED"
    assert unit["key_presence"]["SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING"] == "NOT_DECLARED"


def test_s8r4e_root_attestation_remains_nonzero_even_with_scoped_flags():
    report = {
        "verdict": "DECLARED_ENTRYPOINT_ENV_MATCH_NOT_RUNTIME_OR_ORDER_ACCEPTANCE",
        "deployment_acceptance": "NOT_AUTHORIZED",
        "exchange_live_order_capability": "NOT_ATTESTED"
    }
    with patch.object(attest, "inspect", return_value=report), \
         contextlib.redirect_stdout(StringIO()) as output:
        status = attest.main()
    assert status == 4
    assert json.loads(output.getvalue())["deployment_acceptance"] == "NOT_AUTHORIZED"
