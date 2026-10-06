from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "spot_v4_global_taxonomy_v2_t1" / "cutover.sh"


def test_t1_cutover_is_exact_sha_research_only():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "EXACT_40_CHAR_SHA_REQUIRED" in text
    assert 'gitc archive "$SHA"' in text
    assert "DECISION_AUTHORITY=NONE" in text
    assert "EXECUTION_EFFECT=NONE" in text
    assert "NEW_SCHEDULER=NO" in text
    assert "systemctl restart" not in text
    assert "spot-v4-canonical-signal-dev-paper-v1.timer" not in text


def test_t1_cutover_deploys_only_schema_builder_and_cli():
    text = CUTOVER.read_text(encoding="utf-8")
    for rel in (
        "config/spot_v4_global_taxonomy_v2_schema.json",
        "screener_v33/spot_v4/global_taxonomy_v2_t1.py",
        "scripts/spot_v4_global_taxonomy_v2_t1.py",
    ):
        assert rel in text


def test_t1_cutover_enforces_pending_and_anti_other_boundary():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'assert c["pending_classification"] > 0' in text
    assert 'assert cov["taxonomy_classification_coverage_pct"] is None' in text
    assert 'assert all(r.get("primary_sector")!="OTHER"' in text
    assert "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T1_CUTOVER" in text
