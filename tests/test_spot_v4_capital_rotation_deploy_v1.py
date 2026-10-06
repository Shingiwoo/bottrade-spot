from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "spot_v4_capital_rotation_v1" / "cutover.sh"


def test_cutover_requires_exact_sha_and_verifies_script_blob():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "EXACT_GIT_SHA_REQUIRED" in text
    assert 'EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"' in text
    assert '[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]' in text


def test_cutover_is_shadow_only_and_reuses_existing_timer():
    text = CUTOVER.read_text(encoding="utf-8")
    for token in (
        "DECISION_AUTHORITY=NONE",
        "READY_MUTATION=NO",
        "PAPER_MUTATION=NO",
        "TELEGRAM_MUTATION=NO",
        "BE_MUTATION=NO",
        "LIVE_ORDER_CHANGE=NO",
        "NEW_SCHEDULER=NO",
        "EXISTING_PAPER_SCHEDULER_REUSED=YES",
        "NEW_CAPITAL_ROTATION_TIMER=NO",
    ):
        assert token in text
    assert "spot-v4-canonical-signal-dev-paper-v1.timer" in text


def test_cutover_has_transactional_backup_and_rollback():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "APP_BACKUP=PASS" in text
    assert "AUTO ROLLBACK" in text
    assert "ROLLBACK_CAPITAL_ROTATION_V1=PASS" in text
    assert "FINAL_STATUS=PASS_CAPITAL_ROTATION_V1_SHADOW_CUTOVER" in text


def test_cutover_stages_full_exact_sha_for_dependency_complete_regression():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'gitc archive "$SHA" | tar -x -C "$STAGE"' in text
    assert 'ARCHIVE_PATHS=(' not in text
