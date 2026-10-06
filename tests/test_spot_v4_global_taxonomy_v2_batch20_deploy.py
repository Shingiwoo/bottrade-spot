from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch20"/"cutover.sh"

def test_batch20_cutover():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=20"') == 2
    assert 'echo "BATCH=19"' not in text
    assert "PREVIOUS_BATCH=19" in text
    assert "PREVIOUS_T2_PROPOSALS=153" in text
    assert "PREVIOUS_T3_REVIEWED=153" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_20_20261007.jsonl" in text
    assert "review_batch_20_20261007.jsonl" in text
    assert "MERGE EVIDENCE BATCH 20" in text
    assert "MERGE REVIEW BATCH 20" in text
    assert 't2["counts"]["proposals"]==161' in text
    assert 't3["counts"]["reviewed_symbols"]==161' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH20_CUTOVER" in text
