from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "spot_v4_global_taxonomy_v2_t2" / "cutover.sh"


def test_t2_cutover_is_proposal_only_and_does_not_touch_runtime_services():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "PROPOSAL_ONLY=YES" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "DECISION_AUTHORITY=NONE" in text
    assert "EXECUTION_EFFECT=NONE" in text
    assert "NEW_SCHEDULER=NO" in text
    assert "systemctl" not in text


def test_t2_cutover_preserves_evidence_input_across_build_and_rollback():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "EVIDENCE_SHA256_BEFORE" in text
    assert "EVIDENCE_INPUT_PRESERVED=PASS" in text
    assert 'cp -a "$BACKUP/evidence_input.jsonl" "$EVIDENCE"' in text
    assert 'cp -a "$BACKUP/evidence_input.jsonl" "$T2/evidence_input.jsonl"' in text


def test_t2_cutover_enforces_no_other_and_no_canonical_classification_promotion():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'assert x["canonical_registry_mutation"] is False' in text
    assert 'assert x["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None' in text
    assert 'assert all(p.get("proposed_primary_sector")!="OTHER"' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T2_CUTOVER" in text
