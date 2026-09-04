from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import json

import pytest

import scripts.spot_v4_multi_strategy_paper_telegram_lifecycle_v2 as w
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import TelegramSignalLifecycleStore

NOW = datetime(2026, 9, 4, 2, 0, tzinfo=UTC)


class Response:
    def __init__(self, body, *, ok=True):
        self._body = body
        self.ok = ok
        self.content = True

    def json(self):
        return self._body


def row(signal_id="MSP-WRAP"):
    return {
        "signal_id": signal_id,
        "strategy_id": "CONTINUATION_V4",
        "symbol": "TESTUSDT",
        "state": "OPEN_PENDING_FILL",
        "decision_at": NOW.isoformat(),
        "entry_reference": 1.0,
        "invalid_below": 0.95,
        "targets": [
            {"level": 1, "label": "TP1", "price": 1.05},
            {"level": 2, "label": "TP2", "price": 1.10},
        ],
        "target_count": 2,
        "highest_tp_hit": 0,
        "first_hit_at": {"TP1": None, "TP2": None},
        "invalid_at": None,
    }


def activate(path, cutover=NOW - timedelta(seconds=1)):
    path.write_text(json.dumps({"cutover_at": cutover.isoformat()}), encoding="utf-8")


def install_transport(monkeypatch, calls):
    monkeypatch.setattr(w.BASE, "_telegram_route", lambda: (True, "token", "chat", 7))
    counter = {"id": 200}

    def post(url, **kwargs):
        calls.append((url, deepcopy(kwargs)))
        if url.endswith("sendMessage"):
            counter["id"] += 1
            return Response({"ok": True, "result": {"message_id": counter["id"]}})
        return Response({"ok": True, "result": {"message_id": kwargs["json"]["message_id"]}})

    monkeypatch.setattr(w.BASE.requests, "post", post)


def test_wrapper_requires_explicit_activation_manifest(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    with pytest.raises(RuntimeError, match="ACTIVATION_MISSING"):
        w._notify(row(), mapping=store, now=NOW)
    assert calls == []


def test_wrapper_never_backfills_unmapped_pre_cutover_signal(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    activate(tmp_path / w.ACTIVATION_FILENAME, NOW)
    old = row()
    old["decision_at"] = (NOW - timedelta(minutes=1)).isoformat()
    result = w._notify(old, mapping=store, now=NOW)
    assert result["action"] == "NOOP_PRE_CUTOVER_UNMAPPED_SIGNAL"
    assert calls == []


def test_wrapper_new_signal_sends_entry_then_fill_is_silent(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    activate(tmp_path / w.ACTIVATION_FILENAME)
    created = w._notify(row(), mapping=store, now=NOW)
    assert created["action"] == "SEND_ENTRY"
    assert len(calls) == 1

    filled = row()
    filled["state"] = "OPEN"
    filled["fill_at"] = NOW.isoformat()
    filled["fill_price"] = 1.0
    result = w._notify(filled, mapping=store, now=NOW)
    assert result["action"] == "NOOP_NON_TP_TRANSITION"
    assert len(calls) == 1


def test_wrapper_tp_and_invalid_route_to_expected_message_roles(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    activate(tmp_path / w.ACTIVATION_FILENAME)
    w._notify(row(), mapping=store, now=NOW)
    entry_id = store.get("MSP-WRAP")["entry_message_id"]

    tp1 = row()
    tp1["state"] = "TP1_HIT"
    tp1["highest_tp_hit"] = 1
    tp1["first_hit_at"]["TP1"] = (NOW + timedelta(minutes=2)).isoformat()
    result = w._notify(tp1, mapping=store, now=NOW + timedelta(minutes=2))
    assert result["action"] == "SEND_UPDATE"
    update_id = store.get("MSP-WRAP")["update_message_id"]
    assert update_id != entry_id

    calls.clear()
    tp2 = deepcopy(tp1)
    tp2["state"] = "TP2_HIT"
    tp2["highest_tp_hit"] = 2
    tp2["first_hit_at"]["TP2"] = (NOW + timedelta(minutes=3)).isoformat()
    result = w._notify(tp2, mapping=store, now=NOW + timedelta(minutes=3))
    assert result["action"] == "EDIT_UPDATE"
    assert [c[1]["json"]["message_id"] for c in calls] == [update_id]

    calls.clear()
    invalid = deepcopy(tp2)
    invalid["state"] = "INVALID"
    invalid["invalid_at"] = (NOW + timedelta(minutes=4)).isoformat()
    result = w._notify(invalid, mapping=store, now=NOW + timedelta(minutes=4))
    assert result["action"] == "INVALID_EDIT_ENTRY"
    assert [c[1]["json"]["message_id"] for c in calls] == [entry_id, update_id]
