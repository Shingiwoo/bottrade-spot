"""T3 new distinct 64-path immutable staging source QA; no root stage."""
from pathlib import Path
import importlib.util
import subprocess
from types import SimpleNamespace
from unittest.mock import patch
import pytest

ROOT=Path(__file__).resolve().parents[2]
SCRIPT=ROOT/"scripts/ops/spot_v4_s8_p1_v2_t3_immutable_stage_inert_20261013.py"
BASE="aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6"
P1="2748d767650b23ac066686e9d56daba4580c8bf1"
WIRE="b7232c6c508ae55e51405fde3916734958539af4"
PREVIEW="435662fac7c4d96b8dbd7164d162ea784eb1d6d8"
T2="65ab3c612e242d1d4cd5d90cdae817cd8ce80b4d"
OLD="0e90dfb0889684d185f97d5e8097c054d04e7258"
def load():
    spec=importlib.util.spec_from_file_location("p1v2preview",SCRIPT)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
def git(*a):
    return subprocess.check_output(["git","-C",str(ROOT),*a],text=True).strip()

def test_exact_delta_and_full_manifest_counts():
    m=load()
    paths=set(git("diff","--name-only",BASE,"HEAD").splitlines())
    assert paths==m.ALLOWED_CHANGED and len(paths)==64
    assert m.EXPECTED_CHANGED_PATHS==64
    assert len(git("ls-tree","-r","--name-only","HEAD").splitlines())==2949
    assert len(git("ls-tree","-r","--name-only",P1).splitlines())==2930
    assert len(git("ls-tree","-r","--name-only",OLD).splitlines())==2888

def test_new_operator_does_not_mutate_historical_or_consume_old_operators():
    m=load()
    assert m.BASE_MAIN==BASE
    assert m.P1_REVIEW_BRANCH_HEAD==P1 and m.WIRE_REVIEW_BRANCH_HEAD==WIRE
    assert m.PREVIEW_REVIEW_BRANCH_HEAD==PREVIEW and m.T2_REVIEW_BRANCH_HEAD==T2
    p="scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py"
    assert git("rev-parse",f"{P1}:{p}")==git("rev-parse",f"HEAD:{p}")
    preview="scripts/ops/spot_v4_s8_p1_v2_immutable_stage_inert_20261013.py"
    assert git("rev-parse",f"{PREVIEW}:{preview}")==git("rev-parse",f"HEAD:{preview}")
    assert "scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py" not in m.ALLOWED_CHANGED
    assert "scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py" not in m.ALLOWED_CHANGED

@pytest.mark.parametrize("path",[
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
def test_s8_sensitive_blobs_preserved(path):
    assert git("rev-parse",f"{OLD}:{path}")==git("rev-parse",f"HEAD:{path}")

@pytest.mark.parametrize("path",[
    "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "scripts/spot_v4_unified_opportunity_v1.py",
    "screener_v33/spot_v4/stage_episode_continuity_v2.py",
    "screener_v33/spot_v4/stage_episode_owner_ledger_v2.py",
    "screener_v33/spot_v4/stage_episode_transition_writer_v2.py",
    "scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py",
    "tests/test_spot_v4_stage_v2_existing_owner_wiring_20261013.py",
    "tests/test_spot_v4_stage_v2_natural_owner_opt_in_20261013.py",
    "tests/test_spot_v4_stage_v2_natural_once_operator_20261013.py",
])
def test_exact_tested_v2_blob_pin(path):
    m=load()
    assert git("rev-parse",f"{T2}:{path}")==m.PINNED_STAGE_V2_T2_BLOBS[path]
    assert git("rev-parse",f"HEAD:{path}")==m.PINNED_STAGE_V2_T2_BLOBS[path]

def test_social_radar_five_pins():
    m=load()
    assert len(m.SOCIAL_RADAR_BLOBS)==5
    for path,blob in m.SOCIAL_RADAR_BLOBS.items():
        assert path not in m.ALLOWED_CHANGED
        assert git("rev-parse",f"{BASE}:{path}")==blob==git("rev-parse",f"HEAD:{path}")

def test_nonroot_denied_before_io():
    m=load()
    with patch.object(m.os,"geteuid",return_value=1001), patch.object(m,"call",side_effect=AssertionError("NO_IO")):
        with pytest.raises(RuntimeError,match="root_required"):m.preflight()

@pytest.mark.parametrize("sha",[P1,WIRE,PREVIEW,T2,BASE,OLD])
def test_draft_and_old_shas_cannot_be_staged(sha):
    m=load();m.SOURCE_SHA=sha
    with patch.object(m.os,"geteuid",return_value=0), patch.object(m,"call",side_effect=AssertionError("NO_IO")):
        with pytest.raises(RuntimeError,match="bad_new_exact_sha"):m.preflight()

def test_forged_local_remote_main_rejected():
    m=load();m.SOURCE_SHA="e"*40;m.REPO=Path("/root/preview")
    values=[m.SOURCE_SHA+"\n","commit\n",m.SOURCE_SHA+"\n",
            m.SOURCE_SHA+"\n","","https://github.com/Shingiwoo/bottrade-spot.git\n",
            "f"*40+"\trefs/heads/main\n"]
    with patch.object(m.os,"geteuid",return_value=0),patch.object(
            m,"call",side_effect=[SimpleNamespace(stdout=v) for v in values]):
        with pytest.raises(RuntimeError,match="remote_main_not_exact_source"):
            m.preflight()

def test_stage_code_has_no_activation_or_consumed_phase78_calls():
    s=SCRIPT.read_text()
    for forbidden in ('["systemctl", "start"','["systemctl", "restart"',
                      '["systemctl", "enable"','["systemd-run"',
                      '"--stage-v2-source-release-sha"'):
        assert forbidden not in s
    assert "candidate_started" in s
    assert "paper_cutover" in s and "be_live_change" in s

def test_invalid_cli_rejected_without_stage(tmp_path,capsys):
    m=load()
    with patch("sys.argv",["p1preview","--source-sha","main","--repo-root",str(tmp_path)]):
        assert m.main()==4
    assert "BLOCKED_INVALID_SOURCE_OR_REPO" in capsys.readouterr().out
