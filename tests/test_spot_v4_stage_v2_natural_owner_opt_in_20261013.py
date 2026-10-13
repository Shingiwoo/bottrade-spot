"""T2 Stage V2 root-approved one-shot opt-in; no production activation."""
from __future__ import annotations
from pathlib import Path
import importlib.util
from subprocess import CompletedProcess, TimeoutExpired
import pytest

import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer

ROOT=Path(__file__).resolve().parents[1]
SHA="a"*40
BS=Path("/var/lib/bottrade-spot-s8/bs")
CODE=Path("/opt/bottrade-spot/releases")/SHA/"app"


def load():
    spec=importlib.util.spec_from_file_location(
        "p1_stage_v2_optin_test",ROOT/"scripts/spot_v4_strategy_matrix_shadow_v1.py")
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.mark.parametrize("condition", [
    "no_env", "wrong_release", "legacy_root", "wrong_code_root",
    "wrong_bs_state", "invalid_sha", "marker_missing", "marker_exception",
])
def test_default_and_untrusted_sources_never_activate(monkeypatch,condition):
    m=load()
    monkeypatch.delenv("SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA",raising=False)
    monkeypatch.setenv("SPOT_V4_S8_EXACT_MERGED_SHA",SHA)
    monkeypatch.setattr(m,"_S8_UNIFIED_CODE_ROOT",CODE)
    root=BS
    if condition!="no_env":
        monkeypatch.setenv("SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA",SHA)
    if condition=="wrong_release":
        monkeypatch.setenv("SPOT_V4_S8_EXACT_MERGED_SHA","b"*40)
    elif condition=="legacy_root":
        monkeypatch.setattr(m,"_S8_UNIFIED_CODE_ROOT",None)
    elif condition=="wrong_code_root":
        monkeypatch.setattr(m,"_S8_UNIFIED_CODE_ROOT",Path("/tmp/mutable/app"))
    elif condition=="wrong_bs_state":
        root=Path("/home/legacy-runtime")
    elif condition=="invalid_sha":
        monkeypatch.setenv("SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA","not-sha")
    elif condition=="marker_exception":
        monkeypatch.setattr(writer,"_operator_approved",
                            lambda *args:(_ for _ in ()).throw(OSError("NO_ROOT")))
    else:
        monkeypatch.setattr(writer,"_operator_approved",lambda *args:False)
    assert m._stage_v2_exact_release_opt_in(root)==""


def test_same_exact_source_and_root_approval_adds_single_flag_only(monkeypatch,tmp_path):
    m=load()
    monkeypatch.setattr(m,"_S8_UNIFIED_CODE_ROOT",CODE)
    monkeypatch.setenv("SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA",SHA)
    monkeypatch.setenv("SPOT_V4_S8_EXACT_MERGED_SHA",SHA)
    verified=[]
    def approve(root,release,stamp):
        verified.append((root,release))
        return True
    monkeypatch.setattr(writer,"_operator_approved",approve)
    script=tmp_path/"app/scripts/spot_v4_unified_opportunity_v1.py"
    script.parent.mkdir(parents=True)
    script.write_text("# inert fixture")
    monkeypatch.setattr(m,"_s8_unified_code_app",lambda root:script.parent.parent)
    records=[]
    def fake_run(argv,**kwargs):
        records.append((argv,kwargs))
        return CompletedProcess(argv,0,stdout='{"receipts_appended":1}')
    monkeypatch.setattr(m.subprocess,"run",fake_run)
    out=m._run_unified_opportunity_stage_receipt_sidecar(BS,upstream_status="PASS")
    assert out["status"]=="PASS"
    assert verified==[(BS/"research/spot_v4_unified_opportunity_v1",SHA)]
    assert len(records)==1
    argv,kw=records[0]
    assert argv[-2:]==["--stage-v2-source-release-sha",SHA]
    assert argv.count("--stage-v2-source-release-sha")==1
    assert kw["timeout"]==55
    for key in ("ready_mutation","paper_mutation","be_mutation","live_order_change"):
        assert out[key] is False


def test_opt_in_timeout_fails_closed_even_when_marker_valid(monkeypatch,tmp_path):
    m=load()
    monkeypatch.setattr(m,"_S8_UNIFIED_CODE_ROOT",CODE)
    monkeypatch.setenv("SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA",SHA)
    monkeypatch.setenv("SPOT_V4_S8_EXACT_MERGED_SHA",SHA)
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)
    script=tmp_path/"app/scripts/spot_v4_unified_opportunity_v1.py"
    script.parent.mkdir(parents=True)
    script.write_text("# inert fixture")
    monkeypatch.setattr(m,"_s8_unified_code_app",lambda root:script.parent.parent)
    def timeout(argv,**kw):
        assert kw["timeout"]==55
        raise TimeoutExpired(argv,55)
    monkeypatch.setattr(m.subprocess,"run",timeout)
    out=m._run_unified_opportunity_stage_receipt_sidecar(BS,upstream_status="PASS")
    assert out["status"]=="FAIL_CLOSED_STAGE_RESEARCH_ONLY"
    assert out["error_type"]=="TimeoutExpired"
    assert out["execution_effect"]=="NONE"
    assert "receipts_appended" not in out
