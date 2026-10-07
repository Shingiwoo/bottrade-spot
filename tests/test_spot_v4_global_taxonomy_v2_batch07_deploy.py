from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch07"/"cutover.sh"

def test_batch07_cutover_is_research_only():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "BATCH=07" in text
    assert "PROPOSAL_ONLY=YES" in text
    assert "REVIEW_ONLY=YES" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text

def test_batch07_cutover_uses_batch07_inputs_and_correct_labels():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "evidence_batch_07_20261006.jsonl" in text
    assert "review_batch_07_20261006.jsonl" in text
    assert "tests/test_spot_v4_global_taxonomy_v2_batch07.py" in text
    assert "MERGE EVIDENCE BATCH 07" in text
    assert "MERGE REVIEW BATCH 07" in text

def test_batch07_acceptance_locks_cumulative_57_and_canonical_boundary():
    text=CUTOVER.read_text(encoding="utf-8")
    for symbol in ("AXLUSDT","ANKRUSDT","GLMUSDT","CVXUSDT","GNSUSDT","INJUSDT","KNCUSDT","LQTYUSDT"):
        assert symbol in text
    assert 't2["counts"]["proposals"]==57' in text
    assert 't3["counts"]["reviewed_symbols"]==57' in text
    assert 'canonical_taxonomy_classification_coverage_pct"] is None' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH07_CUTOVER" in text
