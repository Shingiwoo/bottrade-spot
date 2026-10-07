from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch14"/"cutover.sh"

def test_batch14_cutover():
    text=CUTOVER.read_text()
    assert "BATCH=14" in text
    assert "PREVIOUS_BATCH=13" in text
    assert "PREVIOUS_T2_PROPOSALS=105" in text
    assert "PREVIOUS_T3_REVIEWED=105" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_14_20261006.jsonl" in text
    assert "review_batch_14_20261006.jsonl" in text
    assert "MERGE EVIDENCE BATCH 14" in text
    assert "MERGE REVIEW BATCH 14" in text
    assert 't2["counts"]["proposals"]==113' in text
    assert 't3["counts"]["reviewed_symbols"]==113' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH14_CUTOVER" in text
