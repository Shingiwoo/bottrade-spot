from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy/fpi6_root_web_ui/cutover.sh"


def _src() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_fpi6_cutover_v2_is_root_only_and_exact_sha():
    src = _src()
    assert "ROOT_REQUIRED" in src
    assert "EXACT_GIT_SHA_REQUIRED" in src
    assert '[[ "$SHA" =~ ^[0-9a-f]{40}$ ]]' in src
    assert '[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]]' in src
    assert '[[ "$(git -C "$REPO" rev-parse origin/main)" == "$SHA" ]]' in src


def test_fpi6_cutover_v2_resolves_repo_before_git_and_uses_process_local_safe_directory():
    src = _src()
    repo_line = 'REPO="$(cd "$(dirname "$0")/../.." && pwd -P)"'
    safe_line = "export GIT_CONFIG_KEY_0=safe.directory"
    first_git = 'git -C "$REPO" rev-parse --show-toplevel'

    assert repo_line in src
    assert "export GIT_CONFIG_COUNT=1" in src
    assert safe_line in src
    assert 'export GIT_CONFIG_VALUE_0="$REPO"' in src
    assert src.index(repo_line) < src.index(safe_line) < src.index(first_git)
    assert "git config --global" not in src
    assert "FPI6_PREFLIGHT_ONLY" not in src


def test_fpi6_cutover_v2_requires_clean_reviewed_source_and_script_provenance():
    src = _src()
    for token in (
        'git -C "$REPO" diff --quiet',
        'git -C "$REPO" diff --cached --quiet',
        "SCRIPT_REL=deploy/fpi6_root_web_ui/cutover.sh",
        'EXPECTED_SCRIPT_BLOB="$(git -C "$REPO" rev-parse "$SHA:$SCRIPT_REL")"',
        'ACTUAL_SCRIPT_BLOB="$(git -C "$REPO" hash-object "$0")"',
        "CUTOVER_SCRIPT_EXACT_SHA=PASS",
    ):
        assert token in src


def test_fpi6_cutover_v2_stages_exact_full_web_tree_and_checks_parity():
    src = _src()
    assert 'git -C "$REPO" archive "$SHA" spot_v4_web | tar -x -C "$STAGE"' in src
    assert 'git -C "$REPO" ls-tree -r --name-only "$SHA" -- spot_v4_web' in src
    assert 'git -C "$REPO" show "$SHA:$rel"' in src
    assert "STAGE_PARITY=" in src
    assert "RELEASE_PARITY=" in src
    assert "RUNTIME_SOURCE_PARITY=" in src
    assert 'cp -a "$STAGE/spot_v4_web" "$RELEASE/"' in src


def test_fpi6_cutover_v2_has_atomic_cutover_and_prebuilt_rollback():
    src = _src()
    assert 'ROLLBACK="$DEPLOY_DIR/rollback.sh"' in src
    assert 'cat > "$ROLLBACK"' in src
    assert 'ln -sfn "$RELEASE" "$CURRENT.new"' in src
    assert 'mv -Tf "$CURRENT.new" "$CURRENT"' in src
    assert 'mv -Tf "$CURRENT.rollback" "$CURRENT"' in src
    assert "FAIL_FPI6_ROOT_WEB_UI_ROLLED_BACK" in src
    assert "FAIL_FPI6_ROOT_WEB_UI_PRECUTOVER_NO_RUNTIME_CHANGE" in src


def test_fpi6_cutover_v2_checks_requested_root_layout_and_compact_focused_contract():
    src = _src()
    for token in (
        "Live Alert / Signal Notifications",
        "Focused Positions",
        "Four Priority Candidates",
        "SPOT_V4_FOCUSED_POSITION_LIST_V1",
        'focused["deep_evidence_loaded"] is False',
        'focused["browser_binance_connections"]==0',
        'focused["decision_authority"]=="MANUAL_ADVISORY"',
        'focused["execution_effect"]=="NONE"',
        "HTTP_FPI6_ACCEPTANCE=PASS",
    ):
        assert token in src
    assert 'live < focused < priority' in src or 'live < fpos < priority' in src


def test_fpi6_cutover_v2_preserves_bs_paper_alert_be_and_browser_boundaries():
    src = _src()
    for token in (
        "spot-v4-unified-bs-v1.timer",
        "spot-v4-canonical-signal-dev-paper-v1.timer",
        "spot-v4-custom-signal-v1.timer",
        "BE_TIMERS_ENABLED=0",
        "UNIFIED_BS_RESTART=NO",
        "SIGNAL_DEV_RESTART=NO",
        "CUSTOM_SIGNAL_RESTART=NO",
        "MI_RESTART=NO",
        "BROWSER_BINANCE_CONNECTIONS=0",
        "READY_MUTATION=NO",
        "PAPER_MUTATION=NO",
        "CANONICAL_TELEGRAM_MUTATION=NO",
        "BE_MUTATION=NO",
        "LIVE_ORDER_CHANGE=NO",
    ):
        assert token in src
    assert "stream.binance.com" in src
    assert "! grep -Fq -- 'stream.binance.com'" in src


def test_fpi6_cutover_v2_receipt_and_success_status_are_explicit():
    src = _src()
    assert "SPOT_V4_FPI6_ROOT_WEB_UI-" in src
    assert "deploy.receipt.txt" in src
    assert "rollback.sh" in src
    assert "FINAL_STATUS=PASS_FPI6_ROOT_WEB_UI_EXACT_SHA_CUTOVER" in src


def test_fpi6_cutover_v2_braces_adjacent_shell_variables():
    src = _src()
    expected = "spot_v4_fpi6_root_web_ui_" + chr(36) + "{SHORT}_" + chr(36) + "{STAMP}"
    assert expected in src
    assert "$SHORT_" not in src


def test_fpi6_cutover_v2_requires_two_column_desktop_and_mobile_stack():
    src = _src()
    for token in (
        "fpi6b1",
        'class="alert-focused-grid"',
        ".alert-focused-grid",
        "grid-template-columns: repeat(2, minmax(0, 1fr));",
        "@media (max-width: 980px)",
    ):
        assert token in src


def test_fpi6_cutover_v2_requires_modal_option_tooltip_contract():
    src = _src()
    for token in (
        "focusedPositionTypeHelp",
        "focusedPositionModeHelp",
        "syncFocusedSelectHelp",
        ".focused-field-help::after",
    ):
        assert token in src


def test_fpi6_cutover_v2_requires_edit_and_stop_monitoring_actions():
    src = _src()
    for token in (
        "<th>Action</th>",
        "focusedPositionEditDialog",
        "focusedPositionStopDialog",
        "submitFocusedPositionEdit",
        "submitFocusedPositionStop",
        "ROTATE_TO_STRONGER_COIN",
        ".focused-edit-btn",
        ".focused-stop-btn",
    ):
        assert token in src


def test_fpi6_cutover_v2_requires_compact_columns_and_two_line_wib_time():
    src = _src()
    for token in (
        "fpi6b1",
        "min-width: 660px;",
        ".focused-updated-cell",
        ".focused-updated-date",
        ".focused-updated-time",
        "focusedUpdatedParts",
        'join(".") + " WIB"',
    ):
        assert token in src


def test_fpi6_cutover_v2_requires_no_horizontal_scroll_focused_table():
    src = _src()
    for token in (
        "fpi6b1",
        "overflow-x: hidden;",
        "min-width: 0;",
        "flex-direction: column;",
        "min-width: 24px;",
    ):
        assert token in src
    assert "grep -Fq -- 'min-width: 660px;'" in src
    assert "grep -Fq -- 'min-width: 620px;'" in src


def test_fpi6_cutover_v2_requires_compact_shadow_intelligence_observer():
    src = _src()
    for token in (
        "fpi6b1",
        "focused_position_observer.py",
        "FOCUSED_COMPACT_OBSERVER_FIRST_CYCLE=PASS",
        "intelligence_snapshot_status",
        "SHADOW_FRESH",
        "shadow_ui_state",
        "automatic_promotion",
        "observer_cadence_seconds",
        "SHADOW · WARMING UP",
        ".focused-shadow-state",
        '[data-state="EXTEND"]',
        '[data-state="EXIT_WARN"]',
    ):
        assert token in src
