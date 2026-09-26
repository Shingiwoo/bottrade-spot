from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_h5_lookahead_audit_v1.py"
spec=importlib.util.spec_from_file_location("h5",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)


def test_stage_contract_includes_required_h5_comparisons():
    assert "feature_snapshot" in M.STAGE_PATHS
    assert "discovery" in M.STAGE_PATHS
    assert "lane" in M.STAGE_PATHS
    assert "strategy_profile_evidence" in M.STAGE_PATHS
    assert "entry_plan" in M.STAGE_PATHS


def test_compare_rows_detects_content_mismatch():
    a=[{"decision_at":"t","symbol":"X","opportunity_id":"o","generation_id":"g","x":1}]
    b=[{"decision_at":"t","symbol":"X","opportunity_id":"o","generation_id":"g","x":2}]
    result=M._compare_rows(a,b,key_fn=M._decision_key)
    assert result["mismatch_count"]==1


def test_compare_rows_accepts_exact_parity():
    a=[{"decision_at":"t","symbol":"X","opportunity_id":"o","generation_id":"g","x":1}]
    result=M._compare_rows(a,[dict(a[0])],key_fn=M._decision_key)
    assert result["mismatch_count"]==0


def test_h5_is_research_only():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"
