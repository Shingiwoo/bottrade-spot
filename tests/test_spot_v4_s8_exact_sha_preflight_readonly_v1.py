"""S8R-4 no-deploy preflight: isolated standard-library tests only."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

PROBE_PATH = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py"
spec = importlib.util.spec_from_file_location("s8_exact_sha_preflight", PROBE_PATH)
probe = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = probe
spec.loader.exec_module(probe)


def test_ten_exact_source_components_are_explicit():
    assert len(probe.MODULES) == 10
    assert len(set(probe.MODULES)) == 10
    assert "scripts/spot_v4_canonical_signal_dev_paper_v1.py" in probe.MODULES
    assert "screener_v33/spot_v4/sonar_generation_request_v1.py" in probe.MODULES


def test_exact_parity_reports_missing_and_mismatch():
    with tempfile.TemporaryDirectory(prefix="s8r4_test_") as d:
        app = Path(d) / "app"
        (app / probe.MODULES[0]).parent.mkdir(parents=True)
        (app / probe.MODULES[0]).write_text("read only fixture")
        def git_response(*argv):
            if "rev-parse" in argv:
                return True, "a"*40
            if "hash-object" in argv:
                return True, "b"*40
            raise AssertionError(argv)
        with patch.object(probe, "_run", side_effect=git_response):
            values = probe._parity(Path(d), app, probe.MERGED_S8_SHA)
        assert values[probe.MODULES[0]] == "MISMATCH_OR_UNVERIFIABLE"
        assert values[probe.MODULES[1]] == "RUNTIME_NOT_PRESENT_OR_INACCESSIBLE"


def test_secret_env_values_are_not_leaked():
    with tempfile.TemporaryDirectory(prefix="s8r4_env_") as d:
        env = Path(d) / "only.env"
        env.write_text(
            "SPOT_V4_FAST_STRENGTH_FIRST_MODE=PAPER_ENFORCE\n"
            "PAPER_TRADING=true\nLIVE_TRADING=false\nBLOCK_LIVE_ORDER=true\n"
            "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE=true\n"
            "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING=true\n"
            "SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS=120\n"
            "PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/app\n"
            "SECRET_API_KEY=DO_NOT_PRINT_ME\n"
        )
        with patch.object(probe, "_unit_metadata", return_value=({}, f"EnvironmentFile={env}\n")):
            report = probe._effective_config()
        assert report["_environment_files_complete"] == "READABLE"
        assert all(report[k] == "MATCH" for k in probe.EXPECTED_ENV)
        assert "DO_NOT_PRINT_ME" not in str(report)
        assert "SECRET_API_KEY" not in str(report)


def test_unreadable_root_env_is_fail_closed():
    with patch.object(probe, "_unit_metadata", return_value=({}, "EnvironmentFile=/root/unreadable_S8R4_test.env")):
        report = probe._effective_config()
    assert report["_environment_files_complete"] == "UNVERIFIED_ACCESS"
    assert "LIVE_TRADING" not in report


def test_false_env_rejected():
    with tempfile.TemporaryDirectory(prefix="s8r4_env_") as d:
        env = Path(d) / "unsafe.env"
        env.write_text("LIVE_TRADING=true\nBLOCK_LIVE_ORDER=false\n")
        with patch.object(probe, "_unit_metadata", return_value=({}, f"EnvironmentFile={env}")):
            report = probe._effective_config()
    assert "LIVE_TRADING" not in report
    assert "BLOCK_LIVE_ORDER" not in report


def test_inspect_always_blocks_even_if_simulated_inputs_pass():
    def mocked_run(*args):
        if "cat-file" in args: return True, "commit"
        return True, ""
    valid_units = ({"readable": True, "loaded": True, "active": True,
                    "workdir_matches": True, "user_is_root": True}, "")
    with patch.object(probe, "_run", side_effect=mocked_run), \
         patch.object(probe, "_parity", return_value={item: "MATCH" for item in probe.MODULES}), \
         patch.object(probe, "_unit_metadata", return_value=valid_units), \
         patch.object(probe, "_effective_config", return_value={
             **{k: "MATCH" for k in probe.EXPECTED_ENV}, "_environment_files_complete": "READABLE",
         }), \
         patch.object(probe.shutil, "disk_usage", return_value=type("Disk", (), {"free": 100*(1024**3)})()):
        report = probe.inspect()
    assert report["verdict"] == "BLOCKED_NO_DEPLOY"
    assert report["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert report["mutates_production"] is False
    assert "NATURAL_ACTIONABLE_REQUEST_CONSUMED_NOT_ATTESTED" in report["blockers"]


def test_cli_exit_never_zero_and_no_secret_output():
    report = {"verdict": "BLOCKED_NO_DEPLOY", "deployment_acceptance": "NOT_AUTHORIZED",
              "mutates_production": False}
    with patch.object(probe, "inspect", return_value=report), \
         patch.object(sys, "argv", ["safe-preflight"]), contextlib.redirect_stdout(io.StringIO()) as output:
        code = probe.main()
    assert code == 4
    assert json.loads(output.getvalue())["deployment_acceptance"] == "NOT_AUTHORIZED"


def test_bad_inputs_still_exit_4():
    with patch.object(probe, "inspect", side_effect=PermissionError("BLOCKED")), \
         patch.object(sys, "argv", ["safe-preflight"]), contextlib.redirect_stdout(io.StringIO()) as output:
        code = probe.main()
    assert code == 4
    assert json.loads(output.getvalue())["blockers"] == ["PREFLIGHT_ERROR:PermissionError"]


def test_script_has_no_stateful_entrypoints():
    source = PROBE_PATH.read_text()
    for unsafe in ("os.system(", "subprocess.Popen(", "systemctl stop",
                   "systemctl restart", "send_telegram(", "run_cycle(", "place_order("):
        assert unsafe not in source


def test_s8r4e_preflight_does_not_claim_order_safety_from_env_hint():
    assert "LIVE_TRADING" not in probe.EXPECTED_ENV
    assert "PAPER_TRADING" not in probe.EXPECTED_ENV
    assert "BLOCK_LIVE_ORDER" not in probe.EXPECTED_ENV
    with patch.object(probe, "_run", return_value=(True, "commit")), \
         patch.object(probe, "_parity", return_value={p: "MATCH" for p in probe.MODULES}), \
         patch.object(probe, "_unit_metadata", return_value=({
             "loaded": True, "active": True,
             "readable": True, "workdir_matches": True,
             "user_is_root": True
         }, "")), \
         patch.object(probe, "_effective_config", return_value={
             **{k: "MATCH" for k in probe.EXPECTED_ENV},
             "_environment_files_complete": "READABLE"
         }):
        report = probe.inspect()
    assert report["verdict"] == "BLOCKED_NO_DEPLOY"
    assert report["live_order_capability"] == "NOT_ATTESTED"
    assert report["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert "PER_SERVICE_ROOT_ENV_ATTESTATION_NOT_PROVEN" in report["blockers"]
