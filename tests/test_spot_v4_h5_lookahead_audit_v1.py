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


def test_all_h4_market_reads_require_as_of():
    import ast
    modules = [
        ROOT/"screener_v33"/"spot_v4"/"unified_market_context_v1.py",
        ROOT/"screener_v33"/"spot_v4"/"unified_invalidation_research_v1.py",
        ROOT/"screener_v33"/"spot_v4"/"final_qualification_evidence_v1.py",
    ]
    calls = 0
    violations = []
    for path in modules:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr == "get_klines":
                calls += 1
                if not any(kw.arg == "as_of" for kw in node.keywords):
                    violations.append((str(path.relative_to(ROOT)), node.lineno))
    assert calls == 6
    assert violations == []

def test_phase_b_h3_contract_uses_frozen_40_symbols_if_present():
    root=Path("/mnt/spot/ext/research/spot_v4_h3_phase_b_40_v1/final")
    if not root.exists():
        return
    c=M._load_h3_contract(root)
    assert c["phase"]=="PHASE_B_TOTAL40"
    assert len(c["symbols"])==40
    assert c["symbols"][0]=="BTCUSDT"
    assert c["cohort_digest_sha256"]=="46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684"


def test_supported_h5_phases_include_phase_a_and_phase_b():
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}

