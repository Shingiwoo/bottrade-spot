from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"research"/"spot_v4_phase_b_h4_guarded_daemon_v1.py"
spec=importlib.util.spec_from_file_location("h4b",SCRIPT)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec); spec.loader.exec_module(M)


def test_monthly_shard_count_and_snapshot_math():
    assert len(M.SHARDS)==33
    assert sum(int(x["expected_snapshots"]) for x in M.SHARDS)==23952
    assert M.SHARDS[0]["name"]=="2024-01"
    assert M.SHARDS[-1]["name"]=="2026-09"
    assert M.SHARDS[-1]["expected_snapshots"]==24*24


def test_monthly_shards_are_strictly_non_overlapping():
    prior_end=None
    for shard in M.SHARDS:
        if prior_end is not None:
            assert int(shard["start_ms"]) > int(prior_end)
            assert int(shard["start_ms"]) - int(prior_end) == 60*60*1000
        prior_end=int(shard["end_ms"])


def test_daemon_lock_exclusive():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"daemon.lock"
        a=M.acquire_lock(p)
        assert a is not None
        try:
            assert M.acquire_lock(p) is None
        finally:
            a.close()


def test_state_payload_has_no_authority_and_no_auto_h5():
    x=M.state_payload(
        status="RUNNING",
        started_at="x",
        completed=[],
        current_shard="2024-01",
        guard={"reasons":[]},
    )
    assert x["decision_authority"]=="NONE"
    assert x["execution_effect"]=="NONE"
    assert x["auto_h5"] is False
    assert x["ready_mutation"] is False
    assert x["paper_mutation"] is False
    assert x["live_order_change"] is False


def test_h3_manifest_contract_against_frozen_phase_b_artifact():
    root=Path("/mnt/spot/ext/research/spot_v4_h3_phase_b_40_v1/final")
    if not root.exists():
        return
    x=M.validate_h3_root(root)
    assert x["phase"]=="PHASE_B_TOTAL40"
    assert x["snapshot_count"]==23952
    assert x["row_count"]==958080

def test_validate_existing_zero_future_cutoff_shard_if_present():
    shard=Path("/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/shards/2024-01")
    if not shard.exists():
        return
    value=M.validate_shard(shard,M.SHARDS[0],prior_checkpoint=None)
    assert value is not None
    assert value["future_cutoff_violations"]==0
    assert value["source_snapshot_count"]==744

def test_final_manifest_explicit_zero_future_cutoff_if_present():
    p=Path("/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/final/manifest.json")
    if not p.exists():
        return
    import json
    x=json.loads(p.read_text())
    assert x["status"]=="PASS"
    assert x["phase"]=="PHASE_B_TOTAL40"
    assert x["source_snapshot_count"]==23952
    assert x["future_cutoff_violations"]==0
    assert x["exact_duplicate_decision_rows"]==0
    assert x["checkpoint_chain_verified"] is True

