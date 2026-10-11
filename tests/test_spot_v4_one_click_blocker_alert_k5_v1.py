import importlib.util
from datetime import datetime, timezone
from pathlib import Path
import tempfile

from spot_v4_web.custom_signal_store import normalize_alert

ROOT = Path(__file__).resolve().parents[1]


def _tracker():
    path = ROOT / "scripts/spot_v4_custom_signal_tracker_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_custom_signal_tracker_v1_k5", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _alert(**overrides):
    payload = {
        "id": "K5.NILUSDT.UO-abc.WAIT_RETEST",
        "symbol": "NILUSDT",
        "alert_type": "BS_CONDITION",
        "status": "ARMED",
        "created_at": "2026-10-03T13:00:00Z",
        "armed_at": "2026-10-03T13:00:00Z",
        "expires_at": "2026-10-04T13:00:00Z",
        "repeat": True,
        "condition": "BLOCKER_CLEARED",
        "opportunity_id": "UO-abc",
        "expected_blocker_code": "WAIT_RETEST",
        "expected_next_condition": "HEALTHY_RETEST_ACCEPTANCE",
        "preset": "RETEST_READY",
        "target_dispositions": ["PRIORITY_NOW", "NEAR_ENTRY", "REENTRY_WATCH"],
    }
    payload.update(overrides)
    return payload


def _snapshot(*, blocker="WAIT_RETEST", disposition="NEAR_ENTRY", exact=True, stale=False):
    return {
        "reconciliation": {
            "available": True,
            "exact_identity": exact,
            "requested_opportunity_id": "UO-abc",
            "opportunity_id": "UO-abc",
            "current_disposition": disposition,
            "stale": stale,
            "operational_explanation": {
                "blocker": {"normalized_code": blocker},
                "next": {"condition": "HEALTHY_RETEST_ACCEPTANCE"},
            },
        },
        "market": {"stale": False, "price": 1.0},
        "bs": {"stale": False, "state": "CANDIDATE"},
    }


def test_k5_intake_accepts_bs_condition_with_exact_identity():
    alert = normalize_alert(_alert())
    assert alert["alert_type"] == "BS_CONDITION"
    assert alert["condition"] == "BLOCKER_CLEARED"
    assert alert["opportunity_id"] == "UO-abc"
    assert alert["expected_blocker_code"] == "WAIT_RETEST"
    assert alert["preset"] == "RETEST_READY"
    assert alert["source"] == "LIVE_FUNNEL_ONE_CLICK_ALERT"
    assert alert["decision_authority"] == "NONE"
    assert alert["execution_effect"] == "NONE"


def test_k5_tracker_waits_while_same_blocker_is_current():
    tracker = _tracker()
    record = {**normalize_alert(_alert()), "alert_type": "BS_CONDITION"}
    fired, details, reason = tracker._evaluate_pretrigger(
        record, _snapshot(), {}, now=datetime(2026, 10, 3, 13, 1, tzinfo=timezone.utc)
    )
    assert fired is False
    assert reason == "WAIT_BLOCKER_CLEAR"
    assert details[0]["current_blocker_code"] == "WAIT_RETEST"


def test_k5_tracker_triggers_only_after_blocker_clears_into_allowed_disposition():
    tracker = _tracker()
    record = {**normalize_alert(_alert()), "alert_type": "BS_CONDITION"}
    fired, details, reason = tracker._evaluate_pretrigger(
        record,
        _snapshot(blocker="WAIT_GEOMETRY", disposition="NEAR_ENTRY"),
        {},
        now=datetime(2026, 10, 3, 13, 2, tzinfo=timezone.utc),
    )
    assert fired is True
    assert reason == "BLOCKER_CLEARED"
    assert details[0]["current_blocker_code"] == "WAIT_GEOMETRY"


def test_k5_tracker_fails_closed_on_identity_stale_or_bad_disposition():
    tracker = _tracker()
    record = {**normalize_alert(_alert()), "alert_type": "BS_CONDITION"}
    cases = [
        (_snapshot(exact=False), "OPPORTUNITY_IDENTITY_MISMATCH"),
        (_snapshot(stale=True), "STALE_RECONCILIATION"),
        (_snapshot(blocker="WAIT_GEOMETRY", disposition="CURRENTLY_INVALID"), "BLOCKER_CHANGED_NOT_REQUALIFIED"),
    ]
    for snapshot, expected in cases:
        fired, _details, reason = tracker._evaluate_pretrigger(
            record, snapshot, {}, now=datetime(2026, 10, 3, 13, 3, tzinfo=timezone.utc)
        )
        assert fired is False
        assert reason == expected


def test_k5_armed_alert_does_not_send_telegram():
    tracker = _tracker()
    record = {
        "custom_signal_id": "K5.NILUSDT.UO-abc.WAIT_RETEST",
        "alert_type": "BS_CONDITION",
        "trigger_count": 0,
        "triggered_at": None,
        "state": "ARMED",
    }
    with tempfile.TemporaryDirectory() as tmp:
        result = tracker._telegram_delivery(Path(tmp), record, enabled=True)
    assert result == {"action": "NOOP_WAIT_EVENT"}


def test_k5_bs_condition_identity_is_idempotent_across_rearm_post():
    tracker = _tracker()
    a = normalize_alert(_alert(created_at="2026-10-03T13:00:00Z"))
    b = normalize_alert(_alert(created_at="2026-10-03T13:05:00Z"))
    assert tracker._immutable_identity(a) == tracker._immutable_identity(b)


def test_k5_candidate_snapshot_exposes_exact_reconciliation_for_tracker():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert "def candidate_alert_snapshot(symbol: str, opportunity_id: str | None = None, reconciliation_only: bool = False)" in app
    assert "SKIPPED_RECONCILIATION_ONLY" in app
    assert '"reconciliation": reconciliation_snapshot' in app
    assert '"exact_identity": bool(' in app
    assert '"operational_explanation": deepcopy(' in app


def test_k5_live_primary_card_uses_existing_manual_event_intake():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "function blockerAlertSpec(row)" in js
    assert "function armBlockerAlert(row, button)" in js
    assert 'alert_type: "BS_CONDITION"' in js
    assert 'condition: "BLOCKER_CLEARED"' in js
    assert '"/api/v2/custom-signal/manual-event"' in js
    assert 'reconciliation_only:"true"' in js
    assert '"SERVER ARMED"' in js
    assert "Telegram only after an actual trigger event." in js
    assert "/static/app.js?v=" in html
    assert "/static/app.css?v=" in html


def test_k5_does_not_add_second_alert_engine_or_scheduler():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    tracker = (ROOT / "scripts/spot_v4_custom_signal_tracker_v1.py").read_text(encoding="utf-8")
    assert "spot-v4-custom-signal-v1" not in js
    assert "BLOCKER_CLEARED" in tracker
    assert "NOOP_WAIT_EVENT" in tracker


def test_k5_tracker_requests_reconciliation_only_snapshot(monkeypatch):
    tracker = _tracker()
    requests_seen = []
    def fake_api_json(path, *, timeout):
        requests_seen.append((path, timeout))
        return {"reconciliation": {"exact_identity": True, "stale": False}}
    monkeypatch.setattr(tracker, "_api_json", fake_api_json)
    result = tracker._reconciliation_snapshot("NILUSDT", "UO-A/B")
    assert result["reconciliation"]["exact_identity"] is True
    assert requests_seen == [
        ("/api/v2/candidate-alert-snapshot/NILUSDT?opportunity_id=UO-A%2FB&reconciliation_only=true", 20)
    ]
    # No network: only injected mock. Identity and freshness remain explicit.


def test_k5_triggered_telegram_explains_requalification():
    tracker = _tracker()
    record = {
        "custom_signal_id": "K5.NILUSDT.UO-abc.WAIT_RETEST",
        "public_signal_id": "CS#999999",
        "symbol": "NILUSDT",
        "alert_type": "BS_CONDITION",
        "state": "TRIGGERED",
        "trigger_count": 1,
        "triggered_at": "2026-10-03T13:10:00Z",
        "expected_blocker_code": "WAIT_RETEST",
        "preset": "RETEST_READY",
        "opportunity_id": "UO-abc",
        "last_condition_detail": [{
            "current_disposition": "NEAR_ENTRY",
            "current_blocker_code": "WAIT_GEOMETRY",
            "current_next_condition": "VALID_PLAN_GEOMETRY",
        }],
    }
    text = tracker._telegram_text(record)
    assert "CUSTOM ALERT · REQUALIFICATION · NON-CANONICAL" in text
    assert "BUKAN CANONICAL SIGNAL · NO EXECUTION AUTHORITY" in text
    assert "Previous Blocker" in text
    assert "WAIT_RETEST" in text
    assert "RETEST READY" in text
    assert "NEAR_ENTRY" in text
    assert "WAIT_GEOMETRY" in text
    assert "Live Funnel · One-Click Blocker Alert" in text
    assert "Decision Authority: <b>NONE</b>" in text
    assert "Execution Effect: <b>NONE</b>" in text
    assert "Canonical READY: <b>NO</b>" in text
