from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "wof6_focused_watch_only" / "cutover.sh"
GUARD = ROOT / "deploy" / "wof6_focused_watch_only" / "provenance_guard.py"


def _text() -> str:
    return CUTOVER.read_text(encoding="utf-8")


def test_wof6_cutover_is_root_exact_sha_and_git_first() -> None:
    text = _text()
    assert "ROOT_REQUIRED" in text
    assert "EXACT_GIT_SHA_REQUIRED" in text
    assert "SOURCE_HEAD_MISMATCH" in text
    assert "SOURCE_WORKTREE_DIRTY" in text
    assert "--scope-tree spot_v4_web" in text
    assert "CUTOVER_SCRIPT_EXACT_SHA=PASS" in text
    assert GUARD.exists()


def test_wof6_runs_final_focused_regression_before_cutover() -> None:
    text = _text()
    regression = text.index('echo "=== 3. FINAL PREDEPLOY REGRESSION ==="')
    cutover = text.index('echo "=== 8. ATOMIC PRESENTATION CUTOVER ==="')
    assert regression < cutover
    assert "test_spot_v4_focused*.py" in text
    assert "test_spot_v4_wof6_cutover_v1.py" in text
    assert "FINAL_PREDEPLOY_REGRESSION=PASS" in text


def test_wof6_preserves_authority_and_execution_boundaries() -> None:
    text = _text()
    for marker in (
        "READY_CHANGE=NO",
        "PAPER_CHANGE=NO",
        "CANONICAL_TELEGRAM_CHANGE=NO",
        "BE_CHANGE=NO",
        "LIVE_ORDER_CHANGE=NO",
        "NEW_SCHEDULER=NO",
        "NEW_MARKET_COLLECTOR=NO",
        "BE_TIMERS_ENABLED=0",
        "MI_RUNTIME_CHANGE=NO",
    ):
        assert marker in text


def test_wof6_migrates_only_strict_legacy_false_watch_stale_rows() -> None:
    text = _text()
    assert 'row.get("event_type")=="FOCUSED_DATA_STALE"' in text
    assert 'row.get("intelligence_summary")=="WATCH ONLY"' in text
    assert '"WATCH_ONLY_HAS_NO_POSITION_TRUTH" in list(row.get("reason_codes") or [])' in text
    assert 'row.get("current_return_pct") is None' in text
    assert 'row.get("mfe_pct") is None' in text
    assert 'row.get("mae_pct") is None' in text
    assert 'row.get("profit_giveback_pp") is None' in text
    assert "LEGACY_FALSE_WATCH_EVENTS_REMOVED=" in text


def test_wof6_requires_watch_event_and_demand_runtime_contracts() -> None:
    text = _text()
    assert "WOF4_DEMAND_RUNTIME_CONTRACT=PASS" in text
    assert "WOF5_EVENT_STORE_RUNTIME_CONTRACT=PASS" in text
    assert "FOCUSED_WATCH_IGNITION_READY" in text
    assert "FOCUSED_WATCH_IGNITION_ACTIVE" in text
    assert "FOCUSED_WATCH_SETUP_DEGRADED" in text
    assert "FOCUSED_WATCH_DATA_STALE" in text
    assert "SPOT_FOCUSED_POSITIONS" in text
    assert "CURRENT_MONITORED" in text
    assert 'row["priority_hint"]==20' in text


def test_wof6_ui_acceptance_uses_wof5_asset_and_stale_semantics() -> None:
    text = _text()
    assert "/static/app.js?v=wof5v1" in text
    assert "/static/app.css?v=wof5v1" in text
    assert "WATCH ONLY · OBSERVER STALE" in text
    assert 'liveAlertDetailItem("Position Type", row.position_type)' in text


def test_wof6_auto_rollback_restores_presentation_event_and_demand_artifacts() -> None:
    text = _text()
    start = text.index("rollback()")
    end = text.index("\n}\ntrap rollback", start)
    body = text[start:end]
    assert "systemctl stop fresh-rotation-web.service" in body
    assert 'mv -Tf "$CURRENT.rollback" "$CURRENT"' in body
    assert "live_alert_events.before.json" in body
    assert "mi_demand_latest.before.json" in body
    assert "systemctl start fresh-rotation-web.service" in body


def test_wof6_manual_rollback_is_written_before_cutover() -> None:
    text = _text()
    rollback = text.index('cat > "$ROLLBACK"')
    cutover = text.index('echo "=== 8. ATOMIC PRESENTATION CUTOVER ==="')
    assert rollback < cutover
    assert "ROLLBACK_WOF6_FOCUSED_WATCH_ONLY=PASS" in text


def test_wof6_final_status_is_explicit() -> None:
    text = _text()
    assert "FINAL_STATUS=PASS_WOF6_FOCUSED_WATCH_ONLY_EXACT_SHA_CUTOVER" in text
    assert "RUNTIME_SOURCE_PARITY=" in text
    assert "DEPLOYMENT_RECEIPT=" in text


def test_wof6_stop_writer_waits_for_systemd_inactive_state() -> None:
    text = _text()
    assert "wait_inactive()" in text
    assert 'systemctl show fresh-rotation-web.service -p ActiveState --value' in text
    step = text.index('echo "=== 7. STOP WRITER / MIGRATE LEGACY FALSE WATCH EVENTS ==="')
    stopped_flag = text.index("SERVICE_STOPPED=1", step)
    stop = text.index("systemctl stop fresh-rotation-web.service", stopped_flag)
    wait = text.index("wait_inactive", stop)
    passed = text.index('echo "FRESH_ROTATION_WEB_STOPPED=PASS"', wait)
    migrate = text.index("LEGACY_REMOVED=0", passed)
    assert step < stopped_flag < stop < wait < passed < migrate


def test_wof6_stop_wait_emits_timeout_diagnostic() -> None:
    text = _text()
    assert "FRESH_ROTATION_WEB_STOP_TIMEOUT_ACTIVE_STATE=" in text
