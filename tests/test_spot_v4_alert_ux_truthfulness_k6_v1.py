import importlib.util
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _tracker():
    path = ROOT / "scripts/spot_v4_custom_signal_tracker_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_custom_signal_tracker_v1_k6", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_k6_server_feed_keeps_armed_notification_visible():
    tracker = _tracker()
    row = {
        "presentation_hidden": False,
        "alert_type": "BS_CONDITION",
        "state": "ARMED",
        "trigger_count": 0,
    }
    assert tracker._live_feed_active(row) is True


def test_k6_feed_exposes_evaluator_web_and_telegram_contract():
    tracker = _tracker()
    now = datetime(2026, 10, 3, 14, 30, tzinfo=timezone.utc)
    row = {
        "public_signal_id": "CS#100001",
        "custom_signal_id": "K5.TEST.UO-x.WAIT_RETEST",
        "symbol": "TESTUSDT",
        "alert_type": "BS_CONDITION",
        "state": "ARMED",
        "tracker_state": "WAIT_TRIGGER",
        "last_eval_result": "WAIT_BLOCKER_CLEAR",
        "last_eval_at": "2026-10-03T14:29:00Z",
        "telegram": {"action": "NOOP_WAIT_EVENT"},
        "source": "LIVE_FUNNEL_ONE_CLICK_ALERT",
        "condition": "BLOCKER_CLEARED",
        "opportunity_id": "UO-x",
        "expected_blocker_code": "WAIT_RETEST",
        "expected_next_condition": "HEALTHY_RETEST_ACCEPTANCE",
        "preset": "RETEST_READY",
        "target_dispositions": ["NEAR_ENTRY"],
        "repeat": True,
        "trigger_count": 0,
        "updated_at": "2026-10-03T14:29:00Z",
    }
    with tempfile.TemporaryDirectory() as tmp:
        payload = tracker._feed(Path(tmp), [row], now=now)
    assert payload["schema_version"] == "1.2.0"
    assert payload["delivery_contract"] == {
        "server_evaluated": True,
        "web_feed_delivery": True,
        "telegram_event_only": True,
        "armed_telegram_send": False,
    }
    assert len(payload["rows"]) == 1
    feed_row = payload["rows"][0]
    assert feed_row["last_eval_result"] == "WAIT_BLOCKER_CLEAR"
    assert feed_row["telegram"]["action"] == "NOOP_WAIT_EVENT"
    assert feed_row["source"] == "LIVE_FUNNEL_ONE_CLICK_ALERT"


def test_k6_armed_still_does_not_send_telegram():
    tracker = _tracker()
    record = {
        "custom_signal_id": "K5.TEST.UO-x.WAIT_RETEST",
        "alert_type": "BS_CONDITION",
        "trigger_count": 0,
        "triggered_at": None,
        "state": "ARMED",
    }
    with tempfile.TemporaryDirectory() as tmp:
        result = tracker._telegram_delivery(Path(tmp), record, enabled=True)
    assert result == {"action": "NOOP_WAIT_EVENT"}


def test_k6_live_ui_shows_server_web_telegram_separately():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "function liveAlertServerEval(row)" in js
    assert "function liveAlertWebDelivery(row)" in js
    assert "function liveAlertTelegram(row)" in js
    assert 'return current === "ARMED"' in js
    assert "EVENT ONLY · WAIT" in js
    assert "<th>State</th><th>Server Eval</th><th>Telegram</th><th>Update</th>" in html
    assert "Telegram bersifat event-only" in html
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html


def test_k6_server_feed_rehydrates_primary_alert_button_truth():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert "state.blockerAlerts.set(id" in js
    assert '["QUEUED", "ARMED"].includes(known.state)' in js
    assert '"SERVER ARMED"' in js
    assert "renderPrimary4(state.payload)" in js


def test_k6_candidate_workspace_no_longer_claims_browser_local_authority():
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    assert "P7 · SERVER EVALUATED ALERTS" in html
    assert "LOCAL UI CACHE · SERVER MIRROR" in html
    assert "Server P7 tetap mengevaluasi durable alert" in html
    assert "Telegram hanya dikirim setelah actual trigger event" in html
    assert "P7 · BROWSER LOCAL ALERTS" not in html


def test_k6_candidate_active_alert_list_auto_prunes_terminal_cache():
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    assert "function alertRowActiveForWorkspace(row)" in js
    assert 'row.status !== "ARMED"' in js
    assert 'row.alert_type === "CUSTOM_PLAN" && Number(row.trigger_count || 0) > 0' in js
    assert ".filter(alertRowActiveForWorkspace)" in js
    assert '"CANCEL_SYNC_FAILED"' in js
    assert "Active Alerts" in html
    assert "terminal evidence tetap disimpan server" in html
    assert "/static/candidate-workspace.js?v=p4-s03-current-membership-20261010" in html


def test_k6_and_custom_are_visually_distinct_and_modal_has_single_scroll_owner():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")

    assert "function liveAlertFamily(row)" in js
    assert 'type === "BS_CONDITION" || source === "LIVE_FUNNEL_ONE_CLICK_ALERT"' in js
    assert 'return "K6"' in js
    assert 'return "CUSTOM"' in js
    assert 'family + " · " + String(row.public_signal_id || "—")' in js
    assert 'liveAlertDetailItem("Source", family)' in js
    assert "<th>Alert</th><th>Coin</th><th>State</th><th>Server Eval</th><th>Telegram</th><th>Update</th>" in html
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html
    assert "/static/app.css?v=spot-live-ui-p3-s14-20261010" in html
    assert ".live-alert-family-k6" in css
    assert ".live-alert-family-custom" in css

    dialog = css.split(".live-alert-detail-dialog {", 1)[1].split("}", 1)[0]
    shell = css.split(".live-alert-detail-shell {", 1)[1].split("}", 1)[0]
    assert "overflow: hidden;" in dialog
    assert "overflow-y: auto;" in shell
    assert "overflow-x: hidden;" in shell
    assert "overflow: auto;" not in shell


def test_k6_supersedes_old_identity_when_fresh_current_opportunity_replaces_it():
    tracker = _tracker()
    now = datetime(2026, 10, 4, 0, 0, tzinfo=timezone.utc)
    record = {
        "custom_signal_id": "K5.ARKUSDT.UO-old.CANONICAL_PLAN_INCOMPLETE",
        "public_signal_id": "CS#000011",
        "symbol": "ARKUSDT",
        "alert_type": "BS_CONDITION",
        "state": "ARMED",
        "tracker_state": "WAIT_TRIGGER",
        "repeat": True,
        "latched": False,
        "trigger_count": 1,
        "triggered_at": "2026-10-03T23:21:25Z",
        "opportunity_id": "UO-old",
        "expected_blocker_code": "CANONICAL_PLAN_INCOMPLETE",
        "target_dispositions": ["NEAR_ENTRY"],
        "expires_at": "2026-10-05T00:00:00Z",
        "last_event_at": "2026-10-03T23:21:25Z",
        "presentation_hidden": False,
    }
    exact = {"reconciliation":{"stale":True,"exact_identity":False}}
    current = {"reconciliation":{
        "available":True,
        "stale":False,
        "opportunity_id":"UO-new",
        "current_disposition":"NEAR_ENTRY",
    }}
    old_reconciliation_snapshot = tracker._reconciliation_snapshot
    tracker._reconciliation_snapshot = lambda symbol, opportunity_id=None: current
    try:
        updated, material = tracker._evaluate_record(
            record,
            now=now,
            snapshots={"ARKUSDT|UO-old":exact},
            chart_cache={},
        )
    finally:
        tracker._reconciliation_snapshot = old_reconciliation_snapshot

    assert material is True
    assert updated["state"] == "SUPERSEDED"
    assert updated["tracker_state"] == "OPPORTUNITY_IDENTITY_SUPERSEDED"
    assert updated["last_eval_result"] == "OPPORTUNITY_IDENTITY_SUPERSEDED"
    assert updated["superseded_by_opportunity_id"] == "UO-new"
    assert updated["last_eval_at"]
    assert tracker._live_feed_active(updated) is False


def test_k6_live_table_is_compact_and_banner_does_not_repeat_long_rule():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")

    assert "<th>Alert</th><th>Coin</th><th>State</th><th>Server Eval</th><th>Telegram</th><th>Update</th>" in html
    assert 'td.colSpan = 6' in js
    assert 'family + " · " + String(row.public_signal_id || "—")' in js
    assert "row.rule ||" not in js.split("const values = [", 1)[1].split("values.forEach", 1)[0]
    assert "function liveAlertBannerSummary(row)" in js
    assert 'bannerText.textContent = liveAlertBannerSummary(latest)' in js
    assert "Live Alert table has its own six-column geometry" in css
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html
    assert "/static/app.css?v=spot-live-ui-p3-s14-20261010" in html
