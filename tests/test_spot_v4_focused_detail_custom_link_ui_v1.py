from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_focused_detail_link_button_and_manual_safety():
    html = (ROOT / "spot_v4_web/static/index.html").read_text()
    js = (ROOT / "spot_v4_web/static/app.js").read_text()
    assert html.count('id="focusedPositionDetailLinkBtn"') == 1
    assert 'Hubungkan Custom Signal</button>' in html
    assert 'Start Monitoring → buka detail posisi → Hubungkan Custom Signal' in html
    assert 'WATCH_ONLY tidak dapat ditautkan sebagai posisi beli' in html

    assert 'row.position_type === "ACTIVE_MANUAL_POSITION"' in js
    assert '&& !row.manual_custom_signal_link;' in js
    assert 'manualLink.hidden = !canLink;' in js
    assert js.count('$("focusedPositionDetailLinkBtn")?.addEventListener("click"') == 1
    handler = js[js.index('$("focusedPositionDetailLinkBtn")?.addEventListener("click"'):]
    handler = handler.split('$("focusedPositionDetailEditBtn")?.addEventListener("click"',1)[0]
    assert 'if (!row || row.position_type !== "ACTIVE_MANUAL_POSITION"' in handler
    assert '|| row.manual_custom_signal_link) return;' in handler
    assert 'closeFocusedPositionDetailDialog();' in handler
    assert 'void linkFocusedManualSignal(row);' in handler
    assert "submitFocusedPosition(" not in handler
    assert "fetch(" not in handler
    assert "sendOrder" not in handler

def test_browser_link_preserves_explicit_actual_purchase_confirmation():
    js = (ROOT / "spot_v4_web/static/app.js").read_text()
    fn = js[js.index("async function linkFocusedManualSignal(row)"):]
    fn = fn.split("\nasync function loadFocusedPositions()",1)[0]
    assert "confirmed_manual_entry: true" in fn
    assert "SUDAH dibeli manual" in fn
    assert 'result?.be_mutation !== false' in fn
    assert 'result?.created_new_position !== false' in fn

def test_detail_ui_web_release_is_presentation_only_and_exact_sha_guarded():
    script = (ROOT / "ops/spot_v4_focused_detail_link_web_release_v2.sh").read_text()
    html = (ROOT / "spot_v4_web/static/index.html").read_text()
    assert 'app.js?v=focused-link-detail-v1-20261008' in html
    assert 'ops/spot_v4_focused_detail_link_web_release_v2.sh' in script
    assert 'BASE_JS="e620ae24bd30c704770f27177bfe5d8d3ce454a5"' in script
    assert 'BASE_INDEX="987ec7725b25d86294dc315dd75048c113ddaa1c"' in script
    assert 'build_release "$local_stage/candidate"' in script
    assert 'git -c safe.directory="$REPO" -C "$REPO"' in script
    assert 'refs/remotes/origin/main' in script
    assert 'systemctl restart "$SERVICE"' in script
    assert 'bottrade-execute-custom-signal-intake.timer' not in script
    assert 'crontab' not in script
