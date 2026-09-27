from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts"/"spot_v4_phase_b_h3_guarded_daemon_v1.py"
spec=importlib.util.spec_from_file_location("h3b",SCRIPT)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec); spec.loader.exec_module(M)


def test_shard_snapshot_math():
    assert [x["target_snapshots"] for x in M.SHARDS]==[8784,8760,6408]
    assert sum(x["target_snapshots"] for x in M.SHARDS)==23952
    assert M.EXPECTED_TOTAL_ROWS==23952*40


def test_overlap_is_exactly_one_prior_hour():
    assert M.SHARDS[1]["runner_snapshots"]==M.SHARDS[1]["target_snapshots"]+1
    assert M.SHARDS[2]["runner_snapshots"]==M.SHARDS[2]["target_snapshots"]+1


def test_phase_b_cohort_contract():
    symbols=M.load_cohort(ROOT/"config"/"spot_v4_phase_b_40_cohort_v1.json")
    assert len(symbols)==40
    assert symbols[0]=="BTCUSDT"
    assert symbols[-1]=="CAKEUSDT"


def test_daemon_lock_exclusive():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"lock"
        a=M.acquire_lock(p)
        assert a is not None
        try:
            assert M.acquire_lock(p) is None
        finally:
            a.close()


def test_state_payload_has_no_authority():
    x=M.state_payload(
        status="RUNNING",
        started_at="x",
        completed_shards=["2024"],
        current_shard="2025",
        guard={"reasons":[]},
    )
    assert x["decision_authority"]=="NONE"
    assert x["execution_effect"]=="NONE"
    assert x["auto_h4"] is False
