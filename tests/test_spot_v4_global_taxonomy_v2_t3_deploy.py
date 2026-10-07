from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "spot_v4_global_taxonomy_v2_t3" / "cutover.sh"


def test_t3_cutover_is_review_only():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "REVIEW_ONLY=YES" in text
    assert "CANONICAL_REGISTRY_MUTATION=NO" in text
    assert "DECISION_AUTHORITY=NONE" in text
    assert "EXECUTION_EFFECT=NONE" in text
    assert "NEW_SCHEDULER=NO" in text
    assert "systemctl" not in text


def test_t3_cutover_preserves_review_input():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "REVIEW_INPUT_SHA256_BEFORE" in text
    assert "REVIEW_INPUT_PRESERVED=PASS" in text
    assert 'cp -a "$BACKUP/review_input.jsonl" "$REVIEWS"' in text


def test_t3_cutover_never_writes_canonical_registry():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'assert x["canonical_registry_mutation"] is False' in text
    assert 'assert all(r.get("canonical_write") is False' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T3_CUTOVER" in text
