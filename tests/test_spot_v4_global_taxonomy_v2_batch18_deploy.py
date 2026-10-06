from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch18"/"cutover.sh"

def test_batch18_cutover():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=18"') == 2
    assert 'echo "BATCH=17"' not in text
    assert "PREVIOUS_BATCH=17" in text
    assert "PREVIOUS_T2_PROPOSALS=137" in text
    assert "PREVIOUS_T3_REVIEWED=137" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_18_20261007.jsonl" in text
    assert "review_batch_18_20261007.jsonl" in text
    assert "MERGE EVIDENCE BATCH 18" in text
    assert "MERGE REVIEW BATCH 18" in text
    assert 't2["counts"]["proposals"]==145' in text
    assert 't3["counts"]["reviewed_symbols"]==145' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH18_CUTOVER" in text
