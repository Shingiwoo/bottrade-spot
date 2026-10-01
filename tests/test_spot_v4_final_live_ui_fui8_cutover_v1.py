from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_fui8_cutover_is_exact_sha_root_only_and_git_first():
    s=(ROOT/"deploy/final_live_ui_v3_fui8/cutover.sh").read_text()
    assert 'ROOT_REQUIRED' in s
    assert 'EXACT_GIT_SHA_REQUIRED' in s
    assert 'SCRIPT_REL=deploy/final_live_ui_v3_fui8/cutover.sh' in s
    assert 'EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"' in s
    assert 'ACTUAL_SCRIPT_BLOB="$(gitc hash-object "$0")"' in s
    assert 'gitc archive "$SHA" spot_v4_web' in s
    assert 'cp -a "$STAGE/spot_v4_web" "$RELEASE/"' in s
    assert '/mnt/spot/ext/worktrees' not in s


def test_fui8_cutover_uses_safe_release_permissions_and_atomic_rollback():
    s=(ROOT/"deploy/final_live_ui_v3_fui8/cutover.sh").read_text()
    assert 'find "$RELEASE" -type d -exec chmod 0755 {} +' in s
    assert 'find "$RELEASE" -type f -exec chmod 0644 {} +' in s
    assert 'chmod -R a+rX,go-w' not in s
    assert 'mv -Tf "$CURRENT.new" "$CURRENT"' in s
    assert 'mv -Tf "$CURRENT.rollback" "$CURRENT"' in s
    assert 'FINAL_STATUS=FAIL_FINAL_LIVE_UI_V3_FUI8_ROLLED_BACK' in s


def test_fui8_cutover_acceptance_matches_final_v3_contract():
    s=(ROOT/"deploy/final_live_ui_v3_fui8/cutover.sh").read_text()
    for token in (
        '/static/app.js?v=10a37',
        '/static/app.css?v=10a33',
        '/api/v3/live-root',
        'SPOT_V4_LIVE_ROOT_COMPACT_V1',
        'max_sections"]==3',
        'deep_actions"]==["detection","structure","targets"]',
        'Show Detection Evidence',
        'Show Full Structure',
        'Show Extended Targets',
        'Live Monitor V2',
        'SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1',
    ):
        assert token in s
    assert 'Sonar · Recent Strong Detections' in s
    assert 'assert forbidden not in html' in s


def test_fui8_cutover_has_only_correct_loopback_port():
    s=(ROOT/"deploy/final_live_ui_v3_fui8/cutover.sh").read_text()
    assert '127.0.0.1:8877' in s
    assert '127.0.0.1:877/' not in s


def test_fui8_cutover_preserves_trading_safety_boundaries():
    s=(ROOT/"deploy/final_live_ui_v3_fui8/cutover.sh").read_text()
    for token in (
        'BS_CHANGE=NO',
        'READY_CHANGE=NO',
        'PAPER_CHANGE=NO',
        'TELEGRAM_CHANGE=NO',
        'BE_CHANGE=NO',
        'LIVE_ORDER_CHANGE=NO',
        'NEW_SCHEDULER=NO',
        'GATE_CHANGE=NO',
        'spot-v4-unified-bs-v1.timer',
        'spot-v4-canonical-signal-dev-paper-v1.timer',
        'BE_TIMERS_ENABLED=0',
    ):
        assert token in s


def test_fui8_cutover_success_footer_and_receipt_paths_are_explicit():
    s=(ROOT/"deploy/final_live_ui_v3_fui8/cutover.sh").read_text()
    assert 'SPOT_V4_FINAL_LIVE_UI_V3_FUI8-' in s
    assert 'deploy.receipt.txt' in s
    assert 'rollback.sh' in s
    assert 'FINAL_STATUS=PASS_FINAL_LIVE_UI_V3_FUI8_EXACT_SHA_CUTOVER' in s
