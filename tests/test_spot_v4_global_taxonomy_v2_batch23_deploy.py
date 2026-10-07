from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch23"/"cutover.sh"

def test_batch23_cutover():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=23"') == 2
    assert 'echo "BATCH=22"' not in text
    assert "PREVIOUS_BATCH=22" in text
    assert "PREVIOUS_T2_PROPOSALS=177" in text
    assert "PREVIOUS_T3_REVIEWED=177" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_23_20261007.jsonl" in text
    assert "review_batch_23_20261007.jsonl" in text
    assert "MERGE EVIDENCE BATCH 23" in text
    assert "MERGE REVIEW BATCH 23" in text
    prev=text.split("=== 4B. PREVIOUS BATCH LOCK ===",1)[1].split("=== 5. BACKUP APP / T2 / T3 ===",1)[0]
    accept=text.split("=== 9. BATCH ACCEPTANCE ===",1)[1].split("=== 10. ATOMIC RESEARCH CUTOVER ===",1)[0]
    assert 't2["counts"]["proposals"]==177' in prev
    assert 't3["counts"]["reviewed_symbols"]==177' in prev
    assert 't2["counts"]["proposals"]==185' in accept
    assert 't3["counts"]["reviewed_symbols"]==185' in accept
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH23_CUTOVER" in text
