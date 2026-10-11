from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

from spot_v4_web.custom_signal_store import (
    CustomSignalValidationError,
    feed,
    normalize_alert,
    enqueue,
)


def _load_tracker():
    path = ROOT / "scripts" / "spot_v4_custom_signal_tracker_v1.py"
    spec = importlib.util.spec_from_file_location("custom_tracker_v1", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def custom_plan(side="LONG"):
    if side == "LONG":
        entry={"type":"ZONE","low":100.0,"high":101.0}
        invalid=95.0
        targets=[110.0,120.0]
    else:
        entry={"type":"ZONE","low":99.0,"high":100.0}
        invalid=105.0
        targets=[90.0,80.0]
    return {
        "schema":"SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1",
        "symbol":"TESTUSDT",
        "side":side,
        "timeframe":"15M",
        "entry":entry,
        "conditions":{"all":[{"type":"PRICE_IN_ZONE"}]},
        "invalidation":invalid,
        "targets":targets,
        "expires_in_hours":8,
        "repeat":False,
        "note":"fixture",
    }


def manual_alert(alert_type="CUSTOM_PLAN", side="LONG"):
    row={
        "id":"fixture-1",
        "symbol":"TESTUSDT",
        "alert_type":alert_type,
        "status":"ARMED",
        "created_at":"2026-10-03T00:00:00Z",
        "armed_at":"2026-10-03T00:00:00Z",
        "expires_at":"2026-10-03T08:00:00Z",
        "repeat":False,
        "baseline_price":100.0,
        "arm_price":100.0,
    }
    if alert_type=="CUSTOM_PLAN":
        row["custom_plan"]=custom_plan(side)
    elif alert_type=="PRICE":
        row.update({"condition":"ABOVE","threshold":{"price":101.0}})
    elif alert_type=="MOVE":
        row.update({"condition":"UP_PCT","threshold":{"pct":2.0}})
    else:
        row.update({"condition":"READY","target_bs_state":"READY"})
    return row


def test_all_manual_alert_types_normalize_for_custom_signal():
    for kind in ("PRICE","MOVE","BS_ENTRY","CUSTOM_PLAN"):
        row=normalize_alert(manual_alert(kind))
        assert row["alert_type"]==kind
        assert row["decision_authority"]=="NONE"
        assert row["execution_effect"]=="NONE"


def test_custom_plan_long_and_short_geometry_are_validated():
    assert normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))["custom_plan"]["side"]=="LONG"
    assert normalize_alert(manual_alert("CUSTOM_PLAN","SHORT"))["custom_plan"]["side"]=="SHORT"

    bad=manual_alert("CUSTOM_PLAN","SHORT")
    bad["custom_plan"]["invalidation"]=98
    try:
        normalize_alert(bad)
    except CustomSignalValidationError:
        pass
    else:
        raise AssertionError("invalid short geometry accepted")


def test_intake_is_append_only_and_feed_is_separate():
    import tempfile
    tmp_ctx=tempfile.TemporaryDirectory()
    tmp_path=Path(tmp_ctx.name)
    event=enqueue(tmp_path,action="UPSERT",raw_alert=manual_alert("PRICE"))
    assert event["canonical_signal_dev_mutation"] is False
    assert len(list((tmp_path/"intake").glob("*.json")))==1
    payload=feed(tmp_path)
    assert payload["rows"]==[]
    assert payload["signal_dev_mixed"] is False
    assert payload["decision_authority"]=="NONE"
    tmp_ctx.cleanup()


def test_custom_long_lifecycle_tp_and_targets_reached():
    import tempfile
    tmp_ctx=tempfile.TemporaryDirectory()
    tmp_path=Path(tmp_ctx.name)
    M=_load_tracker()
    alert=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
    record=M._new_record(tmp_path,alert,now=datetime(2026,10,3,tzinfo=UTC))
    record.update({
        "state":"OPEN",
        "tracker_state":"OPEN_TRACKING_TP_SL",
        "triggered_at":"2026-10-03T00:00:00Z",
        "fill_price":100.0,
    })
    bars=[
        {"open_time_ms":60_000,"close_time_ms":119_999,"high":111.0,"low":98.0,"close":108.0},
        {"open_time_ms":120_000,"close_time_ms":179_999,"high":121.0,"low":107.0,"close":120.0},
    ]
    original=M._fetch_1m
    M._fetch_1m=lambda *a,**k:bars
    try:
        out,changed=M._apply_custom_lifecycle(record,now=datetime(2026,10,3,0,4,tzinfo=UTC))
    finally:
        M._fetch_1m=original
        tmp_ctx.cleanup()
    assert changed is True
    assert out["highest_tp_hit"]==2
    assert out["state"]=="TARGETS_REACHED"
    assert out["invalid_at"] is None


def test_custom_short_lifecycle_tp_and_targets_reached():
    import tempfile
    tmp_ctx=tempfile.TemporaryDirectory()
    tmp_path=Path(tmp_ctx.name)
    M=_load_tracker()
    alert=normalize_alert(manual_alert("CUSTOM_PLAN","SHORT"))
    record=M._new_record(tmp_path,alert,now=datetime(2026,10,3,tzinfo=UTC))
    record.update({
        "state":"OPEN",
        "tracker_state":"OPEN_TRACKING_TP_SL",
        "triggered_at":"2026-10-03T00:00:00Z",
        "fill_price":100.0,
    })
    bars=[
        {"open_time_ms":60_000,"close_time_ms":119_999,"high":102.0,"low":89.0,"close":91.0},
        {"open_time_ms":120_000,"close_time_ms":179_999,"high":92.0,"low":79.0,"close":81.0},
    ]
    original=M._fetch_1m
    M._fetch_1m=lambda *a,**k:bars
    try:
        out,changed=M._apply_custom_lifecycle(record,now=datetime(2026,10,3,0,4,tzinfo=UTC))
    finally:
        M._fetch_1m=original
        tmp_ctx.cleanup()
    assert changed is True
    assert out["highest_tp_hit"]==2
    assert out["state"]=="TARGETS_REACHED"
    assert out["mfe_pct"]>0


def test_same_bar_tp_sl_is_conservative_sl_first():
    M=_load_tracker()
    fixtures=[
        ("LONG",{"open_time_ms":60_000,"close_time_ms":119_999,"high":111.0,"low":94.0,"close":100.0}),
        ("SHORT",{"open_time_ms":60_000,"close_time_ms":119_999,"high":106.0,"low":89.0,"close":100.0}),
    ]
    import tempfile
    for side,bar in fixtures:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            alert=normalize_alert(manual_alert("CUSTOM_PLAN",side))
            record=M._new_record(root,alert,now=datetime(2026,10,3,tzinfo=UTC))
            record.update({"state":"OPEN","triggered_at":"2026-10-03T00:00:00Z","fill_price":100.0})
            original=M._fetch_1m
            M._fetch_1m=lambda *a,**k:[bar]
            try:
                out,_=M._apply_custom_lifecycle(record,now=datetime(2026,10,3,0,3,tzinfo=UTC))
            finally:
                M._fetch_1m=original
            assert out["state"]=="INVALID"
            assert out["highest_tp_hit"]==0

def test_telegram_message_is_custom_topic_and_evaluation_separate():
    import tempfile
    tmp_ctx=tempfile.TemporaryDirectory()
    tmp_path=Path(tmp_ctx.name)
    M=_load_tracker()
    alert=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
    record=M._new_record(tmp_path,alert,now=datetime(2026,10,3,tzinfo=UTC))
    text=M._telegram_text(record)
    assert "CUSTOM PLAN · NON-CANONICAL" in text
    assert "Topic: <b>Custom Signal</b>" in text
    assert "TERPISAH dari Signal Dev" in text
    assert "Decision Authority: <b>NONE</b>" in text
    tmp_ctx.cleanup()


def test_custom_signal_header_is_explicitly_noncanonical():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        custom=M._new_record(root,normalize_alert(manual_alert("CUSTOM_PLAN","LONG")),now=datetime(2026,10,3,tzinfo=UTC))
        custom.update({"state":"OPEN","trigger_count":1,"triggered_at":"2026-10-03T00:01:00Z","fill_price":100.0})
        text=M._telegram_text(custom)
        assert "CUSTOM PLAN · NON-CANONICAL" in text
        assert "BUKAN CANONICAL SIGNAL · NO EXECUTION AUTHORITY" in text

        custom["state"]="TP1_HIT"
        custom["highest_tp_hit"]=1
        tp_text=M._telegram_text(custom)
        assert "CUSTOM PLAN UPDATE TP1 · NON-CANONICAL" in tp_text

        bs=normalize_alert(manual_alert("BS_ENTRY","LONG"))
        bs_record=M._new_record(root,bs,now=datetime(2026,10,3,tzinfo=UTC))
        bs_record.update({"trigger_count":1,"triggered_at":"2026-10-03T00:01:00Z"})
        bs_text=M._telegram_text(bs_record)
        assert "CUSTOM ALERT · BS READY · NON-CANONICAL" in bs_text
        assert "SIGNAL · BS ENTRY" not in bs_text
        assert "NO EXECUTION AUTHORITY" in bs_text


def test_live_ui_and_candidate_sync_contract():
    index=(ROOT/"spot_v4_web/static/index.html").read_text()
    app=(ROOT/"spot_v4_web/static/app.js").read_text()
    candidate=(ROOT/"spot_v4_web/static/candidate-workspace.js").read_text()
    backend=(ROOT/"spot_v4_web/app.py").read_text()

    assert "Live Alert / Signal Notifications" in index
    assert 'id="liveAlertBanner"' in index
    assert 'id="customSignalRows"' in index
    assert "/api/v2/custom-signal/feed?limit=20" in app
    assert "payload?.signal_dev_mixed !== false" in app
    assert "rows.filter(liveAlertActive)" in app
    assert 'type === "BS_ENTRY"' in app
    assert 'type === "CUSTOM_PLAN"' in app
    assert '"Belum ada notifikasi aktif."' in app
    assert "5000" in app
    assert "/api/v2/custom-signal/manual-event" in candidate
    assert 'syncManualAlertServer(row, "UPSERT")' in candidate
    assert 'syncManualAlertServer(row, "BROWSER_TRIGGER")' in candidate
    assert 'syncManualAlertServer(row, "CANCEL")' in candidate
    assert 'syncManualAlertServer(row, "DELETE")' in candidate
    assert 'id="liveAlertDetailDialog"' in index
    assert "openLiveAlertDetail(row)" in app
    assert "JSON.stringify" not in app.split("function openLiveAlertDetail(row)", 1)[1].split("function renderCustomSignalFeed", 1)[0]
    assert '@app.post("/api/v2/custom-signal/manual-event")' in backend
    assert '@app.get("/api/v2/custom-signal/feed")' in backend


def test_deploy_contract_has_separate_timer_and_bounded_web_write_path():
    service=(ROOT/"deploy/spot-v4-custom-signal-v1.service").read_text()
    timer=(ROOT/"deploy/spot-v4-custom-signal-v1.timer").read_text()
    dropin=(ROOT/"deploy/spot-v4-custom-signal-web-write.conf").read_text()
    topic=(ROOT/"scripts/spot_v4_custom_signal_topic_setup_v1.py").read_text()
    assert "spot_v4_custom_signal_tracker_v1.py" in service
    assert "OnUnitActiveSec=60s" in timer
    assert "/research/spot_v4_custom_signal_v1/intake" in dropin
    assert "createForumTopic" in topic
    assert 'TOPIC_NAME = "Custom Signal"' in topic
    assert "SIGNAL_DEV_ROUTE" in topic


def test_telegram_is_event_only_and_lifecycle_edits_same_message():
    import tempfile
    M=_load_tracker()

    class Response:
        def __init__(self, body):
            self._body=body
            self.ok=True
            self.status_code=200
        def json(self):
            return self._body

    calls=[]
    def fake_post(url, json, timeout):
        calls.append((url, dict(json)))
        if url.endswith("/sendMessage"):
            return Response({"ok":True,"result":{"message_id":4242}})
        if url.endswith("/editMessageText"):
            return Response({"ok":True,"result":{"message_id":4242}})
        if url.endswith("/deleteMessage"):
            return Response({"ok":True,"result":True})
        raise AssertionError(url)

    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"telegram").mkdir(parents=True)
        (root/"telegram"/"route.json").write_text(json.dumps({
            "chat_id":"-1003911707850",
            "message_thread_id":777,
            "topic_name":"Custom Signal",
        }))
        alert=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
        record=M._new_record(root,alert,now=datetime(2026,10,3,tzinfo=UTC))

        old_post=M.requests.post
        old_token=M._token
        M.requests.post=fake_post
        M._token=lambda:"token"
        try:
            armed=M._telegram_delivery(root,record,enabled=True)
            assert armed["action"]=="NOOP_WAIT_EVENT"
            assert calls==[]

            record.update({
                "state":"OPEN",
                "tracker_state":"OPEN_TRACKING_TP_SL",
                "trigger_count":1,
                "triggered_at":"2026-10-03T00:01:00Z",
                "fill_price":100.5,
            })
            first=M._telegram_delivery(root,record,enabled=True)
            record["state"]="TP1_HIT"
            record["highest_tp_hit"]=1
            second=M._telegram_delivery(root,record,enabled=True)
        finally:
            M.requests.post=old_post
            M._token=old_token

        assert first["action"]=="SEND_EVENT_NOTIFICATION"
        assert second["action"]=="EDIT_EVENT_NOTIFICATION"
        assert first["message_id"]==4242
        assert second["message_id"]==4242
        assert calls[0][0].endswith("/sendMessage")
        assert calls[0][1]["message_thread_id"]==777
        assert calls[1][0].endswith("/editMessageText")
        assert calls[1][1]["message_id"]==4242
        assert "message_thread_id" not in calls[1][1]


def test_custom_presentation_revision_refresh_is_active_only():
    import tempfile
    M=_load_tracker()

    class Response:
        ok=True
        status_code=200
        def json(self):
            return {"ok":True,"result":{"message_id":777}}

    calls=[]
    def fake_post(url, json, timeout):
        calls.append((url, dict(json)))
        return Response()

    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"telegram").mkdir(parents=True)
        (root/"telegram"/"route.json").write_text(json.dumps({
            "chat_id":"-1003911707850",
            "message_thread_id":777,
            "topic_name":"Custom Signal",
        }))
        record=M._new_record(root,normalize_alert(manual_alert("CUSTOM_PLAN","LONG")),now=datetime(2026,10,3,tzinfo=UTC))
        record.update({
            "state":"OPEN",
            "tracker_state":"OPEN_TRACKING_TP_SL",
            "trigger_count":1,
            "triggered_at":"2026-10-03T00:01:00Z",
            "fill_price":100.0,
        })
        sid=record["custom_signal_id"]
        M._atomic(root/"telegram"/"messages.json",{
            "model":"SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_MESSAGES_V1",
            "schema_version":"1.1.0",
            "messages":{sid:{
                "message_id":777,
                "chat_id":"-1003911707850",
                "message_thread_id":777,
                "signature":M._telegram_signature(record),
                "presentation_model":"OLD_PRESENTATION",
            }},
        })
        old_post=M.requests.post
        old_token=M._token
        M.requests.post=fake_post
        M._token=lambda:"token"
        try:
            refreshed=M._telegram_delivery(root,record,enabled=True)
        finally:
            M.requests.post=old_post
            M._token=old_token
        assert refreshed["action"]=="EDIT_EVENT_NOTIFICATION"
        assert len(calls)==1
        assert calls[0][0].endswith("/editMessageText")
        state=json.loads((root/"telegram"/"messages.json").read_text())
        assert state["messages"][sid]["presentation_model"]==M.TELEGRAM_PRESENTATION_MODEL

        terminal=dict(record)
        terminal["state"]="INVALID"
        terminal["invalid_at"]="2026-10-03T00:03:00Z"
        terminal_sig=M._telegram_signature(terminal)
        state["messages"][sid]["signature"]=terminal_sig
        state["messages"][sid]["presentation_model"]="OLD_PRESENTATION"
        M._atomic(root/"telegram"/"messages.json",state)
        calls.clear()
        M._token=lambda:"token"
        try:
            noop=M._telegram_delivery(root,terminal,enabled=True)
        finally:
            M._token=old_token
        assert noop["action"]=="NOOP_NON_MATERIAL"
        assert calls==[]


def test_pretrigger_cancel_expire_never_send_and_legacy_armed_message_is_deleted():
    import tempfile
    M=_load_tracker()

    class Response:
        def __init__(self, body):
            self._body=body
            self.ok=True
            self.status_code=200
        def json(self):
            return self._body

    calls=[]
    def fake_post(url, json, timeout):
        calls.append((url, dict(json)))
        if url.endswith("/deleteMessage"):
            return Response({"ok":True,"result":True})
        raise AssertionError(url)

    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"telegram").mkdir(parents=True)
        (root/"telegram"/"route.json").write_text(json.dumps({
            "chat_id":"-1003911707850",
            "message_thread_id":777,
            "topic_name":"Custom Signal",
        }))
        alert=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
        record=M._new_record(root,alert,now=datetime(2026,10,3,tzinfo=UTC))

        old_post=M.requests.post
        old_token=M._token
        M.requests.post=fake_post
        M._token=lambda:"token"
        try:
            record["state"]="CANCELLED"
            cancelled=M._telegram_delivery(root,record,enabled=True)
            assert cancelled["action"]=="NOOP_WAIT_EVENT"
            assert calls==[]

            record["state"]="EXPIRED"
            expired=M._telegram_delivery(root,record,enabled=True)
            assert expired["action"]=="NOOP_WAIT_EVENT"
            assert calls==[]

            M._atomic(root/"telegram"/"messages.json",{
                "model":"SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_MESSAGES_V1",
                "schema_version":"1.0.0",
                "messages":{
                    record["custom_signal_id"]:{
                        "message_id":31337,
                        "chat_id":"-1003911707850",
                        "message_thread_id":777,
                        "signature":["ARMED",0,0,None,None,None,None],
                    }
                }
            })
            cleanup=M._telegram_delivery(root,record,enabled=True)
        finally:
            M.requests.post=old_post
            M._token=old_token

        assert cleanup["action"]=="DELETE_LEGACY_PRETRIGGER_MESSAGE"
        assert calls[-1][0].endswith("/deleteMessage")
        assert calls[-1][1]["message_id"]==31337
        state=json.loads((root/"telegram"/"messages.json").read_text())
        assert record["custom_signal_id"] not in state["messages"]


def test_simple_alert_first_telegram_is_trigger_event_not_armed():
    import tempfile
    M=_load_tracker()

    class Response:
        ok=True
        status_code=200
        def json(self):
            return {"ok":True,"result":{"message_id":5252}}

    calls=[]
    def fake_post(url, json, timeout):
        calls.append((url, dict(json)))
        return Response()

    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"telegram").mkdir(parents=True)
        (root/"telegram"/"route.json").write_text(json.dumps({
            "chat_id":"-1003911707850",
            "message_thread_id":777,
            "topic_name":"Custom Signal",
        }))
        record=M._new_record(root,normalize_alert(manual_alert("PRICE")),now=datetime(2026,10,3,tzinfo=UTC))
        old_post=M.requests.post
        old_token=M._token
        M.requests.post=fake_post
        M._token=lambda:"token"
        try:
            assert M._telegram_delivery(root,record,enabled=True)["action"]=="NOOP_WAIT_EVENT"
            record.update({
                "state":"TRIGGERED",
                "tracker_state":"NOTIFICATION_ONLY_TERMINAL",
                "trigger_count":1,
                "triggered_at":"2026-10-03T00:02:00Z",
                "current_price":101.2,
            })
            sent=M._telegram_delivery(root,record,enabled=True)
        finally:
            M.requests.post=old_post
            M._token=old_token

        assert sent["action"]=="SEND_EVENT_NOTIFICATION"
        assert len(calls)==1
        assert calls[0][0].endswith("/sendMessage")
        assert "CUSTOM ALERT · NON-CANONICAL" in calls[0][1]["text"]
        assert "Status: <b>TRIGGERED</b>" in calls[0][1]["text"]


def test_deleted_workspace_row_is_hidden_without_stopping_tracker_state():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        alert=manual_alert("PRICE")
        enqueue(root,action="UPSERT",raw_alert=alert)
        M._consume_intake(root,now=datetime(2026,10,3,0,1,tzinfo=UTC))
        signal_path=root/"signals"/"fixture-1.json"
        record=json.loads(signal_path.read_text())
        record["state"]="TRIGGERED"
        record["tracker_state"]="NOTIFICATION_ONLY_TERMINAL"
        record["trigger_count"]=1
        M._atomic(signal_path,record)

        deleted=manual_alert("PRICE")
        deleted["status"]="TRIGGERED"
        enqueue(root,action="DELETE",raw_alert=deleted)
        M._consume_intake(root,now=datetime(2026,10,3,0,2,tzinfo=UTC))

        stored=json.loads(signal_path.read_text())
        assert stored["state"]=="TRIGGERED"
        assert stored["presentation_hidden"] is True
        assert stored["deleted_from_workspace_at"]
        payload=M._feed(root,[stored],now=datetime(2026,10,3,0,3,tzinfo=UTC))
        assert payload["rows"]==[]


def test_live_feed_contains_only_active_notifications_with_human_detail_fields():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        custom=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
        open_row=M._new_record(root,custom,now=datetime(2026,10,3,tzinfo=UTC))
        open_row.update({
            "state":"OPEN",
            "tracker_state":"OPEN_TRACKING_TP_SL",
            "trigger_count":1,
            "triggered_at":"2026-10-03T00:01:00Z",
            "entry_filled_at":"2026-10-03T00:01:00Z",
            "fill_price":100.5,
            "current_price":104.0,
            "highest_tp_hit":0,
        })
        armed=M._new_record(root,custom,now=datetime(2026,10,3,tzinfo=UTC))
        armed["custom_signal_id"]="armed-2"
        armed["public_signal_id"]="CS#000002"
        payload=M._feed(root,[armed,open_row],now=datetime(2026,10,3,0,3,tzinfo=UTC))
        assert payload["schema_version"]=="1.2.0"
        assert payload["evaluation"]["active_notification_count"]==1
        assert len(payload["rows"])==1
        row=payload["rows"][0]
        assert row["state"]=="OPEN"
        assert row["custom_plan"]["side"]=="LONG"
        assert row["fill_price"]==100.5
        assert row["targets"][0]["label"]=="TP1"


def test_superseded_without_prior_telegram_message_never_sends_new_message():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        record={
            "custom_signal_id":"K5.TEST.UO-old.WAIT_RETEST",
            "public_signal_id":"CS#999999",
            "symbol":"TESTUSDT",
            "alert_type":"BS_CONDITION",
            "state":"SUPERSEDED",
            "trigger_count":1,
            "triggered_at":"2026-10-03T00:01:00Z",
        }
        old_token=M._token
        M._token=lambda:"token"
        try:
            result=M._telegram_delivery(root,record,enabled=True)
        finally:
            M._token=old_token
        assert result["action"]=="NOOP_SUPERSEDED_NO_PRIOR"


def _set_no_pending_bar(record, now):
    record["last_1m_open_time_ms"] = int(now.timestamp() * 1000 // 60_000 * 60_000)


def test_custom_plan_times_out_24h_after_last_tp_without_progress():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        record=M._new_record(root,normalize_alert(manual_alert("CUSTOM_PLAN","LONG")),now=datetime(2026,10,1,tzinfo=UTC))
        now=datetime(2026,10,3,0,0,1,tzinfo=UTC)
        record.update({
            "state":"TP1_HIT",
            "tracker_state":"OPEN_AFTER_TP",
            "triggered_at":"2026-10-01T12:00:00Z",
            "fill_price":100.0,
            "highest_tp_hit":1,
            "first_hit_at":{"TP1":"2026-10-02T00:00:00Z","TP2":None},
        })
        _set_no_pending_bar(record,now)
        out,changed=M._apply_custom_lifecycle(record,now=now)
        assert changed is True
        assert out["state"]=="TIMEOUT_AFTER_TP"
        assert out["tracker_state"]=="CLOSED_TIMEOUT_AFTER_TP"
        assert out["timeout_at"]=="2026-10-03T00:00:00Z"
        assert out["timeout_reason"]=="TIMEOUT_AFTER_TP"
        assert M._live_feed_active(out) is False


def test_tp_progress_resets_24h_inactivity_clock():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        record=M._new_record(root,normalize_alert(manual_alert("CUSTOM_PLAN","LONG")),now=datetime(2026,10,1,tzinfo=UTC))
        now=datetime(2026,10,3,12,0,1,tzinfo=UTC)
        record.update({
            "state":"TP2_HIT",
            "tracker_state":"OPEN_AFTER_TP",
            "triggered_at":"2026-10-02T00:00:00Z",
            "fill_price":100.0,
            "highest_tp_hit":2,
            "first_hit_at":{"TP1":"2026-10-02T06:00:00Z","TP2":"2026-10-03T00:00:00Z"},
        })
        _set_no_pending_bar(record,now)
        out,changed=M._apply_custom_lifecycle(record,now=now)
        assert changed is False
        assert out["state"]=="TP2_HIT"
        deadline=M._custom_timeout_deadline(out)
        assert deadline is not None
        assert deadline[0]==datetime(2026,10,4,0,0,tzinfo=UTC)
        assert deadline[1]=="TIMEOUT_AFTER_TP"


def test_custom_plan_hard_closes_at_72h_without_tp():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        record=M._new_record(root,normalize_alert(manual_alert("CUSTOM_PLAN","LONG")),now=datetime(2026,10,1,tzinfo=UTC))
        now=datetime(2026,10,4,1,0,1,tzinfo=UTC)
        record.update({
            "state":"OPEN",
            "tracker_state":"OPEN_TRACKING_TP_SL",
            "triggered_at":"2026-10-01T00:00:00Z",
            "fill_price":100.0,
        })
        _set_no_pending_bar(record,now)
        out,changed=M._apply_custom_lifecycle(record,now=now)
        assert changed is True
        assert out["state"]=="MAX_HOLD_REACHED"
        assert out["tracker_state"]=="CLOSED_MAX_HOLD_REACHED"
        assert out["timeout_at"]=="2026-10-04T00:00:00Z"
        assert M._live_feed_active(out) is False


def test_72h_hard_cap_wins_even_after_recent_tp():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        record=M._new_record(root,normalize_alert(manual_alert("CUSTOM_PLAN","LONG")),now=datetime(2026,10,1,tzinfo=UTC))
        now=datetime(2026,10,4,1,0,1,tzinfo=UTC)
        record.update({
            "state":"TP1_HIT",
            "tracker_state":"OPEN_AFTER_TP",
            "triggered_at":"2026-10-01T00:00:00Z",
            "fill_price":100.0,
            "highest_tp_hit":1,
            "first_hit_at":{"TP1":"2026-10-04T00:30:00Z","TP2":None},
        })
        _set_no_pending_bar(record,now)
        out,changed=M._apply_custom_lifecycle(record,now=now)
        assert changed is True
        assert out["state"]=="MAX_HOLD_REACHED"
        assert out["timeout_at"]=="2026-10-04T00:00:00Z"


def test_timeout_telegram_edits_prior_event_but_never_creates_terminal_only_message():
    import tempfile
    M=_load_tracker()

    class Response:
        ok=True
        status_code=200
        def __init__(self, message_id=777):
            self.message_id=message_id
        def json(self):
            return {"ok":True,"result":{"message_id":self.message_id}}

    calls=[]
    def fake_post(url, json, timeout):
        calls.append((url,dict(json)))
        return Response()

    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"telegram").mkdir(parents=True)
        (root/"telegram"/"route.json").write_text(json.dumps({
            "chat_id":"-1003911707850",
            "message_thread_id":777,
            "topic_name":"Custom Signal",
        }))
        record=M._new_record(root,normalize_alert(manual_alert("CUSTOM_PLAN","LONG")),now=datetime(2026,10,1,tzinfo=UTC))
        record.update({
            "state":"TIMEOUT_AFTER_TP",
            "tracker_state":"CLOSED_TIMEOUT_AFTER_TP",
            "trigger_count":1,
            "triggered_at":"2026-10-01T00:00:00Z",
            "fill_price":100.0,
            "timeout_at":"2026-10-02T06:00:00Z",
            "timeout_reason":"TIMEOUT_AFTER_TP",
        })
        old_post=M.requests.post
        old_token=M._token
        M.requests.post=fake_post
        M._token=lambda:"token"
        try:
            no_prior=M._telegram_delivery(root,record,enabled=True)
            assert no_prior["action"]=="NOOP_TIMEOUT_NO_PRIOR"
            assert calls==[]

            M._atomic(root/"telegram"/"messages.json",{
                "model":"SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_MESSAGES_V1",
                "schema_version":"1.1.0",
                "messages":{
                    record["custom_signal_id"]:{
                        "message_id":777,
                        "chat_id":"-1003911707850",
                        "message_thread_id":777,
                        "signature":["TP1_HIT",1,1,None,None,None,None,100.0],
                    }
                }
            })
            edited=M._telegram_delivery(root,record,enabled=True)
        finally:
            M.requests.post=old_post
            M._token=old_token

        assert edited["action"]=="EDIT_EVENT_NOTIFICATION"
        assert calls[-1][0].endswith("/editMessageText")
        assert calls[-1][1]["message_id"]==777
        assert "TIMEOUT AFTER TP" in calls[-1][1]["text"]
        assert "Lifecycle Close" in calls[-1][1]["text"]


def test_feed_rehydrates_server_armed_custom_alerts_and_state_map():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        alert=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
        record=M._new_record(root,alert,now=datetime(2026,10,3,tzinfo=UTC))
        (root/"signals").mkdir(parents=True,exist_ok=True)
        M._atomic(root/"signals"/"fixture-1.json",record)

        payload=feed(root,limit=100)
        assert payload["active_alert_count"]==1
        row=payload["active_alerts"][0]
        assert row["id"]=="fixture-1"
        assert row["alert_type"]=="CUSTOM_PLAN"
        assert row["status"]=="ARMED"
        assert row["editable"] is True
        assert row["server_sync_state"]=="SERVER_DURABLE"
        assert payload["alert_states"]["fixture-1"]["state"]=="ARMED"


def test_edit_intake_guard_allows_armed_custom_and_rejects_after_trigger():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        alert=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
        record=M._new_record(root,alert,now=datetime(2026,10,3,tzinfo=UTC))
        (root/"signals").mkdir(parents=True,exist_ok=True)
        M._atomic(root/"signals"/"fixture-1.json",record)

        edited=manual_alert("CUSTOM_PLAN","LONG")
        edited["custom_plan"]["entry"]={"type":"ZONE","low":101.0,"high":102.0}
        edited["custom_plan"]["invalidation"]=96.0
        edited["custom_plan"]["targets"]=[111.0,121.0]
        event=enqueue(root,action="EDIT",raw_alert=edited)
        assert event["action"]=="EDIT"

        record["state"]="OPEN"
        record["trigger_count"]=1
        M._atomic(root/"signals"/"fixture-1.json",record)
        try:
            enqueue(root,action="EDIT",raw_alert=edited)
        except CustomSignalValidationError as exc:
            assert str(exc)=="EDIT_NOT_ALLOWED_AFTER_TRIGGER"
        else:
            raise AssertionError("triggered Custom Plan edit was accepted")


def test_tracker_edit_updates_armed_plan_without_new_public_id():
    import tempfile
    M=_load_tracker()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        alert=normalize_alert(manual_alert("CUSTOM_PLAN","LONG"))
        record=M._new_record(root,alert,now=datetime(2026,10,3,tzinfo=UTC))
        public_id=record["public_signal_id"]
        (root/"signals").mkdir(parents=True,exist_ok=True)
        M._atomic(root/"signals"/"fixture-1.json",record)

        edited=manual_alert("CUSTOM_PLAN","LONG")
        edited["armed_at"]="2026-10-03T01:00:00Z"
        edited["expires_at"]="2026-10-03T09:00:00Z"
        edited["arm_price"]=101.5
        edited["baseline_price"]=101.5
        edited["custom_plan"]["entry"]={"type":"ZONE","low":101.0,"high":102.0}
        edited["custom_plan"]["invalidation"]=96.0
        edited["custom_plan"]["targets"]=[111.0,121.0]
        enqueue(root,action="EDIT",raw_alert=edited)

        events=M._consume_intake(root,now=datetime(2026,10,3,1,0,tzinfo=UTC))
        stored=json.loads((root/"signals"/"fixture-1.json").read_text())
        assert any(x["event"]=="CUSTOM_SIGNAL_EDITED" for x in events)
        assert stored["public_signal_id"]==public_id
        assert stored["state"]=="ARMED"
        assert stored["trigger_count"]==0
        assert stored["custom_plan"]["entry"]=={"type":"ZONE","low":101.0,"high":102.0}
        assert stored["targets"][0]["price"]==111.0
        assert stored["edit_revision"]==1
        assert stored["last_eval_result"]=="EDITED_WAITING"
