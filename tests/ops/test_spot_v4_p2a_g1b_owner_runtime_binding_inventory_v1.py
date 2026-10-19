"""No-network, no-production-write G1B original owner/runtime binding audit tests."""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from scripts.ops.spot_v4_p2a_g1b_owner_runtime_binding_inventory_v1 import (
    APP, CLIENT, EXTERNAL_CHILD, MODEL, OWNER_ENTRY,
    evaluate, inspect_owner, safe_read, save_receipt, digest,
)


def unified_fixture():
    return b"""
import subprocess, sys, os
from pathlib import Path
def original(root):
    script=root / 'scripts' / 'spot_v4_final_qualification_v1.py'
    p=subprocess.run([sys.executable,str(script)],check=False)
    return p.returncode
"""


def signal_fixture():
    return (
        b"import sys, subprocess, os\n"
        b"APP_ROOT = Path('/home/coin_screener_v4_0_0_rc1_1/app')\n"
        b"def main():\n"
        b"    env=dict(os.environ)\n"
        b"    x=subprocess.run([sys.executable,'spot_v4_micro_sonar_observer_v1.py'],env=env,cwd='/x')\n"
    )


def sample_names():
    return {"scripts/spot_v4_final_qualification_v1.py", *OWNER_ENTRY.values()}


def test_unified_child_uses_inherited_environment_when_no_explicit_env():
    f=inspect_owner(unified_fixture(),OWNER_ENTRY["ORIGINAL_UNIFIED_BS"],sample_names())
    assert f["static_subprocess_callsite_count"]==1
    assert f["implicit_inherited_environment_callsites"]==1
    assert f["explicit_env_callsites"]==0
    assert f["referenced_spot_script_names_not_in_staged_script_tree"]==[]
    assert f["absolute_original_root_embedded"] is False
    assert f["coverage"].endswith("NOT_EXECUTED")


def test_signal_absolute_root_and_external_child_distinguished_from_missing_file():
    f=inspect_owner(signal_fixture(),OWNER_ENTRY["SIGNAL_DEV_PAPER"],sample_names())
    assert f["static_subprocess_callsite_count"]==1
    assert f["explicit_env_callsites"]==1
    assert f["absolute_original_root_embedded"] is True
    assert f["known_external_child_name_references"]==[EXTERNAL_CHILD]
    assert f["referenced_spot_script_names_not_in_staged_script_tree"]==[]


def test_unknown_script_literal_still_detected():
    raw=b"def run():\n    x='spot_v4_nonexistent_script_v1.py'\n"
    f=inspect_owner(raw,"scripts/test.py",sample_names())
    assert f["referenced_spot_script_names_not_in_staged_script_tree"]==[
        "spot_v4_nonexistent_script_v1.py"
    ]


def test_dynamic_module_and_eval_exposed_as_unverified_not_executed():
    raw=b"import importlib\n\ndef a():\n    return importlib.import_module('foo')\n"
    f=inspect_owner(raw,"scripts/test.py",set())
    assert f["dynamic_module_or_eval_callsites"]==[
        {"line":4,"operation":"importlib.import_module"}
    ]


def test_source_tampering_fails_closed_even_if_static_owner_results_look_safe():
    owners={
        "ORIGINAL_UNIFIED_BS":unified_fixture(),
        "SIGNAL_DEV_PAPER":signal_fixture(),
    }
    report=evaluate(b"tampered-original-client",b"tampered-candidate",
                    b"tampered-observer",owners,sample_names(),
                    {"distribution_count":13})
    for reason in ("ORIGINAL_SOURCE_HASH_DRIFT","STAGE_CLIENT_HASH_DRIFT","STAGE_OBSERVER_HASH_DRIFT"):
        assert reason in report["blockers"]
    assert report["status"].startswith("HOLD")
    assert report["can_enable_observer"] is False
    assert report["four_coin_pilot_authorized"] is False
    assert report["binance_requests_added"]==0
    assert report["decision_authority"]=="NONE"
    assert not any(report[k] for k in ("ready_mutation","paper_mutation",
                                      "be_mutation","live_order_change"))


def test_no_owner_coverage_fails_closed():
    report=evaluate(b"x",b"y",b"z",{"SIGNAL_DEV_PAPER":signal_fixture()},
                    sample_names(),{"distribution_count":1})
    assert "OWNER_COVERAGE_INCOMPLETE" in report["blockers"]
    assert report["can_enable_observer"] is False


def test_source_symlink_rejected(tmp_path):
    root=tmp_path/"root";root.mkdir()
    external=tmp_path/"outside.py";external.write_bytes(b"abc")
    f=root/"script.py";f.symlink_to(external)
    with pytest.raises(ValueError,match="SOURCE_MISSING_OR_LINK"):
        safe_read(root,"script.py")


def test_only_receipt_basename_under_pinned_root_permitted():
    for bad in ("../../tmp/foo","unexpected.json","p2a_g1b_binding_invalid.json"):
        with pytest.raises(ValueError,match="UNTRUSTED_RECEIPT_BASENAME"):
            save_receipt({},bad)


def test_no_real_service_or_market_network_or_state_mutation_in_audit_source():
    import scripts.ops.spot_v4_p2a_g1b_owner_runtime_binding_inventory_v1 as m
    src=inspect.getsource(m)
    assert MODEL in src
    assert APP.as_posix() in src
    for forbidden in (
        "urllib.request.urlopen", "requests.get(", "BinancePublicClient(",
        "socket.socket(", "create_order(", "systemctl restart",
        "systemctl start", "systemctl stop", "git pull ",
    ):
        assert forbidden not in src


def test_literal_quoted_secret_is_not_returned_by_ast_metadata():
    raw=b"token='FAKE_TEST_SECRET'\n\ndef work():\n    return 'spot_v4_known_script_v1.py'\n"
    f=inspect_owner(raw,"scripts/fixture.py",
                    {"scripts/spot_v4_known_script_v1.py"})
    assert "FAKE_TEST_SECRET" not in str(f)


def test_stage_report_not_a_live_owner_quota_estimate():
    owners={
        "ORIGINAL_UNIFIED_BS":unified_fixture(),
        "SIGNAL_DEV_PAPER":signal_fixture(),
    }
    r=evaluate(b"x",b"y",b"z",owners,sample_names(),{"distribution_count":13})
    assert "SHARED_IP_RATE_WEIGHT_NOT_PER_OWNER_ATTRIBUTED" in r["blockers"]
    assert r["production_rollback_executed"] is False
    assert r["actual_subprocess_executed"] is False
    assert r["production_code_or_unit_modified"] is False
    assert r["ip_added"] is False
