from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy/live_ui_r2_ui8/cutover.sh"


def _text():
    return SCRIPT.read_text(encoding="utf-8")


def test_ui8_cutover_is_root_only_exact_sha_and_self_verifying():
    text = _text()
    assert '[[ "$(id -u)" -eq 0 ]]' in text
    assert "EXACT_GIT_SHA_REQUIRED" in text
    assert 'SCRIPT_REL=deploy/live_ui_r2_ui8/cutover.sh' in text
    assert 'EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"' in text
    assert 'ACTUAL_SCRIPT_BLOB="$(gitc hash-object "$0")"' in text
    assert "CUTOVER_SCRIPT_EXACT_SHA=PASS" in text


def test_ui8_cutover_is_presentation_only_and_has_rollback():
    text = _text()
    assert 'systemctl restart fresh-rotation-web.service' in text
    assert 'systemctl restart spot-v4-unified-bs-v1' not in text
    assert 'systemctl restart spot-v4-canonical-signal-dev-paper-v1' not in text
    assert 'bottrade-execute*.timer' in text
    assert 'ROLLBACK_SCRIPT="$DEPLOY_DIR/rollback.sh"' in text
    assert "AUTO ROLLBACK" in text
    assert "FINAL_STATUS=FAIL_UI8_ROLLED_BACK" in text


def test_ui8_cutover_builds_immutable_exact_git_release_with_full_parity():
    text = _text()
    assert 'gitc archive "$SHA" spot_v4_web' in text
    assert 'gitc ls-tree -r --name-only "$SHA" -- spot_v4_web' in text
    assert 'STAGE_PARITY=' in text
    assert 'RELEASE_PARITY=' in text
    assert 'RELEASE="$PRES/releases/$SHA"' in text
    assert 'mv -Tf "$CURRENT.new" "$CURRENT"' in text
    assert "RUNTIME_SOURCE_PARITY=PASS" in text


def test_ui8_cutover_accepts_all_revision2_surfaces():
    text = _text()
    for token in (
        "Sonar · Recent Strong Detections",
        "Rotation / Replacement Review",
        "Load Deep Detail",
        "Expand All",
        "/static/app.js?v=10a28",
        "/api/v2/market-movers/live?top_n=10",
        "/api/v2/candidate-detail/",
        "candidateHumanReadableDetailText",
        "/observation",
        "/performance",
        "/research",
        "/sonar",
    ):
        assert token in text
    assert "browser_binance_connections" in text
    assert "max_event_age_ms" in text


def test_ui8_cutover_records_pre_and_post_latency_and_final_receipt():
    text = _text()
    assert "PRE_LATENCY" in text
    assert "POST_LATENCY" in text
    assert "CURRENT_RELEASE=$RELEASE" in text
    assert "ROLLBACK_SCRIPT=$ROLLBACK_SCRIPT" in text
    assert "FINAL_STATUS=PASS_LIVE_UI_R2_UI8_EXACT_SHA_CUTOVER" in text


def test_ui8_release_permissions_use_valid_recursive_directory_mode():
    text = _text()
    assert 'chmod -R a+rX,go-w "$RELEASE"' in text
    assert 'a+rH' not in text


def test_ui8_precutover_failure_reports_no_runtime_change():
    text = _text()
    assert "FAIL_UI8_PRECUTOVER_NO_RUNTIME_CHANGE" in text
    assert 'if [[ "$CUTOVER_STARTED" -eq 1' in text
    assert "FAIL_UI8_ROLLED_BACK" in text
