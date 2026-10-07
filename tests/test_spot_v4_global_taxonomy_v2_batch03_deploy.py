from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch03"/"cutover.sh"

def test_batch03_cutover_is_research_only():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "BATCH=03" in text
    assert "PROPOSAL_ONLY=YES" in text
    assert "REVIEW_ONLY=YES" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text

def test_batch03_cutover_uses_batch03_inputs():
    text=CUTOVER.read_text(encoding="utf-8")
    assert "evidence_batch_03_20261006.jsonl" in text
    assert "review_batch_03_20261006.jsonl" in text
    assert "tests/test_spot_v4_global_taxonomy_v2_batch03.py" in text

def test_batch03_acceptance_checks_all_new_symbols_and_canonical_boundary():
    text=CUTOVER.read_text(encoding="utf-8")
    for symbol in ("TIAUSDT","ATOMUSDT","AXSUSDT","GALAUSDT","CAKEUSDT","CRVUSDT","COMPUSDT","LDOUSDT"):
        assert symbol in text
    assert 'canonical_taxonomy_classification_coverage_pct"] is None' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH03_CUTOVER" in text
