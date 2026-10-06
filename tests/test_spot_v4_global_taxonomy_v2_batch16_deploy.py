from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch16"/"cutover.sh"

def test_batch16_cutover():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=16"') == 2
    assert 'echo "BATCH=15"' not in text
    assert "PREVIOUS_BATCH=15" in text
    assert "PREVIOUS_T2_PROPOSALS=121" in text
    assert "PREVIOUS_T3_REVIEWED=121" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_16_20261007.jsonl" in text
    assert "review_batch_16_20261007.jsonl" in text
    assert "MERGE EVIDENCE BATCH 16" in text
    assert "MERGE REVIEW BATCH 16" in text
    assert 't2["counts"]["proposals"]==129' in text
    assert 't3["counts"]["reviewed_symbols"]==129' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH16_CUTOVER" in text
