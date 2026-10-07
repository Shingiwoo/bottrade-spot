from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch50"/"cutover.sh"

def test_batch50_cutover_final_closure():
    text=CUTOVER.read_text()
    assert text.count('echo "BATCH=50"') == 2
    assert "PREVIOUS_BATCH=49" in text
    assert "PREVIOUS_T2_PROPOSALS=393" in text
    assert "PREVIOUS_T3_REVIEWED=393" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_50_20261007.jsonl" in text
    assert "review_batch_50_20261007.jsonl" in text
    prev=text.split("=== 4B. PREVIOUS BATCH LOCK ===",1)[1].split("=== 5. BACKUP APP / T2 / T3 ===",1)[0]
    accept=text.split("=== 9. BATCH ACCEPTANCE ===",1)[1].split("=== 9B. FINAL T2/T3 PENDING-CLOSURE GUARD ===",1)[0]
    assert 't2["counts"]["proposals"]==397' in accept
    assert 't3["counts"]["reviewed_symbols"]==397' in accept
    assert 'p["FTTUSDT"]["proposal_type"]=="EXCLUSION"' in accept
    assert 'for symbol in ("BIOUSDT","KATUSDT","YBUSDT"):' in accept
    assert "FINAL_PENDING_T2_NOT_ZERO" in text
    assert "FINAL_PENDING_T3_NOT_ZERO" in text
    assert 'print("FINAL_PENDING_T2=0")' in text
    assert 'print("FINAL_PENDING_T3=0")' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH50_CUTOVER" in text
    assert "\\nassert" not in text
    assert "\\nfor " not in text

def test_batch50_live_t1_minus_t2_guard_is_fail_closed():
    text=CUTOVER.read_text()
    assert "=== 4C. LIVE T1 MINUS T2 GUARD ===" in text
    assert "BATCH50_SYMBOL_NOT_IN_FROZEN_T1" in text
    assert "BATCH50_SYMBOL_ALREADY_IN_T2" in text
    assert "BATCH50_SYMBOL_NOT_PENDING" in text
    assert "LIVE_T1_MINUS_T2_GUARD=PASS" in text
