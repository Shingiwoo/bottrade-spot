from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "spot_v4_global_taxonomy_v2_batch01" / "cutover.sh"


def test_batch01_cutover_is_research_only_and_exact_sha():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "EXACT_40_CHAR_SHA_REQUIRED" in text
    assert 'gitc archive "$SHA"' in text
    assert "PROPOSAL_ONLY=YES" in text
    assert "REVIEW_ONLY=YES" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "DECISION_AUTHORITY=NONE" in text
    assert "EXECUTION_EFFECT=NONE" in text
    assert "NEW_SCHEDULER=NO" in text
    assert "systemctl" not in text


def test_batch01_cutover_merges_both_inputs_and_rebuilds_t2_t3():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "spot_v4_global_taxonomy_v2_merge_evidence_batch.py" in text
    assert "spot_v4_global_taxonomy_v2_merge_review_batch.py" in text
    assert "spot_v4_global_taxonomy_v2_t2.py" in text
    assert "spot_v4_global_taxonomy_v2_t3.py" in text
    assert "evidence_batch_01_20261006.jsonl" in text
    assert "review_batch_01_20261006.jsonl" in text


def test_batch01_cutover_keeps_canonical_coverage_unchanged():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'assert t2["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None' in text
    assert 'assert t3["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None' in text
    assert '8.148148148148149' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH01_CUTOVER" in text
