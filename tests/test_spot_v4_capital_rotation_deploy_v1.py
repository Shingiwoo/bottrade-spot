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




def test_cutover_allows_only_hard_blocked_demo_be_intake_timer():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'SAFE_DEMO_BE_TIMER="bottrade-execute-custom-signal-intake.timer"' in text
    assert 'SAFE_DEMO_BE_SERVICE="bottrade-execute-custom-signal-intake.service"' in text
    assert 'EXECUTION_ENV=demo' in text
    assert 'SPOT_LIVE_ENABLED=false' in text
    assert 'FUTURES_LIVE_ENABLED=false' in text
    assert 'BLOCK_SPOT_LIVE_ORDER=true' in text
    assert 'BLOCK_FUTURES_LIVE_ORDER=true' in text
    assert 'PrivateNetwork --value)" == yes' in text
    assert 'RestrictAddressFamilies --value)" == AF_UNIX' in text
    assert '[[ "${#UNSAFE_BE_ENABLED[@]}" -eq 0 ]]' in text
    assert 'LIVE_CAPABLE_BE_TIMERS_ENABLED=0' in text
    assert 'SAFE_DEMO_BE_LIVE_ORDER_BLOCK=PASS' in text
    assert 'echo "BE_TIMERS_ENABLED=0"' not in text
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


def test_cutover_http_acceptance_tracks_served_assets_not_fixed_cache_buster():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'capital-rotation.js?v=1' not in text
    assert 'asset_refs=re.findall' in text
    assert 'js_ref=next((x for x in asset_refs if "capital-rotation.js?v=" in x),None)' in text
    assert 'css_ref=next((x for x in asset_refs if "capital-rotation.css?v=" in x),None)' in text
    assert 'assert "Global Taxonomy" in html' in text
    assert 'assert \'id="coinSearch"\' in html' in text
    assert 'assert "component_coverage" in js' in text
    assert 'assert "Member coverage" in js' in text
    assert 'coinSearch").addEventListener("input",renderCandidates)' in text
    assert 'assert \'id="copyCandidateBtn"\' in html' in text
    assert 'assert \'id="copyReplayBtn"\' in html' in text
    assert 'assert \'id="termsModal"\' in html' in text
    assert 'assert "function candidateCopyText(row)" in js' in text
    assert 'assert "function replayCopyText(p)" in js' in text


def test_cutover_asset_regex_matches_current_capital_rotation_html():
    import re

    script = CUTOVER.read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web" / "static" / "capital-rotation.html").read_text(encoding="utf-8")
    pattern = r'(?:src|href)="(/static/capital-rotation\.(?:js|css)\?v=[^"]+)"'
    refs = re.findall(pattern, html)
    assert "/static/capital-rotation.js?v=6" in refs
    assert "/static/capital-rotation.css?v=6" in refs
    assert "capital-rotation\\\\." not in script
    assert "capital-rotation\\.(?:js|css)\\?v=" in script


def test_cutover_predeploy_includes_current_ui_and_taxonomy_regressions():
    text = CUTOVER.read_text(encoding="utf-8")
    for test_path in (
        "tests/test_spot_v4_capital_rotation_deploy_v1.py",
        "tests/test_spot_v4_capital_rotation_ui_correctness_v2.py",
        "tests/test_spot_v4_capital_rotation_candidate_detail_v2.py",
        "tests/test_spot_v4_capital_rotation_replay_ui_v2.py",
        "tests/test_spot_v4_capital_rotation_taxonomy_infrastructure_v1.py",
    ):
        assert test_path in text
