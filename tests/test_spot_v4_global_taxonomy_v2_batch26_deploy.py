from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch26"/"cutover.sh"

def test_batch26_cutover():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=26"') == 2
    assert 'echo "BATCH=25"' not in text
    assert "PREVIOUS_BATCH=25" in text
    assert "PREVIOUS_T2_PROPOSALS=201" in text
    assert "PREVIOUS_T3_REVIEWED=201" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_25_20261007.jsonl" in text
    assert "review_batch_25_20261007.jsonl" in text
    assert "MERGE EVIDENCE BATCH 25" in text
    assert "MERGE REVIEW BATCH 25" in text
    prev=text.split("=== 4B. PREVIOUS BATCH LOCK ===",1)[1].split("=== 5. BACKUP APP / T2 / T3 ===",1)[0]
    accept=text.split("=== 9. BATCH ACCEPTANCE ===",1)[1].split("=== 10. ATOMIC RESEARCH CUTOVER ===",1)[0]
    assert 't2["counts"]["proposals"]==209' in prev
    assert 't3["counts"]["reviewed_symbols"]==209' in prev
    assert 't2["counts"]["proposals"]==209' in accept
    assert 't3["counts"]["reviewed_symbols"]==209' in accept
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH26_CUTOVER" in text


def test_batch26_live_t1_minus_t2_guard_is_fail_closed():
    text=CUTOVER.read_text()
    assert "=== 4C. LIVE T1 MINUS T2 GUARD ===" in text
    assert "BATCH26_SYMBOL_NOT_IN_FROZEN_T1" in text
    assert "BATCH26_SYMBOL_ALREADY_IN_T2" in text
    assert "BATCH26_SYMBOL_NOT_PENDING" in text
    assert "LIVE_T1_MINUS_T2_GUARD=PASS" in text
