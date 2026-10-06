from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOVER=ROOT/"deploy"/"spot_v4_global_taxonomy_v2_batch10"/"cutover.sh"

def test_batch10_cutover():
    text=CUTOVER.read_text()
    assert "BATCH=10" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "systemctl" not in text
    assert "evidence_batch_10_20261006.jsonl" in text
    assert "review_batch_10_20261006.jsonl" in text
    assert "MERGE EVIDENCE BATCH 10" in text
    assert "MERGE REVIEW BATCH 10" in text
    assert 't2["counts"]["proposals"]==81' in text
    assert 't3["counts"]["reviewed_symbols"]==81' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH10_CUTOVER" in text
