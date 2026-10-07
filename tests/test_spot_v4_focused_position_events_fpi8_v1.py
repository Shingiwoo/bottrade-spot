from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

from spot_v4_web.focused_position_events import (
    EVENT_LABELS,
    HOLDER_EVENT_LABELS,
    WATCH_EVENT_LABELS,
    focused_live_alert_feed,
    merge_live_alert_rows,
    record_material_events,
)
from spot_v4_web.focused_position_observer import MODEL as COMPACT_MODEL


NOW = datetime(2026, 10, 5, 13, 30, tzinfo=timezone.utc)


def _row(
    state: str,
    *,
    observed_at: str,
    position_id: str = "FP-TEST-AAAUSDT-0001",
    symbol: str = "AAAUSDT",
) -> dict[str, object]:
    return {
        "focused_position_id": position_id,
        "symbol": symbol,
        "position_type": "ACTIVE_MANUAL_POSITION",
        "observed_at": observed_at,
        "data_quality": "DATA_STALE" if state == "DATA_STALE" else "FRESH",
        "internal_state": state,
        "ui_state_shadow": {
            "SECOND_IGNITION_ACTIVE": "EXTEND",
            "PROFIT_PROTECTION": "PROTECT",
            "HOLD_DEGRADED": "EXIT WARN",
            "EXIT_WARNING": "EXIT WARN",
            "INVALID": "EXIT",
            "DATA_STALE": "WATCH",
        }.get(state, "HOLD"),
        "intelligence_summary": state.replace("_", " "),
        "confidence": "MEDIUM",
        "reason_codes": [f"REASON_{state}"],
        "sonar_state": "ARMED",
        "continuation": "SECOND_IGNITION_ACTIVE" if state == "SECOND_IGNITION_ACTIVE" else None,
        "current_return_pct": 4.5,
        "mfe_pct": 8.0,
        "mae_pct": -1.2,
        "profit_giveback_pp": 3.5,
        "shadow_only": True,
        "automatic_promotion": False,
        "recommendation": None,
        "user_visible_action": None,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _snapshot(state: str, *, when: datetime) -> dict[str, object]:
    observed = when.isoformat().replace("+00:00", "Z")
    return {
        "model": COMPACT_MODEL,
        "schema_version": "1.0.0",
        "status": "FRESH",
        "observed_at": observed,
        "active_count": 1,
        "error_count": 0,
        "rows": [_row(state, observed_at=observed)],
        "errors": [],
        "cadence_target_seconds": 60,
        "shadow_only": True,
        "automatic_promotion": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "browser_binance_connections": 0,
        "new_market_collector": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _write_snapshot(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_first_observation_is_baseline_not_alert(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    out = record_material_events(
        event_path,
        _snapshot("HOLD_DEGRADED", when=NOW),
        now=NOW,
    )
    assert out["new_event_count"] == 0
    assert out["rows"] == []
    cursor = out["cursor"]["FP-TEST-AAAUSDT-0001"]
    assert cursor["material_event_type"] == "FOCUSED_EXIT_WARNING"


@pytest.mark.parametrize(
    ("state", "event_type", "label"),
    [
        ("SECOND_IGNITION_ACTIVE", "FOCUSED_SECOND_IGNITION", "SECOND IGNITION"),
        ("PROFIT_PROTECTION", "FOCUSED_PROTECT", "PROTECT"),
        ("HOLD_DEGRADED", "FOCUSED_EXIT_WARNING", "EXIT WARN"),
        ("INVALID", "FOCUSED_EXIT_RECOMMENDED", "EXIT"),
        ("DATA_STALE", "FOCUSED_DATA_STALE", "DATA STALE"),
    ],
)
def test_only_material_transition_projects_live_alert_event(
    tmp_path: Path,
    state: str,
    event_type: str,
    label: str,
) -> None:
    event_path = tmp_path / "events.json"
    record_material_events(event_path, _snapshot("HOLD_HEALTHY", when=NOW), now=NOW)
    later = NOW + timedelta(minutes=1)
    out = record_material_events(event_path, _snapshot(state, when=later), now=later)

    assert out["new_event_count"] == 1
    row = out["rows"][0]
    assert row["event_type"] == event_type
    assert row["event_label"] == label
    assert row["badge"] == "FOCUSED POSITION · MANUAL"
    assert row["alert_type"] == "FOCUSED_POSITION_EVENT"
    assert row["source"] == "FOCUSED_POSITION_MANUAL_EVENT"
    assert row["telegram"] == {"action": "DISABLED", "reason": "FPI_V1_UI_ONLY"}
    assert row["shadow_only"] is True
    assert row["automatic_promotion"] is False
    assert row["decision_authority"] == "NONE_CANONICAL"
    assert row["execution_effect"] == "NONE"
    assert row["canonical_signal"] is False
    assert row["signal_dev_signal"] is False
    assert row["ready_mutation"] is False
    assert row["paper_mutation"] is False
    assert row["canonical_telegram_signal_mutation"] is False
    assert row["be_mutation"] is False
    assert row["live_order_change"] is False
    assert row["browser_binance_connections"] == 0


def test_same_material_state_does_not_spam_and_reentry_can_emit_again(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    record_material_events(event_path, _snapshot("HOLD_HEALTHY", when=NOW), now=NOW)

    t1 = NOW + timedelta(minutes=1)
    first = record_material_events(event_path, _snapshot("SECOND_IGNITION_ACTIVE", when=t1), now=t1)
    assert first["new_event_count"] == 1

    t2 = NOW + timedelta(minutes=2)
    same = record_material_events(event_path, _snapshot("SECOND_IGNITION_ACTIVE", when=t2), now=t2)
    assert same["new_event_count"] == 0
    assert len(same["rows"]) == 1

    t3 = NOW + timedelta(minutes=3)
    neutral = record_material_events(event_path, _snapshot("HOLD_HEALTHY", when=t3), now=t3)
    assert neutral["new_event_count"] == 0

    t4 = NOW + timedelta(minutes=4)
    second = record_material_events(event_path, _snapshot("SECOND_IGNITION_ACTIVE", when=t4), now=t4)
    assert second["new_event_count"] == 1
    assert len(second["rows"]) == 2
    assert second["rows"][0]["event_id"] != second["rows"][1]["event_id"]


def test_warning_family_does_not_duplicate_hold_degraded_to_exit_warning(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    record_material_events(event_path, _snapshot("HOLD_HEALTHY", when=NOW), now=NOW)

    t1 = NOW + timedelta(minutes=1)
    first = record_material_events(event_path, _snapshot("HOLD_DEGRADED", when=t1), now=t1)
    assert first["new_event_count"] == 1

    t2 = NOW + timedelta(minutes=2)
    same_family = record_material_events(event_path, _snapshot("EXIT_WARNING", when=t2), now=t2)
    assert same_family["new_event_count"] == 0
    assert len(same_family["rows"]) == 1


def test_nonmaterial_transition_does_not_project_event(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    record_material_events(event_path, _snapshot("HOLD_HEALTHY", when=NOW), now=NOW)
    later = NOW + timedelta(minutes=1)
    out = record_material_events(event_path, _snapshot("HOLD_STALLED", when=later), now=later)
    assert out["new_event_count"] == 0
    assert out["rows"] == []


def test_stale_observer_snapshot_projects_ui_only_data_stale(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    compact_path = tmp_path / "compact.json"
    old = NOW - timedelta(minutes=5)
    baseline = _snapshot("HOLD_HEALTHY", when=old)
    record_material_events(event_path, baseline, now=old)
    _write_snapshot(compact_path, baseline)

    feed = focused_live_alert_feed(
        event_path=event_path,
        compact_snapshot_path=compact_path,
        limit=20,
        now=NOW,
    )

    assert feed["status"] == "STALE"
    assert feed["snapshot_status"] == "STALE"
    assert feed["telegram_delivery"] is False
    assert feed["decision_authority"] == "NONE_CANONICAL"
    assert feed["execution_effect"] == "NONE"
    assert feed["browser_binance_connections"] == 0
    assert len(feed["rows"]) == 1
    row = feed["rows"][0]
    assert row["event_type"] == "FOCUSED_DATA_STALE"
    assert row["synthetic_stale_projection"] is True
    assert row["reason_codes"] == ["FOCUSED_OBSERVER_SNAPSHOT_STALE"]


def test_stopped_position_history_is_hidden_from_live_but_retained_as_evidence(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    compact_path = tmp_path / "compact.json"
    record_material_events(event_path, _snapshot("HOLD_HEALTHY", when=NOW), now=NOW)
    later = NOW + timedelta(minutes=1)
    transition = _snapshot("EXIT_WARNING", when=later)
    stored = record_material_events(event_path, transition, now=later)
    assert stored["event_count"] == 1
    _write_snapshot(compact_path, transition)

    feed = focused_live_alert_feed(
        event_path=event_path,
        compact_snapshot_path=compact_path,
        limit=20,
        now=later,
        active_position_ids=set(),
        active_position_filter_status="ACTIVE_REGISTRY_FRESH",
    )

    assert feed["rows"] == []
    assert feed["event_count"] == 0
    assert feed["stored_event_count"] == 1
    assert feed["inactive_event_suppressed_count"] == 1
    assert feed["active_position_count"] == 0
    assert feed["active_position_filter_status"] == "ACTIVE_REGISTRY_FRESH"
    assert json.loads(event_path.read_text())["event_count"] == 1


def test_active_position_history_remains_visible_in_live_feed(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    compact_path = tmp_path / "compact.json"
    record_material_events(event_path, _snapshot("HOLD_HEALTHY", when=NOW), now=NOW)
    later = NOW + timedelta(minutes=1)
    transition = _snapshot("EXIT_WARNING", when=later)
    record_material_events(event_path, transition, now=later)
    _write_snapshot(compact_path, transition)

    feed = focused_live_alert_feed(
        event_path=event_path,
        compact_snapshot_path=compact_path,
        limit=20,
        now=later,
        active_position_ids={"FP-TEST-AAAUSDT-0001"},
        active_position_filter_status="ACTIVE_REGISTRY_FRESH",
    )

    assert len(feed["rows"]) == 1
    assert feed["rows"][0]["focused_position_id"] == "FP-TEST-AAAUSDT-0001"
    assert feed["inactive_event_suppressed_count"] == 0
    assert feed["active_position_count"] == 1


def test_custom_and_focused_rows_are_presentation_union_only() -> None:
    custom = {
        "model": "SPOT_V4_CUSTOM_SIGNAL_FEED_V1",
        "status": "FRESH",
        "rows": [{
            "public_signal_id": "CS-1",
            "symbol": "BBBUSDT",
            "updated_at": "2026-10-05T13:29:00Z",
            "alert_type": "CUSTOM_PLAN",
        }],
        "evaluation": {},
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "signal_dev_mixed": False,
    }
    focused = {
        "model": "SPOT_V4_FOCUSED_POSITION_LIVE_ALERT_FEED_SHADOW_V1",
        "status": "FRESH",
        "rows": [{
            "public_signal_id": "FPIE-1",
            "symbol": "AAAUSDT",
            "last_event_at": "2026-10-05T13:30:00Z",
            "alert_type": "FOCUSED_POSITION_EVENT",
        }],
        "shadow_only": True,
        "automatic_promotion": False,
        "telegram_delivery": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "canonical_signal_mixed": False,
        "signal_dev_mixed": False,
    }

    out = merge_live_alert_rows(custom, focused, limit=20)
    assert [row["public_signal_id"] for row in out["rows"]] == ["FPIE-1", "CS-1"]
    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"
    assert out["signal_dev_mixed"] is False
    assert out["focused_events_included"] is True
    assert out["focused_event_badge"] == "FOCUSED POSITION · MANUAL"
    assert out["focused_event_telegram_delivery"] is False
    assert out["focused_event_decision_authority"] == "NONE_CANONICAL"
    assert out["focused_event_canonical_signal_mixed"] is False


def test_event_taxonomy_preserves_fpi8_holder_scope_and_adds_separate_watch_scope() -> None:
    assert HOLDER_EVENT_LABELS == {
        "FOCUSED_SECOND_IGNITION": "SECOND IGNITION",
        "FOCUSED_PROTECT": "PROTECT",
        "FOCUSED_EXIT_WARNING": "EXIT WARN",
        "FOCUSED_EXIT_RECOMMENDED": "EXIT",
        "FOCUSED_DATA_STALE": "DATA STALE",
    }
    assert WATCH_EVENT_LABELS == {
        "FOCUSED_WATCH_IGNITION_READY": "IGNITION READY",
        "FOCUSED_WATCH_IGNITION_ACTIVE": "IGNITION ACTIVE",
        "FOCUSED_WATCH_SETUP_DEGRADED": "SETUP DEGRADED",
        "FOCUSED_WATCH_DATA_STALE": "WATCH DATA STALE",
    }
    assert EVENT_LABELS == {**HOLDER_EVENT_LABELS, **WATCH_EVENT_LABELS}


def test_frontend_marks_focused_events_manual_and_ui_only() -> None:
    root = Path(__file__).resolve().parents[1]
    js = (root / "spot_v4_web" / "static" / "app.js").read_text(encoding="utf-8")
    css = (root / "spot_v4_web" / "static" / "app.css").read_text(encoding="utf-8")

    assert 'type === "FOCUSED_POSITION_EVENT"' in js
    assert 'return "FOCUSED POSITION · MANUAL"' in js
    assert 'return "UI ONLY"' in js
    assert 'row?.event_label || "FOCUSED UPDATE"' in js
    assert "live-alert-family-focused" in js
    assert ".live-alert-family-focused" in css
    assert "canonical signal" not in js[js.index("function liveAlertFamily"):js.index("function liveAlertBannerSummary")]


def test_app_feed_endpoint_merges_focused_events_without_authority_change(monkeypatch) -> None:
    from spot_v4_web import app as web_app

    monkeypatch.setattr(
        web_app,
        "custom_signal_feed",
        lambda root, limit: {
            "model": "SPOT_V4_CUSTOM_SIGNAL_FEED_V1",
            "schema_version": "1.0.0",
            "status": "FRESH",
            "updated_at": "2026-10-05T13:29:00Z",
            "rows": [],
            "active_alerts": [],
            "active_alert_count": 0,
            "alert_states": {},
            "evaluation": {},
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "signal_dev_mixed": False,
        },
    )
    class _FocusedStoreStub:
        def read_active(self):
            return [{"focused_position_id": "FP-ACTIVE-1", "status": "ACTIVE"}]

    monkeypatch.setattr(web_app, "_focused_position_store", lambda: _FocusedStoreStub())
    captured = {}
    def _focused_feed_stub(**kwargs):
        captured.update(kwargs)
        return {
            "model": "SPOT_V4_FOCUSED_POSITION_LIVE_ALERT_FEED_SHADOW_V1",
            "schema_version": "1.0.0",
            "status": "FRESH",
            "rows": [{
                "public_signal_id": "FPIE-ENDPOINT",
                "symbol": "AAAUSDT",
                "last_event_at": "2026-10-05T13:30:00Z",
                "alert_type": "FOCUSED_POSITION_EVENT",
                "event_label": "PROTECT",
            }],
            "shadow_only": True,
            "automatic_promotion": False,
            "telegram_delivery": False,
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "canonical_signal_mixed": False,
            "signal_dev_mixed": False,
        }
    monkeypatch.setattr(web_app, "focused_live_alert_feed", _focused_feed_stub)

    payload = web_app.custom_signal_notifications(limit=20)
    assert captured["active_position_ids"] == {"FP-ACTIVE-1"}
    assert captured["active_position_filter_status"] == "ACTIVE_REGISTRY_FRESH"
    assert payload["rows"][0]["public_signal_id"] == "FPIE-ENDPOINT"
    assert payload["focused_events_included"] is True
    assert payload["decision_authority"] == "NONE"
    assert payload["execution_effect"] == "NONE"
    assert payload["signal_dev_mixed"] is False
    assert payload["focused_event_decision_authority"] == "NONE_CANONICAL"
    assert payload["focused_event_telegram_delivery"] is False


def test_app_feed_fails_closed_for_focused_history_when_registry_unavailable(monkeypatch) -> None:
    from spot_v4_web import app as web_app

    monkeypatch.setattr(
        web_app,
        "custom_signal_feed",
        lambda root, limit: {
            "model": "SPOT_V4_CUSTOM_SIGNAL_FEED_V1",
            "schema_version": "1.0.0",
            "status": "FRESH",
            "updated_at": None,
            "rows": [],
            "active_alerts": [],
            "active_alert_count": 0,
            "alert_states": {},
            "evaluation": {},
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "signal_dev_mixed": False,
        },
    )

    class _BrokenStore:
        def read_active(self):
            raise web_app.FocusedPositionStoreError("REGISTRY_UNAVAILABLE")

    monkeypatch.setattr(web_app, "_focused_position_store", lambda: _BrokenStore())
    captured = {}

    def _focused_feed_stub(**kwargs):
        captured.update(kwargs)
        return {
            "model": "SPOT_V4_FOCUSED_POSITION_LIVE_ALERT_FEED_SHADOW_V1",
            "status": "EMPTY",
            "rows": [],
            "shadow_only": True,
            "automatic_promotion": False,
            "telegram_delivery": False,
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "canonical_signal_mixed": False,
            "signal_dev_mixed": False,
        }

    monkeypatch.setattr(web_app, "focused_live_alert_feed", _focused_feed_stub)
    payload = web_app.custom_signal_notifications(limit=20)
    assert payload["rows"] == []
    assert captured["active_position_ids"] == set()
    assert captured["active_position_filter_status"] == "ACTIVE_REGISTRY_UNAVAILABLE_FAIL_CLOSED"
