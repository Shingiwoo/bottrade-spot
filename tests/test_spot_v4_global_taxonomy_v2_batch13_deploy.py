from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch13"/"cutover.sh"

def test_batch13_cutover():
    text=CUTOVER.read_text()
    assert "BATCH=13" in text
    assert "PREVIOUS_BATCH=12" in text
    assert "PREVIOUS_T2_PROPOSALS=97" in text
    assert "PREVIOUS_T3_REVIEWED=97" in text
    assert "PREVIOUS_BATCH_LOCK=PASS" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_13_20261006.jsonl" in text
    assert "review_batch_13_20261006.jsonl" in text
    assert "MERGE EVIDENCE BATCH 13" in text
    assert "MERGE REVIEW BATCH 13" in text
    assert 't2["counts"]["proposals"]==105' in text
    assert 't3["counts"]["reviewed_symbols"]==105' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH13_CUTOVER" in text
