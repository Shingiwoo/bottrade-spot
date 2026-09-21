from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4.telegram_signal_lifecycle_v3 import (
    TelegramSignalLifecycleStore,
    dispatch_signal_lifecycle_v3,
)


class Response:
    def __init__(self, payload):
        self.ok = True
        self.content = b"x"
        self._payload = payload

    def json(self):
        return self._payload


class Post:
    def __init__(self):
        self.calls = []
        self.next_message_id = 101

    def __call__(self, url, json=None, timeout=None):
        self.calls.append({"url": url, "json": json, "timeout": timeout})
        if url.endswith("/sendMessage"):
            mid = self.next_message_id
            self.next_message_id += 1
            return Response({"ok": True, "result": {"message_id": mid}})
        if url.endswith("/editMessageText"):
            return Response({"ok": True, "result": {}})
        raise AssertionError(url)


def decision(signal_id="MSP-X"):
    return {
        "packet_class": "DECISION_PACKET",
        "identity": {
            "signal_id": signal_id,
            "symbol": "TESTUSDT",
            "decision_at": "2026-09-20T00:00:00Z",
        },
        "state": {"strategy": "MACRO_SCALP_V1", "lane": "FAST"},
        "price": {"entry_reference": 1.0},
        "risk": {"invalidation": 0.95},
        "targets": [
            {"level": 1, "label": "TP1", "price": 1.04, "return_pct": 4.0},
            {"level": 2, "label": "TP2", "price": 1.10, "return_pct": 10.0},
        ],
        "market": {"availability": "NOT_AVAILABLE_EXACT_CAUSAL_JOIN"},
    }


def update(*, highest=0, invalid=False):
    rows = [
        {
            "level": 1,
            "label": "TP1",
            "price": 1.04,
            "return_pct": 4.0,
            "hit": highest >= 1,
            "hit_at": "2026-09-20T00:35:00Z" if highest >= 1 else None,
        },
        {
            "level": 2,
            "label": "TP2",
            "price": 1.10,
            "return_pct": 10.0,
            "hit": highest >= 2,
            "hit_at": "2026-09-20T01:05:00Z" if highest >= 2 else None,
        },
    ]
    return {
        "packet_class": "UPDATE_PACKET",
        "monitoring": {
            "highest_tp_hit": highest,
            "target_hits": rows,
            "invalidated": invalid,
            "invalid_at": "2026-09-20T02:00:00Z" if invalid else None,
            "state": "INVALID" if invalid else f"TP{highest}_HIT" if highest else "OPEN",
        },
    }


def signal(*, state="OPEN_PENDING_FILL", highest=0, invalid_at=None):
    return {
        "signal_id": "MSP-X",
        "symbol": "TESTUSDT",
        "strategy_id": "MACRO_SCALP_V1",
        "state": state,
        "highest_tp_hit": highest,
        "invalid_at": invalid_at,
    }


def test_ready_tp_invalid_edit_same_entry_message(tmp_path):
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    post = Post()

    ready = dispatch_signal_lifecycle_v3(
        signal=signal(),
        previous_signal=None,
        decision_packet=decision(),
        update_packet=update(),
        mapping_store=store,
        token="TOKEN",
        chat_id="CHAT",
        thread_id=7,
        post=post,
    )
    assert ready["action"] == "SEND_ENTRY_ONCE"
    assert ready["entry_message_id"] == 101
    assert ready["update_message_id"] is None
    assert len(post.calls) == 1
    assert post.calls[0]["url"].endswith("/sendMessage")
    assert ready["public_signal_id"] == "BS#400001"
    assert ready["copy_keyboard"] is False
    assert ready["presentation_style"] == "BF_HTML_CODE_V1"
    payload = post.calls[0]["json"]
    assert payload["parse_mode"] == "HTML"
    assert "reply_markup" not in payload
    assert "🔥 <b>SIAP ENTRY BS#400001</b>" in payload["text"]
    assert "Entry: <code>1</code>" in payload["text"]
    assert "Invalid / SL: <code>0.95</code>" in payload["text"]
    assert "TP1: <code>1.04</code>" in payload["text"]

    tp = dispatch_signal_lifecycle_v3(
        signal=signal(state="TP1_HIT", highest=1),
        previous_signal={"highest_tp_hit": 0, "invalid_at": None},
        decision_packet=decision(),
        update_packet=update(highest=1),
        mapping_store=store,
        token="TOKEN",
        chat_id="CHAT",
        thread_id=7,
        post=post,
    )
    assert tp["action"] == "EDIT_ENTRY_LIFECYCLE"
    assert tp["entry_message_id"] == 101
    assert tp["update_message_id"] is None
    assert len(post.calls) == 2
    assert post.calls[-1]["url"].endswith("/editMessageText")
    assert post.calls[-1]["json"]["message_id"] == 101
    assert post.calls[-1]["json"]["parse_mode"] == "HTML"
    assert post.calls[-1]["json"]["reply_markup"] == {"inline_keyboard": []}
    assert "TP1: <code>1.04</code> (+4.00%)\n✅" in post.calls[-1]["json"]["text"]

    terminal = dispatch_signal_lifecycle_v3(
        signal=signal(
            state="INVALID",
            highest=1,
            invalid_at="2026-09-20T02:00:00Z",
        ),
        previous_signal={"highest_tp_hit": 1, "invalid_at": None},
        decision_packet=decision(),
        update_packet=update(highest=1, invalid=True),
        mapping_store=store,
        token="TOKEN",
        chat_id="CHAT",
        thread_id=7,
        post=post,
    )
    assert terminal["action"] == "EDIT_ENTRY_LIFECYCLE"
    assert terminal["entry_message_id"] == 101
    assert terminal["update_message_id"] is None
    assert len(post.calls) == 3
    assert post.calls[-1]["url"].endswith("/editMessageText")
    assert post.calls[-1]["json"]["message_id"] == 101
    assert post.calls[-1]["json"]["reply_markup"] == {"inline_keyboard": []}

    mapping = json.loads((tmp_path / "telegram_messages.json").read_text())
    assert mapping["MSP-X"]["entry_message_id"] == 101
    assert mapping["MSP-X"].get("update_message_id") is None


def test_adopted_canonical_entry_is_migrated_in_place(tmp_path):
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    store.adopt_entry(
        signal_id="MSP-X",
        chat_id="CHAT",
        message_id=222,
        thread_id=7,
        public_signal_id="PUBLIC-X",
        origin="CANONICAL",
        entry_message_text="legacy entry",
    )
    post = Post()
    result = dispatch_signal_lifecycle_v3(
        signal=signal(),
        previous_signal=None,
        decision_packet=decision(),
        update_packet=update(),
        mapping_store=store,
        token="TOKEN",
        chat_id="CHAT",
        thread_id=7,
        post=post,
    )
    assert result["action"] == "MIGRATE_EDIT_ENTRY"
    assert result["entry_message_id"] == 222
    assert result["update_message_id"] is None
    assert len(post.calls) == 1
    assert post.calls[0]["url"].endswith("/editMessageText")
    assert result["public_signal_id"] == "BS#400001"
    assert post.calls[0]["json"]["parse_mode"] == "HTML"
    assert post.calls[0]["json"]["reply_markup"] == {"inline_keyboard": []}
    assert "🔥 <b>SIAP ENTRY BS#400001</b>" in post.calls[0]["json"]["text"]
    migrated = store.get("MSP-X")
    assert migrated["public_signal_id"] == "BS#400001"
    assert migrated["legacy_public_signal_id"] == "PUBLIC-X"
    assert post.calls[0]["json"]["message_id"] == 222


def test_non_material_transition_makes_no_network_call(tmp_path):
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    store.adopt_entry(
        signal_id="MSP-X",
        chat_id="CHAT",
        message_id=333,
        thread_id=7,
        public_signal_id="PUBLIC-X",
        origin="V3",
        entry_message_text="v3",
    )
    post = Post()
    result = dispatch_signal_lifecycle_v3(
        signal=signal(state="TP1_HIT", highest=1),
        previous_signal={"highest_tp_hit": 1, "invalid_at": None},
        decision_packet=decision(),
        update_packet=update(highest=1),
        mapping_store=store,
        token="TOKEN",
        chat_id="CHAT",
        thread_id=7,
        post=post,
    )
    assert result["action"] == "NOOP_NON_MATERIAL_TRANSITION"
    assert post.calls == []


def test_non_material_modern_bs_card_refreshes_when_presentation_revision_changes(tmp_path):
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    store.adopt_entry(
        signal_id="MSP-X",
        chat_id="CHAT",
        message_id=444,
        thread_id=7,
        public_signal_id="BS#400123",
        origin="SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3_2",
        entry_message_text="legacy V2.4 card",
    )

    mapping = json.loads((tmp_path / "telegram_messages.json").read_text())
    mapping["MSP-X"]["presentation_revision"] = "TELEGRAM_PRESENTATION_V2_4"
    (tmp_path / "telegram_messages.json").write_text(json.dumps(mapping))

    post = Post()
    result = dispatch_signal_lifecycle_v3(
        signal=signal(state="TP1_HIT", highest=1),
        previous_signal={"highest_tp_hit": 1, "invalid_at": None},
        decision_packet=decision(),
        update_packet=update(highest=1),
        mapping_store=store,
        token="TOKEN",
        chat_id="CHAT",
        thread_id=7,
        post=post,
        canonical_public_signal_id="BS#400123",
    )

    assert result["action"] == "EDIT_ENTRY_PRESENTATION_REFRESH"
    assert result["entry_message_id"] == 444
    assert result["presentation_revision"] == "TELEGRAM_PRESENTATION_V2_5"
    assert len(post.calls) == 1
    assert post.calls[0]["url"].endswith("/editMessageText")
    assert post.calls[0]["json"]["message_id"] == 444
    assert "Waktu: <code>20-09-26 | 07:00 WIB</code>" in post.calls[0]["json"]["text"]
    assert "Status: <b>🟢 RUNNER AKTIF • TP1</b>" in post.calls[0]["json"]["text"]


def test_legacy_non_bs_card_does_not_refresh_for_presentation_revision_only(tmp_path):
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    store.adopt_entry(
        signal_id="MSP-X",
        chat_id="CHAT",
        message_id=445,
        thread_id=7,
        public_signal_id="MSP-X",
        origin="LEGACY",
        entry_message_text="legacy",
    )
    post = Post()

    result = dispatch_signal_lifecycle_v3(
        signal=signal(state="TP1_HIT", highest=1),
        previous_signal={"highest_tp_hit": 1, "invalid_at": None},
        decision_packet=decision(),
        update_packet=update(highest=1),
        mapping_store=store,
        token="TOKEN",
        chat_id="CHAT",
        thread_id=7,
        post=post,
    )

    assert result["action"] == "NOOP_NON_MATERIAL_TRANSITION"
    assert post.calls == []
