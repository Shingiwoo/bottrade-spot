from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch44"/"cutover.sh"

def test_batch44_cutover():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=44"') == 2
    assert "PREVIOUS_BATCH=43" in text
    assert "PREVIOUS_T2_PROPOSALS=345" in text
    assert "PREVIOUS_T3_REVIEWED=345" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_44_20261007.jsonl" in text
    assert "review_batch_44_20261007.jsonl" in text
    prev=text.split("=== 4B. PREVIOUS BATCH LOCK ===",1)[1].split("=== 5. BACKUP APP / T2 / T3 ===",1)[0]
    accept=text.split("=== 9. BATCH ACCEPTANCE ===",1)[1].split("=== 10. ATOMIC RESEARCH CUTOVER ===",1)[0]
    assert 't2["counts"]["proposals"]==345' in prev
    assert 't3["counts"]["reviewed_symbols"]==345' in prev
    assert 't2["counts"]["proposals"]==353' in accept
    assert 't3["counts"]["reviewed_symbols"]==353' in accept
    assert 'p["USTCUSDT"]["proposal_type"]=="EXCLUSION"' in accept
    assert 'r["USTCUSDT"]["disposition"]=="REVIEWED_EXCLUSION"' in accept
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH44_CUTOVER" in text

def test_batch44_live_t1_minus_t2_guard_is_fail_closed():
    text=CUTOVER.read_text()
    assert "=== 4C. LIVE T1 MINUS T2 GUARD ===" in text
    assert "BATCH44_SYMBOL_NOT_IN_FROZEN_T1" in text
    assert "BATCH44_SYMBOL_ALREADY_IN_T2" in text
    assert "BATCH44_SYMBOL_NOT_PENDING" in text
    assert "LIVE_T1_MINUS_T2_GUARD=PASS" in text
