from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch06"/"cutover.sh"

def test_batch06_cutover_is_research_only():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "BATCH=06" in text
    assert "PROPOSAL_ONLY=YES" in text
    assert "REVIEW_ONLY=YES" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text

def test_batch06_cutover_uses_batch06_inputs_and_correct_labels():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "evidence_batch_06_20261006.jsonl" in text
    assert "review_batch_06_20261006.jsonl" in text
    assert "tests/test_spot_v4_global_taxonomy_v2_batch06.py" in text
    assert "MERGE EVIDENCE BATCH 06" in text
    assert "MERGE REVIEW BATCH 06" in text

def test_batch06_acceptance_locks_cumulative_49_and_canonical_boundary():
    text=CUTOVER.read_text(encoding="utf-8")
    for symbol in ("API3USDT","BANDUSDT","CELRUSDT","1INCHUSDT","COWUSDT","JTOUSDT","ETHFIUSDT","IOTXUSDT"):
        assert symbol in text
    assert 't2["counts"]["proposals"]==49' in text
    assert 't3["counts"]["reviewed_symbols"]==49' in text
    assert 'canonical_taxonomy_classification_coverage_pct"] is None' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH06_CUTOVER" in text
