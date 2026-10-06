from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch17"/"cutover.sh"

def test_batch17_cutover():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=17"') == 2
    assert 'echo "BATCH=16"' not in text
    assert "PREVIOUS_BATCH=16" in text
    assert "PREVIOUS_T2_PROPOSALS=129" in text
    assert "PREVIOUS_T3_REVIEWED=129" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_17_20261007.jsonl" in text
    assert "review_batch_17_20261007.jsonl" in text
    assert "MERGE EVIDENCE BATCH 17" in text
    assert "MERGE REVIEW BATCH 17" in text
    assert 't2["counts"]["proposals"]==137' in text
    assert 't3["counts"]["reviewed_symbols"]==137' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH17_CUTOVER" in text
