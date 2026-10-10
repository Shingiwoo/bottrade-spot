"""P4 S4 read-only compact Alert pagination and Focused actions."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"spot_v4_web"/"static"
H=(ROOT/"index.html").read_text()
C=(ROOT/"app.css").read_text()
J=(ROOT/"app.js").read_text()
W=(ROOT/"candidate.html").read_text()

def test_mover_and_alert_exact_same_type_scale():
    for scale in ("9px","8px","10px"):
        assert "--ops-mover-alert-type-size: "+scale in C
    assert ".ops-trio .ops-alert-card dt" in C
    assert ".ops-trio .ops-alert-card dd" in C
    assert "font-size: var(--ops-mover-alert-type-size)" in C
    assert "align-self: stretch;" in C

def test_pager_keeps_full_active_feed_and_detail():
    for identifier in ("liveAlertPager","liveAlertPrevBtn","liveAlertNextBtn","liveAlertPageStatus"):
        assert 'id="'+identifier+'"' in H
    assert "const LIVE_ALERT_PAGE_SIZE = 3;" in J
    assert "activeRows.slice(start, start + LIVE_ALERT_PAGE_SIZE)" in J
    assert "renderCustomSignalFeed(state.customSignalPayload)" in J
    assert "moveLiveAlertPage(-1)" in J and "moveLiveAlertPage(1)" in J
    assert "openLiveAlertDetail(row)" in J
    assert "/api/v2/custom-signal/feed?limit=20" in J

def test_focused_table_cell_geometry_and_non_mutating_dialog_open():
    assert 'className = "focused-action-stack"' in J
    assert 'className = "focused-action-icons"' in J
    assert "actionStack.append(detailsButton, actionIcons)" in J
    assert "actionIcons.append(editButton, stopButton)" in J
    assert 'if (event.target?.closest?.("button")) return;' in J
    assert "openFocusedPositionEditDialog(row)" in J
    assert "openFocusedPositionStopDialog(row)" in J
    assert "display: table-cell;" in C
    assert "height: 32px; min-height: 32px" in C
    assert ".ops-trio .focused-action-icons .btn:focus-visible" in C

def test_shared_global_css_cache_key():
    v="spot-p23-trading-lane-board-six-col-20261010-s5"
    assert "/static/app.css?v="+v in H
    assert "/static/app.css?v="+v in W
    assert "/static/app.js?v="+v in H
