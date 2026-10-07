from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch08"/"cutover.sh"

def test_batch08_cutover_is_research_only():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "BATCH=08" in text
    assert "PROPOSAL_ONLY=YES" in text
    assert "REVIEW_ONLY=YES" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text

def test_batch08_cutover_uses_batch08_inputs_and_correct_labels():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "evidence_batch_08_20261006.jsonl" in text
    assert "review_batch_08_20261006.jsonl" in text
    assert "tests/test_spot_v4_global_taxonomy_v2_batch08.py" in text
    assert "MERGE EVIDENCE BATCH 08" in text
    assert "MERGE REVIEW BATCH 08" in text

def test_batch08_acceptance_locks_cumulative_65_and_canonical_boundary():
    text=CUTOVER.read_text(encoding="utf-8")
    for symbol in ("ONDOUSDT","POLYXUSDT","COTIUSDT","ACHUSDT","ZRXUSDT","DODOUSDT","XVSUSDT","IDUSDT"):
        assert symbol in text
    assert 't2["counts"]["proposals"]==65' in text
    assert 't3["counts"]["reviewed_symbols"]==65' in text
    assert 'canonical_taxonomy_classification_coverage_pct"] is None' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH08_CUTOVER" in text
