from __future__ import annotations
from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_h7_temporal_validation_v1.py"
spec=importlib.util.spec_from_file_location("h7",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)


def test_split_contract_is_chronological_and_non_random():
    f=datetime(2026,9,24,2,44,10,tzinfo=UTC)
    s=M._split_contract(f)
    assert [x["id"] for x in s]==[
        "DEVELOPMENT_2024","VALIDATION_2025",
        "HOLDOUT_EARLY_2026","OOS_RECENT_2026",
    ]
    assert all(a["end"]<=b["start"] for a,b in zip(s,s[1:]))
    assert s[-1]["end"]==f


def test_split_assignment_uses_decision_time_only():
    f=datetime(2026,9,24,tzinfo=UTC)
    s=M._split_contract(f)
    assert M._assign_split(datetime(2024,6,1,tzinfo=UTC),s)=="DEVELOPMENT_2024"
    assert M._assign_split(datetime(2025,6,1,tzinfo=UTC),s)=="VALIDATION_2025"
    assert M._assign_split(datetime(2026,3,1,tzinfo=UTC),s)=="HOLDOUT_EARLY_2026"
    assert M._assign_split(datetime(2026,8,1,tzinfo=UTC),s)=="OOS_RECENT_2026"


def test_horizon_eligibility_requires_complete_and_no_boundary_cross():
    row={"horizons":{"7d":{
        "data_complete":True,
        "end_at":"2025-01-03T00:00:00Z",
    }}}
    ok,reason=M._usable_for_horizon(
        row,horizon="7d",split_end=datetime(2025,1,1,tzinfo=UTC)
    )
    assert ok is False and reason=="PURGED_CROSSES_SPLIT_END"
    row["horizons"]["7d"]["end_at"]="2024-12-30T00:00:00Z"
    ok,reason=M._usable_for_horizon(
        row,horizon="7d",split_end=datetime(2025,1,1,tzinfo=UTC)
    )
    assert ok is True and reason=="USABLE"


def test_incomplete_horizon_is_never_usable():
    row={"horizons":{"1h":{
        "data_complete":False,
        "end_at":"2024-06-01T01:00:00Z",
    }}}
    ok,reason=M._usable_for_horizon(
        row,horizon="1h",split_end=datetime(2025,1,1,tzinfo=UTC)
    )
    assert ok is False and reason=="NOT_MATURE_COMPLETE"


def test_h7_has_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"


def test_snapshot_reader_returns_exact_bytes_and_hash(tmp_path):
    p=tmp_path/"x.jsonl"
    raw=b'{"x":1}\n{"x":2}\n'
    p.write_bytes(raw)
    rows,digest,got=M._read_snapshot(p)
    assert got==raw
    assert len(rows)==2
    assert digest==M._sha_bytes(raw)

def test_phase_b_h6_contract_accepts_real_final_if_present():
    d=Path("/mnt/spot/ext/research/spot_v4_h6_phase_b_40_v1")
    if not (d/"dataset.jsonl").exists() or not (d/"manifest.json").exists():
        return
    c=M._load_h6_contract(
        phase=M.PHASE_B,
        h6_dataset_path=d/"dataset.jsonl",
        h6_manifest_path=d/"manifest.json",
    )
    assert c["phase"]=="PHASE_B_TOTAL40"
    assert c["h6_manifest_sha256"]=="5ba7224a68eb17ddc0c4ae8b0eb4bbdbaca4ea390ba2550fb401224c3593da22"
    assert c["h6_dataset_file_sha256"]=="500e5e13ce40d4681c7cac1ca5509f6cad9a117800a0a1f300bd0a2f44b6e8b4"


def test_supported_phases_include_phase_b():
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}

