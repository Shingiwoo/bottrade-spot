from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import json

import pytest

from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (
    TelegramSignalLifecycleStore,
    dispatch_signal_lifecycle,
    format_signal_entry,
    format_signal_update,
)

NOW = datetime(2026, 9, 4, 1, 0, tzinfo=UTC)


class Response:
    def __init__(self, body, *, ok=True):
        self._body = body
        self.ok = ok
        self.content = True

    def json(self):
        return self._body


def signal(signal_id="MSP-TEST-A"):
    return {
        "signal_id": signal_id,
        "strategy_id": "CONTINUATION_V4",
        "symbol": "CHIPUSDT",
        "state": "OPEN_PENDING_FILL",
        "decision_at": NOW.isoformat(),
        "entry_reference": 0.0457,
        "fill_price": None,
        "fill_at": None,
        "invalid_below": 0.0452,
        "targets": [
            {"level": 1, "label": "TP1", "price": 0.047528},
            {"level": 2, "label": "TP2", "price": 0.04942912},
            {"level": 3, "label": "TP3", "price": 0.051406285},
        ],
        "target_count": 3,
        "highest_tp_hit": 0,
        "first_hit_at": {"TP1": None, "TP2": None, "TP3": None},
        "invalid_at": None,
    }


def post_recorder(calls, *, start=100):
    next_id = {"value": start}

    def post(url, **kwargs):
        calls.append((url, deepcopy(kwargs)))
        if url.endswith("sendMessage"):
            next_id["value"] += 1
            return Response({"ok": True, "result": {"message_id": next_id["value"]}})
        return Response({"ok": True, "result": {"message_id": kwargs["json"]["message_id"]}})

    return post


def send_entry(store, calls, row=None):
    row = row or signal()
    return dispatch_signal_lifecycle(
        signal=row,
        previous_signal=None,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post_recorder(calls),
        rendered_at=NOW,
    )


def test_initial_signal_sends_entry_once_and_persists_entry_id(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    result = send_entry(store, calls)
    assert result["action"] == "SEND_ENTRY"
    mapping = store.get(signal()["signal_id"])
    assert mapping["entry_message_id"] == 101
    assert mapping.get("update_message_id") is None
    assert calls[0][0].endswith("sendMessage")
    assert calls[0][1]["json"]["message_thread_id"] == 7
    assert calls[0][1]["json"]["text"].startswith("🔥 SIAP ENTRY #MSP-TEST-A")

    calls.clear()
    again = send_entry(TelegramSignalLifecycleStore(store.path), calls)
    assert again["action"] == "DEDUPLICATED_ENTRY"
    assert calls == []


def test_tp1_creates_update_without_editing_entry(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    send_entry(store, calls)
    entry_id = store.get(signal()["signal_id"])["entry_message_id"]
    previous = signal()
    current = deepcopy(previous)
    current["state"] = "TP1_HIT"
    current["fill_at"] = NOW.isoformat()
    current["fill_price"] = 0.0457
    current["highest_tp_hit"] = 1
    current["first_hit_at"]["TP1"] = (NOW + timedelta(minutes=5)).isoformat()

    calls.clear()
    result = dispatch_signal_lifecycle(
        signal=current,
        previous_signal=previous,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post_recorder(calls, start=101),
        rendered_at=NOW + timedelta(minutes=5),
    )
    mapping = store.get(signal()["signal_id"])
    assert result["action"] == "SEND_UPDATE"
    assert mapping["entry_message_id"] == entry_id
    assert mapping["update_message_id"] == 102
    assert mapping["update_message_id"] != entry_id
    assert len(calls) == 1
    assert calls[0][0].endswith("sendMessage")
    assert calls[0][1]["json"]["text"].startswith("🔥 UPDATE SIGNAL #MSP-TEST-A")


def test_tp2_edits_only_update_message(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    store.put_entry(signal_id="MSP-TEST-A", chat_id="chat", message_id=11, thread_id=7)
    store.put_update(signal_id="MSP-TEST-A", chat_id="chat", message_id=22, thread_id=7)
    previous = signal()
    previous["highest_tp_hit"] = 1
    previous["first_hit_at"]["TP1"] = NOW.isoformat()
    current = deepcopy(previous)
    current["state"] = "TP2_HIT"
    current["highest_tp_hit"] = 2
    current["first_hit_at"]["TP2"] = (NOW + timedelta(minutes=7)).isoformat()

    result = dispatch_signal_lifecycle(
        signal=current,
        previous_signal=previous,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post_recorder(calls),
        rendered_at=NOW + timedelta(minutes=7),
    )
    assert result["action"] == "EDIT_UPDATE"
    assert len(calls) == 1
    assert calls[0][0].endswith("editMessageText")
    assert calls[0][1]["json"]["message_id"] == 22
    assert calls[0][1]["json"]["message_id"] != 11


def test_fill_only_transition_is_silent(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    store.put_entry(signal_id="MSP-TEST-A", chat_id="chat", message_id=11, thread_id=7)
    previous = signal()
    current = deepcopy(previous)
    current["state"] = "OPEN"
    current["fill_at"] = NOW.isoformat()
    current["fill_price"] = 0.0457
    result = dispatch_signal_lifecycle(
        signal=current,
        previous_signal=previous,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post_recorder(calls),
        rendered_at=NOW,
    )
    assert result["action"] == "NOOP_NON_TP_TRANSITION"
    assert calls == []


def test_invalid_before_tp1_edits_entry_and_does_not_create_update(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    store.put_entry(signal_id="MSP-TEST-A", chat_id="chat", message_id=11, thread_id=7)
    previous = signal()
    current = deepcopy(previous)
    current["state"] = "INVALID"
    current["invalid_at"] = (NOW + timedelta(minutes=9)).isoformat()

    result = dispatch_signal_lifecycle(
        signal=current,
        previous_signal=previous,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post_recorder(calls),
        rendered_at=NOW + timedelta(minutes=9),
    )
    assert result["action"] == "INVALID_EDIT_ENTRY"
    assert result["update_message_id"] is None
    assert len(calls) == 1
    assert calls[0][0].endswith("editMessageText")
    assert calls[0][1]["json"]["message_id"] == 11
    assert "❌ INVALID / CLOSED" in calls[0][1]["json"]["text"]


def test_invalid_after_tp1_closes_entry_and_existing_update(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    store.put_entry(signal_id="MSP-TEST-A", chat_id="chat", message_id=11, thread_id=7)
    store.put_update(signal_id="MSP-TEST-A", chat_id="chat", message_id=22, thread_id=7)
    previous = signal()
    previous["highest_tp_hit"] = 1
    previous["first_hit_at"]["TP1"] = NOW.isoformat()
    current = deepcopy(previous)
    current["state"] = "INVALID"
    current["invalid_at"] = (NOW + timedelta(minutes=9)).isoformat()

    result = dispatch_signal_lifecycle(
        signal=current,
        previous_signal=previous,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post_recorder(calls),
        rendered_at=NOW + timedelta(minutes=9),
    )
    assert result["action"] == "INVALID_EDIT_ENTRY"
    assert [call[1]["json"]["message_id"] for call in calls] == [11, 22]
    assert all(call[0].endswith("editMessageText") for call in calls)
    assert "Status: CLOSED" in calls[1][1]["json"]["text"]


def test_invalid_without_exact_entry_id_fails_closed(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    previous = signal()
    current = deepcopy(previous)
    current["state"] = "INVALID"
    current["invalid_at"] = NOW.isoformat()
    with pytest.raises(RuntimeError, match="ENTRY_MESSAGE_ID_MISSING_FOR_INVALID"):
        dispatch_signal_lifecycle(
            signal=current,
            previous_signal=previous,
            mapping_store=store,
            token="token",
            chat_id="chat",
            thread_id=7,
            post=post_recorder(calls),
            rendered_at=NOW,
        )
    assert calls == []


def test_legacy_mapping_migrates_message_id_only_as_entry(tmp_path):
    path = tmp_path / "telegram.json"
    path.write_text(
        json.dumps({"MSP-TEST-A": {"chat_id": "chat", "thread_id": 7, "message_id": 33}}),
        encoding="utf-8",
    )
    mapping = TelegramSignalLifecycleStore(path).get("MSP-TEST-A")
    assert mapping["entry_message_id"] == 33
    assert mapping.get("update_message_id") is None
    assert mapping["migration_source"] == "V1_MESSAGE_ID_AS_ENTRY_MESSAGE_ID"


def test_signal_id_isolation_prevents_cross_signal_edit(tmp_path):
    calls = []
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    store.put_entry(signal_id="MSP-A", chat_id="chat", message_id=11, thread_id=7)
    store.put_entry(signal_id="MSP-B", chat_id="chat", message_id=12, thread_id=7)
    previous = signal("MSP-B")
    current = deepcopy(previous)
    current["state"] = "INVALID"
    current["invalid_at"] = NOW.isoformat()
    dispatch_signal_lifecycle(
        signal=current,
        previous_signal=previous,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post_recorder(calls),
        rendered_at=NOW,
    )
    assert [call[1]["json"]["message_id"] for call in calls] == [12]


def test_message_not_modified_is_harmless(tmp_path):
    store = TelegramSignalLifecycleStore(tmp_path / "telegram.json")
    store.put_entry(signal_id="MSP-TEST-A", chat_id="chat", message_id=11, thread_id=7)
    previous = signal()
    current = deepcopy(previous)
    current["state"] = "INVALID"
    current["invalid_at"] = NOW.isoformat()

    def post(url, **kwargs):
        return Response(
            {"ok": False, "description": "Bad Request: message is not modified"},
            ok=False,
        )

    result = dispatch_signal_lifecycle(
        signal=current,
        previous_signal=previous,
        mapping_store=store,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post,
        rendered_at=NOW,
    )
    assert result["actions"][0]["not_modified"] is True


def test_timestamp_rule_is_time_only_within_24h_and_date_after():
    row = signal()
    row["fill_at"] = NOW.isoformat()
    row["highest_tp_hit"] = 1
    row["first_hit_at"]["TP1"] = (NOW + timedelta(hours=1)).isoformat()
    within = format_signal_update(row, rendered_at=NOW + timedelta(hours=2))
    after = format_signal_update(row, rendered_at=NOW + timedelta(hours=25))
    assert "TP1: 0.047528 ✅ — 09:00 WIB" in within
    assert "04-09-2026" not in within
    assert "TP1: 0.047528 ✅ — 04-09-2026 09:00 WIB" in after


def test_entry_format_marks_invalid_only_for_invalid_state():
    ready = format_signal_entry(signal(), rendered_at=NOW)
    assert "Status: ✅ READY" in ready
    invalid = signal()
    invalid["state"] = "INVALID"
    invalid["invalid_at"] = NOW.isoformat()
    closed = format_signal_entry(invalid, rendered_at=NOW)
    assert "Status: ❌ INVALID / CLOSED" in closed
