from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "scripts/spot_v4_custom_signal_tracker_v1.py"
NOW = datetime(2026, 10, 4, 1, 0, tzinfo=UTC)


def _tracker():
    spec = importlib.util.spec_from_file_location("spot_v4_custom_signal_tracker_v1_m6", TRACKER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _write_context(path: Path, *, observed_at=None, macro_as_of=None, authority="NONE", status="AVAILABLE"):
    observed_at = observed_at or NOW - timedelta(seconds=25)
    macro_as_of = macro_as_of or observed_at
    payload = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.5.0",
        "observed_at": observed_at.isoformat().replace("+00:00", "Z"),
        "current_macro_context": {
            "schema": "SPOT_V4_CURRENT_MACRO_CONTEXT_V1",
            "schema_version": "1.0.0",
            "macro_context_id": "CMC-M6",
            "status": status,
            "as_of_timestamp": macro_as_of.isoformat().replace("+00:00", "Z"),
            "as_of_wib": "2026-10-04T07:59:35+07:00",
            "weekly_regime": "MIXED",
            "macro_alignment": "NEUTRAL",
            "event_risk": "HIGH",
            "next_event_name": "CPI",
            "next_event_at_wib": "2026-10-04T19:30:00+07:00",
            "minutes_to_event": 690,
            "pre_priced_state": "PARTIALLY_PRICED",
            "reaction_timing": "PRE_PRICED",
            "catalyst_state": "UNRESOLVED",
            "btc_path_state": "KEEP",
            "source_complete": True,
            "degraded_sources": [],
            "decision_authority": authority,
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_m6_captures_bounded_causal_macro_context(tmp_path: Path):
    tracker = _tracker()
    path = tmp_path / "latest.json"
    _write_context(path)
    ctx = tracker._macro_alert_context(now=NOW, source_path=path)

    assert ctx["model"] == "SPOT_V4_MACRO_ALERT_CONTEXT_V1"
    assert ctx["status"] == "AVAILABLE"
    assert ctx["source_macro_context_id"] == "CMC-M6"
    assert ctx["event_risk"] == "HIGH"
    assert ctx["next_event_name"] == "CPI"
    assert ctx["minutes_to_event"] == 690
    assert ctx["source_age_seconds"] == 25.0
    assert ctx["decision_authority"] == "NONE"
    assert ctx["ready_effect"] == "NONE"
    assert ctx["execution_effect"] == "NONE"
    assert ctx["trigger_authority"] == "NONE"


def test_m6_future_macro_context_fails_open_unavailable(tmp_path: Path):
    tracker = _tracker()
    path = tmp_path / "latest.json"
    _write_context(path, observed_at=NOW + timedelta(seconds=1), macro_as_of=NOW)
    ctx = tracker._macro_alert_context(now=NOW, source_path=path)
    assert ctx["status"] == "UNAVAILABLE"
    assert ctx["degraded_sources"] == ["UNIFIED_MARKET_CONTEXT_FROM_FUTURE"]


def test_m6_unsafe_macro_authority_fails_open_unavailable(tmp_path: Path):
    tracker = _tracker()
    path = tmp_path / "latest.json"
    _write_context(path, authority="TRADING")
    ctx = tracker._macro_alert_context(now=NOW, source_path=path)
    assert ctx["status"] == "UNAVAILABLE"
    assert ctx["degraded_sources"] == ["CURRENT_MACRO_CONTEXT_AUTHORITY_INVALID"]
    assert ctx["trigger_authority"] == "NONE"


def test_m6_binds_context_only_after_existing_trigger_count_increases(tmp_path: Path):
    tracker = _tracker()
    path = tmp_path / "latest.json"
    _write_context(path)

    armed = {"trigger_count": 0}
    assert tracker._bind_macro_context_after_trigger(
        armed, prior_trigger_count=0, now=NOW, source_path=path
    ) is False
    assert "macro_context_at_trigger" not in armed

    triggered = {"trigger_count": 1}
    assert tracker._bind_macro_context_after_trigger(
        triggered, prior_trigger_count=0, now=NOW, source_path=path
    ) is True
    assert triggered["macro_context_at_trigger"]["source_macro_context_id"] == "CMC-M6"


def test_m6_telegram_event_contains_macro_event_risk_and_next_event(tmp_path: Path):
    tracker = _tracker()
    path = tmp_path / "latest.json"
    _write_context(path)
    ctx = tracker._macro_alert_context(now=NOW, source_path=path)
    record = {
        "public_signal_id": "CS#M60001",
        "symbol": "TESTUSDT",
        "alert_type": "BS_CONDITION",
        "state": "TRIGGERED",
        "trigger_count": 1,
        "triggered_at": tracker._iso(NOW),
        "preset": "RETEST_READY",
        "expected_blocker_code": "WAIT_RETEST",
        "opportunity_id": "UO-M6",
        "last_condition_detail": [{
            "current_disposition": "NEAR_ENTRY",
            "current_blocker_code": None,
            "current_next_condition": "WATCH_RETEST",
        }],
        "macro_context_at_trigger": ctx,
    }
    text = tracker._telegram_text(record)
    assert "Macro @ Trigger:" in text
    assert "AVAILABLE · MIXED" in text
    assert "Event Risk: <b>HIGH</b>" in text
    assert "Next Event: <b>CPI · 690m</b>" in text
    assert "Macro As-Of WIB:" in text
    assert "Decision Authority: <b>NONE</b>" in text
    assert "Execution Effect: <b>NONE</b>" in text


def test_m6_unavailable_macro_is_explicit_in_triggered_notification(tmp_path: Path):
    tracker = _tracker()
    missing = tmp_path / "missing.json"
    ctx = tracker._macro_alert_context(now=NOW, source_path=missing)
    record = {
        "public_signal_id": "CS#M60002",
        "symbol": "TESTUSDT",
        "alert_type": "PRICE",
        "state": "TRIGGERED",
        "trigger_count": 1,
        "triggered_at": tracker._iso(NOW),
        "condition": "ABOVE",
        "threshold": {"price": 1.0},
        "macro_context_at_trigger": ctx,
    }
    text = tracker._telegram_text(record)
    assert "Macro @ Trigger: <b>UNAVAILABLE</b>" in text
    assert "Macro Source: <code>UNIFIED_MARKET_CONTEXT_UNAVAILABLE</code>" in text


def test_m6_feed_exposes_frozen_trigger_context(tmp_path: Path):
    tracker = _tracker()
    ctx = {
        "model": "SPOT_V4_MACRO_ALERT_CONTEXT_V1",
        "status": "AVAILABLE",
        "event_risk": "HIGH",
        "next_event_name": "CPI",
        "decision_authority": "NONE",
        "ready_effect": "NONE",
        "execution_effect": "NONE",
        "trigger_authority": "NONE",
    }
    row = {
        "public_signal_id": "CS#M60003",
        "custom_signal_id": "M6-3",
        "symbol": "TESTUSDT",
        "alert_type": "PRICE",
        "state": "TRIGGERED",
        "tracker_state": "NOTIFICATION_ONLY_TERMINAL",
        "trigger_count": 1,
        "triggered_at": tracker._iso(NOW),
        "last_event_at": tracker._iso(NOW),
        "updated_at": tracker._iso(NOW),
        "macro_context_at_trigger": ctx,
    }
    feed = tracker._feed(tmp_path, [row], now=NOW)
    assert feed["rows"][0]["macro_context_at_trigger"] == ctx
    assert feed["decision_authority"] == "NONE"
    assert feed["execution_effect"] == "NONE"


def test_m6_macro_context_does_not_create_telegram_edit_by_itself():
    tracker = _tracker()
    base = {
        "state": "TRIGGERED",
        "trigger_count": 1,
        "highest_tp_hit": 0,
        "invalid_at": None,
        "cancelled_at": None,
        "expired_at": None,
        "fill_price": None,
    }
    a = dict(base, macro_context_at_trigger={"status": "AVAILABLE", "event_risk": "LOW"})
    b = dict(base, macro_context_at_trigger={"status": "AVAILABLE", "event_risk": "HIGH"})
    assert tracker._telegram_signature(a) == tracker._telegram_signature(b)


def test_m6_macro_is_not_part_of_trigger_evaluator_or_second_alert_engine():
    src = TRACKER.read_text(encoding="utf-8")
    evaluator = src.split("def _evaluate_pretrigger(", 1)[1].split("def _apply_custom_lifecycle(", 1)[0]
    evaluation = src.split("def _evaluate_record(", 1)[1].split("def _live_feed_active(", 1)[0]
    assert "macro" not in evaluator.lower()
    assert "_macro_alert_context" not in evaluation
    assert '"alert_type": "MACRO"' not in src
    assert "requests.get" not in src.split("def _macro_alert_context(", 1)[1].split("def _bind_macro_context_after_trigger(", 1)[0]
