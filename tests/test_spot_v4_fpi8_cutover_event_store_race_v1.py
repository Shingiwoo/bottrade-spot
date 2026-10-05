from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "fpi8_focused_events_live_alert" / "cutover.sh"


def _script() -> str:
    return CUTOVER.read_text(encoding="utf-8")


def test_acceptance_waits_for_event_store_after_observer_fresh() -> None:
    text = _script()
    observer = text.index('echo "FOCUSED_COMPACT_OBSERVER_FIRST_CYCLE=PASS"')
    event_wait = text.index("wait_fpi8_event_store", observer)
    event_ready = text.index('echo "FPI8_EVENT_STORE_FIRST_CYCLE_READY=PASS"', event_wait)
    event_copy = text.index('cp -a "$FOCUSED_EVENT_FILE" "$DEPLOY_DIR/focused-events.after.json"', event_ready)
    assert observer < event_wait < event_ready < event_copy


def test_event_store_wait_validates_shadow_authority_contract() -> None:
    text = _script()
    start = text.index("wait_fpi8_event_store()")
    end = text.index("\n}\n\nrollback()", start)
    body = text[start:end]
    assert "SPOT_V4_FOCUSED_POSITION_EVENT_PROJECTION_SHADOW_V1" in body
    assert 'x.get("shadow_only") is not True' in body
    assert 'x.get("decision_authority") != "NONE_CANONICAL"' in body
    assert 'x.get("execution_effect") != "NONE"' in body


def test_auto_rollback_kills_fpi8_writer_before_event_cleanup() -> None:
    text = _script()
    start = text.index("rollback()")
    end = text.index("\n}\ntrap rollback", start)
    body = text[start:end]
    restart = body.index("systemctl restart fresh-rotation-web.service")
    restore = body.index('cp -a "$DEPLOY_DIR/live_alert_events.before.json" "$FOCUSED_EVENT_FILE"')
    remove = body.index('rm -f "$FOCUSED_EVENT_FILE"')
    assert restart < restore
    assert restart < remove


def test_manual_rollback_kills_writer_before_event_cleanup() -> None:
    text = _script()
    start = text.index('cat > "$ROLLBACK" <<EOF2')
    end = text.index("\nEOF2\n", start) + 1
    body = text[start:end]
    restart = body.index("systemctl restart fresh-rotation-web.service")
    restore = body.index('cp -a "\\$EVENT_BACKUP" "\\$FOCUSED_EVENT_FILE"')
    remove = body.index('rm -f "\\$FOCUSED_EVENT_FILE"')
    assert restart < restore
    assert restart < remove


def test_orphan_event_store_requires_old_runtime_without_fpi8() -> None:
    text = _script()
    assert 'if [[ -f "$OLD/spot_v4_web/focused_position_events.py" ]]; then' in text
    assert "EVENT_FILE_ORPHANED=1" in text
    cleanup = text.index('if [[ "$EVENT_FILE_ORPHANED" -eq 1 ]]; then')
    cutover = text.index('echo "=== 6. ATOMIC PRESENTATION CUTOVER ==="')
    assert cleanup < cutover
    assert 'echo "PREEXISTING_FPI8_EVENT_RESIDUE_CLEANED=YES"' in text
